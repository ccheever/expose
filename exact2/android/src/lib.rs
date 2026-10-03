//! An exact2 app on Expose's UI layer, as an Android activity's native half.
//!
//! exact2 runs on its own render thread (exact2's Android loop: an ALooper
//! paced by AChoreographer), booted before the activity's surface exists;
//! its paint walk is recorded by Expose's recorder, and Expose's GPU
//! compositor draws each frame on a present thread into the SurfaceView's
//! window once it is attached. The activity owns lifecycle, input and the
//! benchmark driver.
//!
//! An app's library registers these natives on its `Native` class from
//! `JNI_OnLoad`:
//!
//! ```ignore
//! #[no_mangle]
//! pub extern "system" fn JNI_OnLoad(vm: *mut jni_sys::JavaVM, _: *mut c_void) -> jni_sys::jint {
//!     expose_android::on_load::<MyData>(vm, c"dev/exact/my/Native", PLAN, COMPAT)
//! }
//! ```
//!
//! `Native.boot(width, height, scale, insetTop, dir, live)`, `attach(surface, width,
//! height): Boolean`, `scroll(dy)`, `touch(action, x, y)`, `firstFrame():
//! Boolean` (a frame reached the window), `stop()`.

#![allow(clippy::missing_safety_doc)]

#[cfg(target_os = "android")]
mod jni {
    use exact_linux::android::{self, Command, Handle, Launch};
    use expose_display::Frame;
    use expose_exact2::{Recorder, Sink};
    use expose_gles::{Hooks, Present, Window};
    use jni_sys::{jboolean, jclass, jfloat, jint, jobject, jstring, JNIEnv, JNI_FALSE, JNI_TRUE};
    use std::ffi::{c_void, CStr};
    use std::sync::atomic::{AtomicBool, Ordering};
    use std::sync::{Mutex, OnceLock};

    /// The app's baked plan and compatibility record (from `on_load`).
    static APP: OnceLock<(&'static [u8], &'static str)> = OnceLock::new();

    static HOST: Mutex<Option<Handle>> = Mutex::new(None);
    /// The size the app booted at (device pixels): the surface it expects.
    static SIZE: Mutex<(u32, u32)> = Mutex::new((0, 0));
    /// A window handed over and not yet taken by the painter.
    static WINDOW: Mutex<Option<Window>> = Mutex::new(None);
    /// The window attached, released when the host stops.
    static ATTACHED: Mutex<Option<usize>> = Mutex::new(None);
    /// Whether a frame has reached the window.
    static PRESENTED: AtomicBool = AtomicBool::new(false);
    /// An eventfd written when the first frame reaches the window, for the
    /// activity's looper to wake on (no polling a frame late).
    static PRESENTED_FD: std::sync::atomic::AtomicI32 = std::sync::atomic::AtomicI32::new(-1);

    extern "C" {
        fn eventfd(initval: u32, flags: i32) -> i32;
        fn write(fd: i32, buf: *const c_void, count: usize) -> isize;
    }

    fn presented_fd() -> i32 {
        let fd = PRESENTED_FD.load(Ordering::Acquire);
        if fd >= 0 {
            return fd;
        }
        // SAFETY: a fresh non-blocking, close-on-exec eventfd (kept for the process).
        let new = unsafe { eventfd(0, 0o4000 | 0o2000000) };
        match PRESENTED_FD.compare_exchange(-1, new, Ordering::AcqRel, Ordering::Acquire) {
            Ok(_) => new,
            Err(existing) => existing,
        }
    }

    #[link(name = "android")]
    extern "C" {
        fn ANativeWindow_fromSurface(env: *mut JNIEnv, surface: jobject) -> *mut c_void;
        fn ANativeWindow_release(window: *mut c_void);
    }

    struct Trace;
    impl Hooks for Trace {
        fn begin(&self, name: &'static CStr) {
            android::section_begin(name);
        }
        fn end(&self) {
            android::section_end();
        }
        fn log(&self, line: &str) {
            android::log(line);
        }
        fn presented(&self, count: u64) {
            if count == 1 {
                PRESENTED.store(true, Ordering::Release);
                let one: u64 = 1;
                // SAFETY: an 8-byte eventfd increment.
                unsafe { write(presented_fd(), (&one as *const u64).cast(), 8) };
                android::log("expose: first frame presented");
            }
        }
    }

    /// The present thread, logging what frames cost now and then; the
    /// render thread's performance-hint session, fed once a frame. Frames
    /// recorded before the window exists are held (merged) and go with the
    /// first frame after it is attached.
    struct Logged {
        present: Present,
        frames: u64,
        session: Option<expose_gles::hint::Session>,
        pending_session: Option<std::sync::mpsc::Receiver<Option<expose_gles::hint::Session>>>,
        attached: bool,
        held: Option<Frame>,
    }

    extern "C" {
        fn __system_property_get(
            name: *const std::ffi::c_char,
            value: *mut std::ffi::c_char,
        ) -> i32;
    }

    /// An Android system property (`adb shell setprop debug.expose.… …`).
    fn property(name: &CStr) -> Option<String> {
        let mut buf = [0 as std::ffi::c_char; 92];
        // SAFETY: a NUL-terminated name and a PROP_VALUE_MAX buffer.
        let n = unsafe { __system_property_get(name.as_ptr(), buf.as_mut_ptr()) };
        (n > 0).then(|| {
            unsafe { CStr::from_ptr(buf.as_ptr()) }
                .to_string_lossy()
                .into_owned()
        })
    }

    impl Sink for Logged {
        fn submit(&mut self, frame: Frame) -> Result<(), String> {
            if !self.attached {
                if let Some(w) = WINDOW.lock().unwrap().take() {
                    self.present.attach(w)?;
                    self.attached = true;
                }
            }
            let frame = match self.held.take() {
                Some(earlier) => frame.after(earlier),
                None => frame,
            };
            if !self.attached {
                self.held = Some(frame);
                return Ok(());
            }
            self.frames += 1;
            if self.frames % 600 == 1 {
                let p = self.present.last;
                android::log(&format!(
                    "expose: frame {} — {} ops, {} immediate, {} new layers; last present: {} draws, {} instances, {} layers, draw {:.2} ms, swap {:.2} ms",
                    self.frames,
                    frame.ops.len(),
                    frame.immediate.instances.len(),
                    frame.layers.len(),
                    p.stats.draws,
                    p.stats.instances,
                    p.stats.layers,
                    p.draw_ms,
                    p.swap_ms
                ));
            }
            if let Some(rx) = &self.pending_session {
                if let Ok(made) = rx.try_recv() {
                    android::log(&format!("expose: hint session {}", made.is_some()));
                    self.session = made;
                    self.pending_session = None;
                }
            }
            if let Some(s) = &mut self.session {
                s.frame(self.present.take_cpu_ns());
            }
            self.present.submit(frame)
        }
    }

    /// The painter factory exact2 calls on its render thread at boot: the
    /// present thread starts with no window (its context and shader are
    /// made while exact2 boots) and takes the window when it is attached.
    fn make() -> Result<Box<dyn exact_linux::paint::Backend>, String> {
        let size = *SIZE.lock().unwrap();
        // Performance hints: `debug.expose.hint` is the work target a frame
        // in microseconds (0 turns hints off); 2 ms by default.
        let target = property(c"debug.expose.hint")
            .and_then(|v| v.parse::<i64>().ok())
            .unwrap_or(2000);
        let target = (target > 0).then_some(target * 1000);
        let nice = expose_gles::hint::display_priority();
        let present = Present::spawn(None, Trace)?;
        // One session over both threads: one report a frame (a binder call).
        // Making it is a binder call too, kept off the boot: the session
        // comes from a short-lived thread and is taken up when it arrives.
        let (tx, session) = std::sync::mpsc::channel();
        if let Some(t) = target {
            let tids = [expose_gles::hint::tid(), present.tid()];
            let _ = std::thread::Builder::new()
                .name("expose-hint".into())
                .spawn(move || {
                    let _ = tx.send(expose_gles::hint::Session::new(&tids, t));
                });
        }
        android::log(&format!(
            "expose: render thread nice {nice:?}, hint target {target:?} ns"
        ));
        Ok(Box::new(Recorder::new(
            Logged {
                present,
                frames: 0,
                session: None,
                pending_session: Some(session),
                attached: false,
                held: None,
            },
            size,
        )))
    }

    unsafe fn string(env: *mut JNIEnv, s: jstring) -> String {
        let get = (**env).GetStringUTFChars.expect("jni");
        let release = (**env).ReleaseStringUTFChars.expect("jni");
        let p = get(env, s, std::ptr::null_mut());
        let out = CStr::from_ptr(p).to_string_lossy().into_owned();
        release(env, s, p);
        out
    }

    fn shutdown() {
        if let Some(h) = HOST.lock().unwrap().take() {
            h.stop();
        }
        // The painter (and its present thread) went with the host.
        WINDOW.lock().unwrap().take();
        if let Some(w) = ATTACHED.lock().unwrap().take() {
            // SAFETY: the reference `attach` acquired; nothing uses it now.
            unsafe { ANativeWindow_release(w as *mut c_void) };
        }
    }

    /// Boot before the surface exists, for a surface of `width`×`height` px
    /// at `scale` px per dp whose top `inset_top` px are under the status bar
    /// (the app's `env(safe-area-inset-top)`). `dir` is writable
    /// (device-protected) storage.
    unsafe extern "system" fn boot<D: exact_runner::DataSource + Default + 'static>(
        env: *mut JNIEnv,
        _class: jclass,
        width: jint,
        height: jint,
        scale: jfloat,
        inset_top: jint,
        dir: jstring,
        live: jboolean,
    ) {
        static LOG: std::sync::Once = std::sync::Once::new();
        LOG.call_once(android::redirect_stdio);
        shutdown();
        let dir = string(env, dir);
        std::env::set_var("HOME", &dir);
        std::env::set_var("XDG_DATA_HOME", format!("{dir}/data"));
        std::env::set_var("EXACT_CACHE", format!("{dir}/cache"));
        std::env::set_var("EXACT_ASSETS", format!("{dir}/app"));
        std::env::set_var("EXACT_FONTS", "/system/fonts");
        std::env::set_var("EXACT_FONT", "Roboto");
        std::env::set_var("BENCH_LIVE", if live == JNI_TRUE { "1" } else { "0" });
        std::env::set_var("EXACT_PAINTER", "custom");
        // `adb shell setprop debug.expose.imagelog <frames>`: exact2's picture
        // cache counters in the log every so many frames.
        if let Some(every) = property(c"debug.expose.imagelog") {
            std::env::set_var("EXACT_IMAGE_LOG", every);
        }
        exact_linux::presenter::set_custom_painter("expose", make);
        PRESENTED.store(false, Ordering::Release);
        *SIZE.lock().unwrap() = (width as u32, height as u32);
        let Some((plan, compat)) = APP.get().copied() else {
            return;
        };
        *HOST.lock().unwrap() = Some(android::start::<D>(Launch {
            plan,
            compat,
            window: std::ptr::null_mut(),
            size: (width as u32, height as u32),
            scale,
            insets: [inset_top as f32, 0.0, 0.0, 0.0],
        }));
    }

    /// Hand the booted app its surface; false when the surface is not the
    /// size it booted for (the caller boots again at the surface's size).
    unsafe extern "system" fn attach(
        env: *mut JNIEnv,
        _class: jclass,
        surface: jobject,
        width: jint,
        height: jint,
    ) -> jboolean {
        if *SIZE.lock().unwrap() != (width as u32, height as u32) {
            return JNI_FALSE;
        }
        let host = HOST.lock().unwrap();
        let Some(h) = host.as_ref() else {
            return JNI_FALSE;
        };
        let window = ANativeWindow_fromSurface(env, surface);
        *ATTACHED.lock().unwrap() = Some(window as usize);
        *WINDOW.lock().unwrap() = Some(Window(window));
        h.send(Command::Repaint);
        JNI_TRUE
    }

    /// The benchmark driver's scroll step, pixels.
    unsafe extern "system" fn scroll(_env: *mut JNIEnv, _class: jclass, dy: jfloat) {
        if let Some(h) = HOST.lock().unwrap().as_ref() {
            h.send(Command::Scroll(dy));
        }
    }

    /// A touch (0 down, 1 up, 2 move, 3 cancel), pixels.
    unsafe extern "system" fn touch(
        _env: *mut JNIEnv,
        _class: jclass,
        action: jint,
        x: jfloat,
        y: jfloat,
    ) {
        if let Some(h) = HOST.lock().unwrap().as_ref() {
            h.send(Command::Touch(action, x, y));
        }
    }

    /// Whether a frame has reached the window (after its swap).
    unsafe extern "system" fn first_frame(_env: *mut JNIEnv, _class: jclass) -> jboolean {
        if PRESENTED.load(Ordering::Acquire) {
            JNI_TRUE
        } else {
            JNI_FALSE
        }
    }

    /// The eventfd that becomes readable when a frame reaches the window.
    unsafe extern "system" fn presented_event(_env: *mut JNIEnv, _class: jclass) -> jint {
        presented_fd()
    }

    /// Stop rendering (the surface is being destroyed).
    unsafe extern "system" fn stop(_env: *mut JNIEnv, _class: jclass) {
        shutdown();
    }

    /// Register the natives on `class` (a JNI binary name, e.g.
    /// `dev/exact/expose/listbench/Native`) for app `D` with its plan.
    ///
    /// # Safety
    /// `vm` is the VM `JNI_OnLoad` was handed, called from `JNI_OnLoad`.
    pub unsafe fn on_load<D: exact_runner::DataSource + Default + 'static>(
        vm: *mut jni_sys::JavaVM,
        class: &CStr,
        plan: &'static [u8],
        compat: &'static str,
    ) -> jint {
        let _ = APP.set((plan, compat));
        // The GL driver loads while the app boots (see `Egl::preload`).
        expose_gles::Egl::preload();
        let method =
            |name: &'static CStr, sig: &'static CStr, f: *mut c_void| jni_sys::JNINativeMethod {
                name: name.as_ptr() as *mut _,
                signature: sig.as_ptr() as *mut _,
                fnPtr: f,
            };
        let methods = [
            method(
                c"boot",
                c"(IIFILjava/lang/String;Z)V",
                boot::<D> as *mut c_void,
            ),
            method(
                c"attach",
                c"(Landroid/view/Surface;II)Z",
                attach as *mut c_void,
            ),
            method(c"scroll", c"(F)V", scroll as *mut c_void),
            method(c"touch", c"(IFF)V", touch as *mut c_void),
            method(c"firstFrame", c"()Z", first_frame as *mut c_void),
            method(c"presentedEvent", c"()I", presented_event as *mut c_void),
            method(c"stop", c"()V", stop as *mut c_void),
        ];
        // SAFETY: the VM and environment the loader hands us; the names and
        // signatures are static C strings and the functions match them.
        unsafe {
            let mut env: *mut JNIEnv = std::ptr::null_mut();
            let get_env = (**vm).GetEnv.expect("jni");
            if get_env(
                vm,
                (&mut env as *mut *mut JNIEnv).cast(),
                jni_sys::JNI_VERSION_1_6,
            ) != jni_sys::JNI_OK
            {
                return -1;
            }
            let find = (**env).FindClass.expect("jni");
            let register = (**env).RegisterNatives.expect("jni");
            let cls = find(env, class.as_ptr());
            if cls.is_null() || register(env, cls, methods.as_ptr(), methods.len() as jint) != 0 {
                return -1;
            }
        }
        jni_sys::JNI_VERSION_1_6
    }
}

#[cfg(target_os = "android")]
pub use jni::on_load;
