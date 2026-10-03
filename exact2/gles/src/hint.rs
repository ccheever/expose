//! Android's performance hints (ADPF, `APerformanceHint`, API 33): a thread
//! that draws frames tells the system how long each frame's work took
//! against a target, and the system places and clocks the thread to meet it
//! — what HWUI does for an app's UI thread and RenderThread, which the
//! framework otherwise boosts alone. Looked up at run time (the library is
//! built for API 31, where the calls do not exist).

use std::ffi::{c_void, CStr};
use std::sync::OnceLock;

type GetManager = unsafe extern "C" fn() -> *mut c_void;
type CreateSession = unsafe extern "C" fn(*mut c_void, *const i32, usize, i64) -> *mut c_void;
type Report = unsafe extern "C" fn(*mut c_void, i64) -> i32;
type Close = unsafe extern "C" fn(*mut c_void);

struct Api {
    manager: *mut c_void,
    create: CreateSession,
    report: Report,
    close: Close,
}
// SAFETY: the manager is a process-wide singleton; the calls are thread-safe.
unsafe impl Send for Api {}
unsafe impl Sync for Api {}

extern "C" {
    fn dlopen(name: *const std::ffi::c_char, flags: i32) -> *mut c_void;
    fn dlsym(handle: *mut c_void, name: *const std::ffi::c_char) -> *mut c_void;
}

fn api() -> Option<&'static Api> {
    static API: OnceLock<Option<Api>> = OnceLock::new();
    API.get_or_init(|| {
        // SAFETY: libandroid is loaded in every app; symbols are checked.
        unsafe {
            let lib = dlopen(c"libandroid.so".as_ptr(), 1);
            if lib.is_null() {
                return None;
            }
            let sym = |n: &CStr| {
                let p = dlsym(lib, n.as_ptr());
                (!p.is_null()).then_some(p)
            };
            let get: GetManager = std::mem::transmute(sym(c"APerformanceHint_getManager")?);
            let manager = get();
            if manager.is_null() {
                return None;
            }
            Some(Api {
                manager,
                create: std::mem::transmute::<*mut c_void, CreateSession>(sym(
                    c"APerformanceHint_createSession",
                )?),
                report: std::mem::transmute::<*mut c_void, Report>(sym(
                    c"APerformanceHint_reportActualWorkDuration",
                )?),
                close: std::mem::transmute::<*mut c_void, Close>(sym(
                    c"APerformanceHint_closeSession",
                )?),
            })
        }
    })
    .as_ref()
}

/// This thread's id.
pub fn tid() -> i32 {
    // SAFETY: gettid has no preconditions.
    unsafe { libc_gettid() }
}

extern "C" {
    #[link_name = "gettid"]
    fn libc_gettid() -> i32;
    fn clock_gettime(clock: i32, ts: *mut [i64; 2]) -> i32;
    fn setpriority(which: i32, who: u32, prio: i32) -> i32;
}

/// This thread's CPU time, nanoseconds.
pub fn thread_cpu_ns() -> i64 {
    let mut ts = [0i64; 2];
    // SAFETY: CLOCK_THREAD_CPUTIME_ID (3) into a timespec.
    unsafe { clock_gettime(3, &mut ts) };
    ts[0] * 1_000_000_000 + ts[1]
}

/// Ask for a display thread's niceness (Android's THREAD_PRIORITY_DISPLAY
/// and below); the first the system allows. Returns the one set.
pub fn display_priority() -> Option<i32> {
    for nice in [-10, -8, -4] {
        // SAFETY: PRIO_PROCESS (0) of this thread.
        if unsafe { setpriority(0, tid() as u32, nice) } == 0 {
            return Some(nice);
        }
    }
    None
}

/// Frames a report covers: a report is a binder call (a twelfth of a
/// light frame's work on this phone), so the per-frame mean goes every
/// fourth frame — the controller sees the same work a frame, a quarter as
/// often.
const FRAMES_A_REPORT: i64 = 4;

/// A hint session over some threads.
pub struct Session {
    session: *mut c_void,
    last_cpu: i64,
    pending: i64,
    frames: i64,
}
// SAFETY: the session handle may be used from any thread.
unsafe impl Send for Session {}

impl Session {
    /// A session for `tids` aiming at `target_ns` of work a frame.
    pub fn new(tids: &[i32], target_ns: i64) -> Option<Session> {
        let api = api()?;
        // SAFETY: a valid manager and tid list.
        let session = unsafe { (api.create)(api.manager, tids.as_ptr(), tids.len(), target_ns) };
        (!session.is_null()).then_some(Session {
            session,
            last_cpu: thread_cpu_ns(),
            pending: 0,
            frames: 0,
        })
    }

    /// Report this thread's CPU time since the last report, plus `other`
    /// nanoseconds of the session's other threads, as a frame's work.
    pub fn frame(&mut self, other: i64) {
        let now = thread_cpu_ns();
        self.pending += now - self.last_cpu + other;
        self.last_cpu = now;
        self.frames += 1;
        if self.frames < FRAMES_A_REPORT {
            return;
        }
        let work = (self.pending / self.frames).max(1);
        self.pending = 0;
        self.frames = 0;
        if let Some(api) = api() {
            // SAFETY: a live session.
            unsafe { (api.report)(self.session, work) };
        }
    }
}

impl Drop for Session {
    fn drop(&mut self) {
        if let Some(api) = api() {
            // SAFETY: closes the session this value made.
            unsafe { (api.close)(self.session) };
        }
    }
}
