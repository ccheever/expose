//! List Bench on Expose's exact2 UI layer, on Android: the baked plan and its
//! data source, registered on `dev.exact.expose.listbench.Native` (the
//! natives are `expose-android`'s).

/// The baked plan, written by `build.rs`.
#[cfg(target_os = "android")]
const PLAN: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/app.plan"));
/// The compatibility id and its inputs, written by `build.rs`.
#[cfg(target_os = "android")]
const COMPAT: &str = include_str!(concat!(env!("OUT_DIR"), "/compat.json"));

/// # Safety
/// Called by the VM when it loads this library.
#[cfg(target_os = "android")]
#[no_mangle]
pub unsafe extern "system" fn JNI_OnLoad(
    vm: *mut jni_sys::JavaVM,
    _reserved: *mut std::ffi::c_void,
) -> jni_sys::jint {
    expose_android::on_load::<exact_listbench_data::ListBench>(
        vm,
        c"dev/exact/expose/listbench/Native",
        PLAN,
        COMPAT,
    )
}
