//! List Bench on Expose's exact2 UI layer, on Android.
//!
//! The JNI surface of `dev.exact.expose.listbench.Native`: exact2 runs on its
//! own render thread (exact2's Android loop: an ALooper paced by
//! AChoreographer), its paint walk recorded by Expose's recorder; Expose's
//! GPU compositor draws each frame on a present thread into the
//! SurfaceView's window. The activity owns lifecycle, input and the shared
//! benchmark driver, nothing else.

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
    use std::sync::Mutex;

    /// The baked plan, written by `build.rs`.
    const PLAN: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/app.plan"));
    /// The compatibility id and its inputs, written by `build.rs`.
    const COMPAT: &str = include_str!(concat!(env!("OUT_DIR"), "/compat.json"));

    static HOST: Mutex<Option<Handle>> = Mutex::new(None);
    /// The size the app booted at (device pixels): the surface it expects.
    static SIZE: Mutex<(u32, u32)> = Mutex::new((0, 0));
    /// A window handed over and not yet taken by the painter.
    static WINDOW: Mutex<Option<Window>> = Mutex::new(None);
    /// The window attached, released when the host stops.
    static ATTACHED: Mutex<Option<usize>> = Mutex::new(None);
    /// Whether a frame has reached the window.
    static PRESENTED: AtomicBool = AtomicBool::new(false);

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
        let session = target.and_then(|t| {
            expose_gles::hint::Session::new(&[expose_gles::hint::tid(), present.tid()], t)
        });
        android::log(&format!(
            "expose: render thread nice {nice:?}, hint target {target:?} ns, session {}",
            session.is_some()
        ));
        Ok(Box::new(Recorder::new(
            Logged {
                present,
                frames: 0,
                session,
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

    fn stop() {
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
    /// at `scale` px per dp. `dir` is writable (device-protected) storage.
    #[no_mangle]
    pub unsafe extern "system" fn Java_dev_exact_expose_listbench_Native_boot(
        env: *mut JNIEnv,
        _class: jclass,
        width: jint,
        height: jint,
        scale: jfloat,
        dir: jstring,
        live: jboolean,
    ) {
        static LOG: std::sync::Once = std::sync::Once::new();
        LOG.call_once(android::redirect_stdio);
        stop();
        let dir = string(env, dir);
        std::env::set_var("HOME", &dir);
        std::env::set_var("XDG_DATA_HOME", format!("{dir}/data"));
        std::env::set_var("EXACT_CACHE", format!("{dir}/cache"));
        std::env::set_var("EXACT_ASSETS", format!("{dir}/app"));
        std::env::set_var("EXACT_FONTS", "/system/fonts");
        std::env::set_var("EXACT_FONT", "Roboto");
        std::env::set_var("BENCH_LIVE", if live == JNI_TRUE { "1" } else { "0" });
        std::env::set_var("EXACT_PAINTER", "custom");
        exact_linux::presenter::set_custom_painter("expose", make);
        PRESENTED.store(false, Ordering::Release);
        *SIZE.lock().unwrap() = (width as u32, height as u32);
        *HOST.lock().unwrap() = Some(android::start::<exact_listbench_data::ListBench>(Launch {
            plan: PLAN,
            compat: COMPAT,
            window: std::ptr::null_mut(),
            size: (width as u32, height as u32),
            scale,
        }));
    }

    /// Hand the booted app its surface; false when the surface is not the
    /// size it booted for (the caller boots again at the surface's size).
    #[no_mangle]
    pub unsafe extern "system" fn Java_dev_exact_expose_listbench_Native_attach(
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
    #[no_mangle]
    pub unsafe extern "system" fn Java_dev_exact_expose_listbench_Native_scroll(
        _env: *mut JNIEnv,
        _class: jclass,
        dy: jfloat,
    ) {
        if let Some(h) = HOST.lock().unwrap().as_ref() {
            h.send(Command::Scroll(dy));
        }
    }

    /// A touch (0 down, 1 up, 2 move, 3 cancel), pixels.
    #[no_mangle]
    pub unsafe extern "system" fn Java_dev_exact_expose_listbench_Native_touch(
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
    #[no_mangle]
    pub unsafe extern "system" fn Java_dev_exact_expose_listbench_Native_firstFrame(
        _env: *mut JNIEnv,
        _class: jclass,
    ) -> jboolean {
        if PRESENTED.load(Ordering::Acquire) {
            JNI_TRUE
        } else {
            JNI_FALSE
        }
    }

    /// Stop rendering (the surface is being destroyed).
    #[no_mangle]
    pub unsafe extern "system" fn Java_dev_exact_expose_listbench_Native_stop(
        _env: *mut JNIEnv,
        _class: jclass,
    ) {
        stop();
    }
}
