use crate::ffi::*;
use expose_display::{Batch, DisplayList, Frame, Instance, Op};
use std::collections::HashMap;
use std::ffi::{c_void, CString};
use std::sync::atomic::{AtomicI32, AtomicI64, Ordering};
use std::sync::mpsc::{sync_channel, Receiver, SyncSender};
use std::sync::Arc;

const STRIDE: GLsizei = std::mem::size_of::<Instance>() as GLsizei;
/// The mask atlas side producers use (made at start; another is remade).
pub const ATLAS: u32 = 2048;

/// One retained layer on the GPU: its instance buffer and a vertex array per batch.
struct Layer {
    buffer: GLuint,
    batches: Vec<(u32, GLuint, GLsizei)>,
}

struct Uniforms {
    viewport: GLint,
    offset: GLint,
    clip: GLint,
    clip_radii: GLint,
}

/// What the last frame cost the present thread.
#[derive(Clone, Copy, Debug, Default)]
pub struct Stats {
    pub draws: u32,
    pub instances: u32,
    pub layers: u32,
    pub uploaded_layers: u32,
    pub uploaded_bytes: u64,
}

/// The compositor's GPU state. Every call must be made on the thread whose
/// EGL context is current.
pub struct Renderer {
    program: GLuint,
    u: Uniforms,
    atlas: GLuint,
    atlas_size: u32,
    images: HashMap<u32, GLuint>,
    layers: HashMap<u32, Layer>,
    immediate: GLuint,
    immediate_capacity: usize,
    immediate_vao: GLuint,
    pub stats: Stats,
}

fn shader(kind: GLenum, src: &str) -> Result<GLuint, String> {
    // SAFETY: GL calls on the current context with valid, NUL-terminated sources.
    unsafe {
        let s = glCreateShader(kind);
        let c = CString::new(src).map_err(|e| e.to_string())?;
        let p = c.as_ptr();
        glShaderSource(s, 1, &p, std::ptr::null());
        glCompileShader(s);
        let mut ok = 0;
        glGetShaderiv(s, GL_COMPILE_STATUS, &mut ok);
        if ok == 0 {
            let mut len = 0;
            glGetShaderiv(s, GL_INFO_LOG_LENGTH, &mut len);
            let mut log = vec![0u8; len.max(1) as usize];
            glGetShaderInfoLog(s, len, std::ptr::null_mut(), log.as_mut_ptr().cast());
            return Err(format!("shader: {}", String::from_utf8_lossy(&log)));
        }
        Ok(s)
    }
}

/// Point the instance attributes at `offset` bytes into the bound buffer.
unsafe fn attributes(offset: usize) {
    let at = |o: usize| (offset + o) as *const c_void;
    for (i, o) in [
        (0u32, 0usize),
        (1, 16),
        (2, 32),
        (3, 48),
        (4, 64),
        (5, 80),
        (6, 96),
    ] {
        glEnableVertexAttribArray(i);
        glVertexAttribPointer(i, 4, GL_FLOAT, 0, STRIDE, at(o));
        glVertexAttribDivisor(i, 1);
    }
    glEnableVertexAttribArray(7);
    glVertexAttribPointer(7, 4, GL_UNSIGNED_BYTE, 1, STRIDE, at(112));
    glVertexAttribDivisor(7, 1);
    glEnableVertexAttribArray(8);
    glVertexAttribIPointer(8, 1, GL_UNSIGNED_INT, STRIDE, at(116));
    glVertexAttribDivisor(8, 1);
}

fn bytes(instances: &[Instance]) -> (*const c_void, GLsizeiptr) {
    (
        instances.as_ptr().cast(),
        std::mem::size_of_val(instances) as GLsizeiptr,
    )
}

impl Renderer {
    /// Compile the shader and make the fixed state (on the current context).
    pub fn new() -> Result<Renderer, String> {
        // SAFETY: GL calls on the current context.
        unsafe {
            let vs = shader(GL_VERTEX_SHADER, crate::VERTEX)?;
            let fs = shader(GL_FRAGMENT_SHADER, crate::FRAGMENT)?;
            let program = glCreateProgram();
            glAttachShader(program, vs);
            glAttachShader(program, fs);
            glLinkProgram(program);
            let mut ok = 0;
            glGetProgramiv(program, GL_LINK_STATUS, &mut ok);
            if ok == 0 {
                let mut log = vec![0u8; 1024];
                glGetProgramInfoLog(program, 1024, std::ptr::null_mut(), log.as_mut_ptr().cast());
                return Err(format!("link: {}", String::from_utf8_lossy(&log)));
            }
            glUseProgram(program);
            let loc = |n: &str| {
                let c = CString::new(n).expect("name");
                glGetUniformLocation(program, c.as_ptr())
            };
            glUniform1i(loc("u_mask"), 0);
            glUniform1i(loc("u_image"), 1);
            let u = Uniforms {
                viewport: loc("u_viewport"),
                offset: loc("u_offset"),
                clip: loc("u_clip"),
                clip_radii: loc("u_clip_radii"),
            };
            glDisable(GL_DEPTH_TEST);
            glDisable(GL_DITHER);
            glEnable(GL_BLEND);
            glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA);
            glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
            let mut immediate = 0;
            glGenBuffers(1, &mut immediate);
            let mut immediate_vao = 0;
            glGenVertexArrays(1, &mut immediate_vao);
            let mut r = Renderer {
                program,
                u,
                atlas: 0,
                atlas_size: 0,
                images: HashMap::new(),
                layers: HashMap::new(),
                immediate,
                immediate_capacity: 0,
                immediate_vao,
                stats: Stats::default(),
            };
            // The producer's atlas size, made before its first frame needs it.
            r.atlas(ATLAS);
            Ok(r)
        }
    }

    fn atlas(&mut self, size: u32) {
        if self.atlas_size == size || size == 0 {
            return;
        }
        // SAFETY: GL calls on the current context; a fresh zeroed R8 texture.
        unsafe {
            if self.atlas != 0 {
                glDeleteTextures(1, &self.atlas);
            }
            glGenTextures(1, &mut self.atlas);
            glActiveTexture(GL_TEXTURE0);
            glBindTexture(GL_TEXTURE_2D, self.atlas);
            // Undefined contents: only uploaded sprites are ever sampled.
            glTexImage2D(
                GL_TEXTURE_2D,
                0,
                GL_R8,
                size as GLsizei,
                size as GLsizei,
                0,
                GL_RED,
                GL_UNSIGNED_BYTE,
                std::ptr::null(),
            );
            for (p, v) in [
                (GL_TEXTURE_MIN_FILTER, GL_NEAREST),
                (GL_TEXTURE_MAG_FILTER, GL_NEAREST),
                (GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE),
                (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE),
            ] {
                glTexParameteri(GL_TEXTURE_2D, p, v);
            }
        }
        self.atlas_size = size;
    }

    fn upload_layer(&mut self, id: u32, list: &DisplayList) {
        self.free_layer(id);
        // SAFETY: GL calls on the current context; the buffer outlives its arrays.
        unsafe {
            let mut buffer = 0;
            glGenBuffers(1, &mut buffer);
            glBindBuffer(GL_ARRAY_BUFFER, buffer);
            let (p, n) = bytes(&list.instances);
            glBufferData(GL_ARRAY_BUFFER, n, p, GL_STATIC_DRAW);
            self.stats.uploaded_bytes += n as u64;
            let mut batches = Vec::with_capacity(list.batches.len());
            for b in &list.batches {
                let mut vao = 0;
                glGenVertexArrays(1, &mut vao);
                glBindVertexArray(vao);
                attributes(b.start as usize * STRIDE as usize);
                batches.push((b.texture, vao, b.count as GLsizei));
            }
            glBindVertexArray(0);
            self.layers.insert(id, Layer { buffer, batches });
        }
        self.stats.uploaded_layers += 1;
    }

    fn free_layer(&mut self, id: u32) {
        if let Some(layer) = self.layers.remove(&id) {
            // SAFETY: GL objects this renderer made.
            unsafe {
                for (_, vao, _) in &layer.batches {
                    glDeleteVertexArrays(1, vao);
                }
                glDeleteBuffers(1, &layer.buffer);
            }
        }
    }

    fn bind_image(&self, texture: u32, bound: &mut u32) {
        if texture == 0 || texture == *bound {
            return;
        }
        *bound = texture;
        let t = self.images.get(&texture).copied().unwrap_or(0);
        // SAFETY: GL calls on the current context.
        unsafe {
            glActiveTexture(GL_TEXTURE0 + 1);
            glBindTexture(GL_TEXTURE_2D, t);
            glActiveTexture(GL_TEXTURE0);
        }
    }

    /// Apply a frame's retained changes and draw it into the current
    /// framebuffer (the caller swaps).
    pub fn draw(&mut self, frame: &Frame) {
        self.stats = Stats::default();
        self.atlas(frame.atlas_size);
        // SAFETY: GL calls on the current context; every pointer handed to
        // GL is to data alive across the call.
        unsafe {
            glUseProgram(self.program);
            glActiveTexture(GL_TEXTURE0);
            glBindTexture(GL_TEXTURE_2D, self.atlas);
            for u in &frame.atlas {
                glTexSubImage2D(
                    GL_TEXTURE_2D,
                    0,
                    u.x as GLint,
                    u.y as GLint,
                    u.w as GLsizei,
                    u.h as GLsizei,
                    GL_RED,
                    GL_UNSIGNED_BYTE,
                    u.data.as_ptr().cast(),
                );
                self.stats.uploaded_bytes += u.data.len() as u64;
            }
            for id in &frame.images_freed {
                if let Some(t) = self.images.remove(id) {
                    glDeleteTextures(1, &t);
                }
            }
            if !frame.images.is_empty() {
                glActiveTexture(GL_TEXTURE0 + 1);
                for i in &frame.images {
                    let mut t = 0;
                    glGenTextures(1, &mut t);
                    glBindTexture(GL_TEXTURE_2D, t);
                    glTexImage2D(
                        GL_TEXTURE_2D,
                        0,
                        GL_RGBA8,
                        i.width as GLsizei,
                        i.height as GLsizei,
                        0,
                        GL_RGBA,
                        GL_UNSIGNED_BYTE,
                        i.pixels.rgba().as_ptr().cast(),
                    );
                    // Decoded at the size it is drawn (the platform decoder
                    // samples to the plan's size): no mipmaps to make.
                    for (p, v) in [
                        (GL_TEXTURE_MIN_FILTER, GL_LINEAR),
                        (GL_TEXTURE_MAG_FILTER, GL_LINEAR),
                        (GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE),
                        (GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE),
                    ] {
                        glTexParameteri(GL_TEXTURE_2D, p, v);
                    }
                    if let Some(old) = self.images.insert(i.id, t) {
                        glDeleteTextures(1, &old);
                    }
                    self.stats.uploaded_bytes += u64::from(i.width * i.height * 4);
                }
                glActiveTexture(GL_TEXTURE0);
            }
        }
        for id in &frame.freed {
            self.free_layer(*id);
        }
        for (id, list) in &frame.layers {
            self.upload_layer(*id, list);
        }
        let (w, h) = frame.size;
        // SAFETY: as above.
        unsafe {
            glViewport(0, 0, w as GLsizei, h as GLsizei);
            let c = frame.clear.map(|v| v as f32 / 255.0);
            glClearColor(c[0], c[1], c[2], c[3]);
            glClear(GL_COLOR_BUFFER_BIT);
            glUniform2f(self.u.viewport, w as f32, h as f32);
            // The immediate list, uploaded whole once; its batches draw at
            // their places among the layers.
            if !frame.immediate.instances.is_empty() {
                glBindBuffer(GL_ARRAY_BUFFER, self.immediate);
                let (p, n) = bytes(&frame.immediate.instances);
                if n as usize > self.immediate_capacity {
                    self.immediate_capacity = (n as usize).next_power_of_two();
                    glBufferData(
                        GL_ARRAY_BUFFER,
                        self.immediate_capacity as GLsizeiptr,
                        std::ptr::null(),
                        GL_STREAM_DRAW,
                    );
                }
                glBufferSubData(GL_ARRAY_BUFFER, 0, n, p);
            }
            let mut bound = 0u32;
            let mut clip = expose_display::Clip::NONE;
            let mut offset = [0.0f32, 0.0];
            let set_clip = |c: &expose_display::Clip| {
                glUniform4f(self.u.clip, c.rect[0], c.rect[1], c.rect[2], c.rect[3]);
                glUniform4f(
                    self.u.clip_radii,
                    c.radii[0],
                    c.radii[1],
                    c.radii[2],
                    c.radii[3],
                );
            };
            set_clip(&clip);
            glUniform2f(self.u.offset, 0.0, 0.0);
            for op in &frame.ops {
                match op {
                    Op::Immediate { start, end } => {
                        if clip != expose_display::Clip::NONE {
                            clip = expose_display::Clip::NONE;
                            set_clip(&clip);
                        }
                        if offset != [0.0, 0.0] {
                            offset = [0.0, 0.0];
                            glUniform2f(self.u.offset, 0.0, 0.0);
                        }
                        glBindVertexArray(self.immediate_vao);
                        glBindBuffer(GL_ARRAY_BUFFER, self.immediate);
                        for b in &frame.immediate.batches[*start as usize..*end as usize] {
                            let Batch {
                                texture,
                                start,
                                count,
                            } = *b;
                            self.bind_image(texture, &mut bound);
                            attributes(start as usize * STRIDE as usize);
                            glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, count as GLsizei);
                            self.stats.draws += 1;
                            self.stats.instances += count;
                        }
                    }
                    Op::Layer {
                        id,
                        offset: at,
                        clip: c,
                    } => {
                        let Some(layer) = self.layers.get(id) else {
                            continue;
                        };
                        if *c != clip {
                            clip = *c;
                            set_clip(&clip);
                        }
                        let at = [at[0].round(), at[1].round()];
                        if at != offset {
                            offset = at;
                            glUniform2f(self.u.offset, at[0], at[1]);
                        }
                        for (texture, vao, count) in &layer.batches {
                            self.bind_image(*texture, &mut bound);
                            glBindVertexArray(*vao);
                            glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, *count);
                            self.stats.draws += 1;
                            self.stats.instances += *count as u32;
                        }
                        self.stats.layers += 1;
                    }
                }
            }
            glBindVertexArray(0);
        }
    }

    /// The current framebuffer's pixels, top row first (premultiplied RGBA).
    pub fn read(&self, w: u32, h: u32) -> Vec<u8> {
        let mut out = vec![0u8; (w * h * 4) as usize];
        // SAFETY: `out` holds w*h RGBA pixels.
        unsafe {
            glPixelStorei(GL_PACK_ALIGNMENT, 1);
            glReadPixels(
                0,
                0,
                w as GLsizei,
                h as GLsizei,
                GL_RGBA,
                GL_UNSIGNED_BYTE,
                out.as_mut_ptr().cast(),
            );
        }
        let row = (w * 4) as usize;
        let mut flipped = vec![0u8; out.len()];
        for y in 0..h as usize {
            flipped[y * row..(y + 1) * row]
                .copy_from_slice(&out[(h as usize - 1 - y) * row..(h as usize - y) * row]);
        }
        flipped
    }
}

/// An EGL display, context and surface made current on this thread.
pub struct Egl {
    pub display: EGLDisplay,
    pub context: EGLContext,
    pub surface: EGLSurface,
    config: EGLConfig,
    /// Whether `surface` is a window's (else the 1×1 stand-in).
    pub on_window: bool,
}

impl Egl {
    fn config(display: EGLDisplay, surface_bit: EGLint) -> Result<EGLConfig, String> {
        let attribs = [
            EGL_RENDERABLE_TYPE,
            EGL_OPENGL_ES3_BIT,
            EGL_SURFACE_TYPE,
            surface_bit,
            EGL_RED_SIZE,
            8,
            EGL_GREEN_SIZE,
            8,
            EGL_BLUE_SIZE,
            8,
            EGL_ALPHA_SIZE,
            8,
            EGL_DEPTH_SIZE,
            0,
            EGL_STENCIL_SIZE,
            0,
            EGL_NONE,
        ];
        let mut config = std::ptr::null_mut();
        let mut n = 0;
        // SAFETY: a valid attribute list and out-pointers.
        if unsafe { eglChooseConfig(display, attribs.as_ptr(), &mut config, 1, &mut n) } == 0
            || n == 0
        {
            return Err("eglChooseConfig".into());
        }
        Ok(config)
    }

    fn display() -> Result<EGLDisplay, String> {
        // SAFETY: the default display.
        unsafe {
            let display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
            if eglInitialize(display, std::ptr::null_mut(), std::ptr::null_mut()) == 0 {
                return Err(format!("eglInitialize: {:#x}", eglGetError()));
            }
            Ok(display)
        }
    }

    /// A context presenting into a native window (an `ANativeWindow`).
    ///
    /// # Safety
    /// `window` must be a live native window for the life of the result.
    pub unsafe fn window(window: *mut c_void) -> Result<Egl, String> {
        let display = Self::display()?;
        let config = Self::config(display, EGL_WINDOW_BIT)?;
        let context = eglCreateContext(
            display,
            config,
            EGL_NO_CONTEXT,
            [EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE].as_ptr(),
        );
        let surface = eglCreateWindowSurface(display, config, window, [EGL_NONE].as_ptr());
        if context.is_null()
            || surface.is_null()
            || eglMakeCurrent(display, surface, surface, context) == 0
        {
            return Err(format!("egl window: {:#x}", eglGetError()));
        }
        eglSwapInterval(display, 1);
        Ok(Egl {
            display,
            context,
            surface,
            config,
            on_window: true,
        })
    }

    /// Load the GL driver and initialize the display on a thread of its own,
    /// now: the first call takes tens of milliseconds (the vendor driver's
    /// libraries), and an app that starts it as its library loads has it
    /// done before its first frame is ready to draw.
    pub fn preload() {
        let _ = std::thread::Builder::new()
            .name("expose-egl".into())
            .spawn(|| {
                let _ = Self::display();
            });
    }

    /// A context current on a 1×1 stand-in surface, before any window
    /// exists: the shader compiles and the context warms while the app
    /// boots; [`Egl::attach`] moves it onto the window.
    pub fn detached() -> Result<Egl, String> {
        let display = Self::display()?;
        let config = Self::config(display, EGL_WINDOW_BIT | EGL_PBUFFER_BIT)?;
        // SAFETY: valid display, config and attribute lists.
        unsafe {
            let context = eglCreateContext(
                display,
                config,
                EGL_NO_CONTEXT,
                [EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE].as_ptr(),
            );
            let surface = eglCreatePbufferSurface(
                display,
                config,
                [EGL_WIDTH, 1, EGL_HEIGHT, 1, EGL_NONE].as_ptr(),
            );
            if context.is_null()
                || surface.is_null()
                || eglMakeCurrent(display, surface, surface, context) == 0
            {
                return Err(format!("egl detached: {:#x}", eglGetError()));
            }
            Ok(Egl {
                display,
                context,
                surface,
                config,
                on_window: false,
            })
        }
    }

    /// Present into `window` from now on.
    ///
    /// # Safety
    /// `window` must be a live native window for the life of this value.
    pub unsafe fn attach(&mut self, window: *mut c_void) -> Result<(), String> {
        let surface =
            eglCreateWindowSurface(self.display, self.config, window, [EGL_NONE].as_ptr());
        if surface.is_null() || eglMakeCurrent(self.display, surface, surface, self.context) == 0 {
            return Err(format!("egl attach: {:#x}", eglGetError()));
        }
        eglDestroySurface(self.display, self.surface);
        self.surface = surface;
        self.on_window = true;
        eglSwapInterval(self.display, 1);
        Ok(())
    }

    /// An offscreen context of `w`×`h` (tests, golden frames).
    pub fn pbuffer(w: u32, h: u32) -> Result<Egl, String> {
        let display = Self::display()?;
        let config = Self::config(display, EGL_PBUFFER_BIT)?;
        // SAFETY: valid display, config and attribute lists.
        unsafe {
            let context = eglCreateContext(
                display,
                config,
                EGL_NO_CONTEXT,
                [EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE].as_ptr(),
            );
            let surface = eglCreatePbufferSurface(
                display,
                config,
                [EGL_WIDTH, w as EGLint, EGL_HEIGHT, h as EGLint, EGL_NONE].as_ptr(),
            );
            if context.is_null()
                || surface.is_null()
                || eglMakeCurrent(display, surface, surface, context) == 0
            {
                return Err(format!("egl pbuffer: {:#x}", eglGetError()));
            }
            Ok(Egl {
                display,
                context,
                surface,
                config,
                on_window: false,
            })
        }
    }

    pub fn swap(&self) -> bool {
        // SAFETY: this thread's current display and surface.
        unsafe { eglSwapBuffers(self.display, self.surface) != 0 }
    }

    /// The GL renderer and version strings.
    pub fn describe() -> String {
        // SAFETY: static strings from the current context.
        unsafe {
            let s = |n| {
                let p = glGetString(n);
                if p.is_null() {
                    String::new()
                } else {
                    std::ffi::CStr::from_ptr(p.cast())
                        .to_string_lossy()
                        .into_owned()
                }
            };
            format!("{} / {}", s(GL_RENDERER), s(GL_VERSION))
        }
    }
}

impl Drop for Egl {
    fn drop(&mut self) {
        // SAFETY: objects this value made, on the thread they are current on.
        unsafe {
            eglMakeCurrent(self.display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
            eglDestroySurface(self.display, self.surface);
            eglDestroyContext(self.display, self.context);
        }
    }
}

/// A native window handed to the present thread.
pub struct Window(pub *mut c_void);
// SAFETY: a native window reference is usable from any thread; the present
// thread is its only user after the hand-off.
unsafe impl Send for Window {}

/// What the present thread reports per frame: its stats and how long
/// drawing and swapping took (milliseconds).
#[derive(Clone, Copy, Debug, Default)]
pub struct Presented {
    pub stats: Stats,
    pub draw_ms: f32,
    pub swap_ms: f32,
}

/// The producer's end of a present thread.
pub struct Present {
    frames: Option<SyncSender<Message>>,
    done: Receiver<Result<Presented, String>>,
    in_flight: bool,
    thread: Option<std::thread::JoinHandle<()>>,
    pub last: Presented,
    /// The present thread's id, and its CPU time not yet taken (nanoseconds).
    work: Arc<(AtomicI32, AtomicI64)>,
    /// Until the first submit: whether the thread's context came up.
    ready: Option<Receiver<Result<(), String>>>,
}

/// Hooks around the present thread's work: trace sections, logs.
pub trait Hooks: Send + 'static {
    fn begin(&self, _name: &'static std::ffi::CStr) {}
    fn end(&self) {}
    fn log(&self, _line: &str) {}
    /// A frame reached the window (`count` so far).
    fn presented(&self, _count: u64) {}
}

/// What the present thread is handed.
enum Message {
    Frame(Frame),
    Attach(Window),
}

/// No hooks.
pub struct Quiet;
impl Hooks for Quiet {}

impl Present {
    /// Start a present thread drawing into `window`.
    /// Start a present thread: its context and shader are made at once, and
    /// it presents into `window` — or, given none, into the window
    /// [`Present::attach`] hands it later (frames before then are drawn
    /// nowhere; the producer holds them back).
    pub fn spawn(window: Option<Window>, hooks: impl Hooks) -> Result<Present, String> {
        let thread = Arc::new((AtomicI32::new(0), AtomicI64::new(0)));
        let shared = thread.clone();
        let (frames, rx) = sync_channel::<Message>(1);
        let (done_tx, done) = sync_channel::<Result<Presented, String>>(2);
        let (ready_tx, ready) = sync_channel::<Result<(), String>>(1);
        let handle = std::thread::Builder::new()
            .name("expose-present".into())
            .spawn(move || {
                let thread = shared;
                thread.0.store(crate::hint::tid(), Ordering::Release);
                let setup = match window {
                    // SAFETY: the window stays alive while this thread runs (the
                    // producer stops the thread before releasing it).
                    Some(w) => unsafe { Egl::window(w.0) },
                    None => Egl::detached(),
                }
                .and_then(|egl| Ok((egl, Renderer::new()?)));
                let (mut egl, mut renderer) = match setup {
                    Ok((egl, mut renderer)) => {
                        // One draw of every kind on the stand-in surface: the
                        // driver finishes the shader and fills its state on
                        // first use, which the first frame need not pay.
                        if !egl.on_window {
                            renderer.draw(&warm_frame());
                            // SAFETY: the current context.
                            unsafe { glFinish() };
                        }
                        let nice = crate::hint::display_priority();
                        hooks.log(&format!(
                            "expose-gles: {} (present thread nice {nice:?})",
                            Egl::describe()
                        ));
                        let _ = ready_tx.send(Ok(()));
                        (egl, renderer)
                    }
                    Err(e) => {
                        let _ = ready_tx.send(Err(e));
                        return;
                    }
                };
                let mut cpu_at = crate::hint::thread_cpu_ns();
                let mut presented = 0u64;
                while let Ok(message) = rx.recv() {
                    let frame = match message {
                        Message::Attach(w) => {
                            // SAFETY: as above, for the window handed over.
                            if let Err(e) = unsafe { egl.attach(w.0) } {
                                hooks.log(&format!("expose-gles: {e}"));
                            }
                            continue;
                        }
                        Message::Frame(frame) => frame,
                    };
                    let t0 = std::time::Instant::now();
                    hooks.begin(c"expose draw");
                    renderer.draw(&frame);
                    hooks.end();
                    let t1 = std::time::Instant::now();
                    hooks.begin(c"expose swap");
                    let swapped = egl.swap();
                    hooks.end();
                    if swapped && egl.on_window {
                        presented += 1;
                        hooks.presented(presented);
                    }
                    let cpu = crate::hint::thread_cpu_ns();
                    thread.1.fetch_add(cpu - cpu_at, Ordering::Relaxed);
                    cpu_at = cpu;
                    let t2 = std::time::Instant::now();
                    let r = if swapped {
                        Ok(Presented {
                            stats: renderer.stats,
                            draw_ms: (t1 - t0).as_secs_f32() * 1000.0,
                            swap_ms: (t2 - t1).as_secs_f32() * 1000.0,
                        })
                    } else {
                        Err("eglSwapBuffers failed".to_string())
                    };
                    if done_tx.send(r).is_err() {
                        break;
                    }
                }
                drop(renderer);
                drop(egl);
            })
            .map_err(|e| e.to_string())?;
        // The context and shader are made while the producer boots; the
        // first submit waits for them (and reports a failure there).
        Ok(Present {
            ready: Some(ready),
            frames: Some(frames),
            done,
            in_flight: false,
            thread: Some(handle),
            last: Presented::default(),
            work: thread,
        })
    }

    /// Present into `window` from the next frame on.
    pub fn attach(&mut self, window: Window) -> Result<(), String> {
        self.frames
            .as_ref()
            .ok_or("present thread stopped")?
            .send(Message::Attach(window))
            .map_err(|_| "present thread gone".to_string())
    }

    /// Hand over a frame, first waiting for the one before it to be drawn
    /// and swapped: at most one frame waits while another draws.
    pub fn submit(&mut self, frame: Frame) -> Result<(), String> {
        if let Some(ready) = self.ready.take() {
            ready.recv().map_err(|e| e.to_string())??;
        }
        self.wait()?;
        self.frames
            .as_ref()
            .ok_or("present thread stopped")?
            .send(Message::Frame(frame))
            .map_err(|_| "present thread gone".to_string())?;
        self.in_flight = true;
        Ok(())
    }

    /// The present thread's id.
    pub fn tid(&self) -> i32 {
        // Its first act; wait the moment it takes to start.
        for _ in 0..10_000 {
            let tid = self.work.0.load(Ordering::Acquire);
            if tid != 0 {
                return tid;
            }
            std::thread::yield_now();
        }
        0
    }

    /// The present thread's CPU time since the last call, nanoseconds.
    pub fn take_cpu_ns(&self) -> i64 {
        self.work.1.swap(0, Ordering::Relaxed)
    }

    /// Wait for the frame in flight, if any.
    pub fn wait(&mut self) -> Result<(), String> {
        if self.in_flight {
            self.in_flight = false;
            self.last = self
                .done
                .recv()
                .map_err(|_| "present thread gone".to_string())??;
        }
        Ok(())
    }
}

impl Drop for Present {
    fn drop(&mut self) {
        let _ = self.wait();
        self.frames = None;
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
    }
}

/// A 1×1 frame drawing one primitive of every kind: a layer and an
/// immediate list, a solid, a ring, a mask and a picture.
fn warm_frame() -> Frame {
    use expose_display::{Clip, ImageUpload, IMAGE, MASK};
    let mut list = DisplayList::default();
    list.push(
        0,
        Instance::solid([0.0, 0.0, 1.0, 1.0], [0.5; 4], [0, 0, 0, 1]),
    );
    let mut ring = Instance::solid([0.0, 0.0, 1.0, 1.0], [0.0; 4], [0, 0, 0, 1]);
    ring.inner = [0.25, 0.25, 0.75, 0.75];
    list.push(0, ring);
    list.push(
        0,
        Instance::textured(MASK, [0.0, 0.0, 1.0, 1.0], [0.0; 4], [0, 0, 0, 1]),
    );
    list.push(
        u32::MAX,
        Instance::textured(
            IMAGE,
            [0.0, 0.0, 1.0, 1.0],
            [0.0, 0.0, 1.0, 1.0],
            [0, 0, 0, 1],
        ),
    );
    Frame {
        size: (1, 1),
        clear: [0, 0, 0, 0],
        atlas_size: ATLAS,
        images: vec![ImageUpload {
            id: u32::MAX,
            width: 1,
            height: 1,
            pixels: Arc::new(vec![0u8; 4]),
        }],
        images_freed: vec![],
        layers: vec![(u32::MAX, Arc::new(list.clone()))],
        freed: vec![],
        immediate: list,
        ops: vec![
            Op::Immediate { start: 0, end: 1 },
            Op::Layer {
                id: u32::MAX,
                offset: [0.0, 0.0],
                clip: Clip::NONE,
            },
        ],
        atlas: vec![],
    }
}

/// Draw `frame` offscreen and read it back (tests and golden frames).
pub fn offscreen(frames: &[Frame]) -> Result<Vec<u8>, String> {
    let (w, h) = frames.last().ok_or("no frame")?.size;
    let _egl = Egl::pbuffer(w, h)?;
    let mut r = Renderer::new()?;
    for f in frames {
        r.draw(f);
    }
    // SAFETY: the current context.
    unsafe { glFinish() };
    Ok(r.read(w, h))
}

/// Keep `Arc` in the public surface for producers that share lists.
pub type SharedList = Arc<DisplayList>;
