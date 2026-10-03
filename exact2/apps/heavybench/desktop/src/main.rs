//! `heavybench-desktop`: this app headless on Expose's UI layer (see `expose-desktop`).

const PLAN: &[u8] = include_bytes!(concat!(env!("OUT_DIR"), "/app.plan"));
const COMPAT: &str = include_str!(concat!(env!("OUT_DIR"), "/compat.json"));

fn main() {
    expose_desktop::main::<heavybench_data::Heavy>(PLAN, COMPAT);
}
