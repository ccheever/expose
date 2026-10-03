//! Compile and bake `app.contract` into `OUT_DIR/app.plan` (the 10,000
//! messages are the resource's compiled boot value), plus its compatibility
//! id. Shared by the Android library and the desktop runner.

use contract::DataSource;

fn main() {
    let app_dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    for f in ["app.contract", "app.json", "data", "build.rs"] {
        println!("cargo:rerun-if-changed={}", app_dir.join(f).display());
    }
    let plan = contract::compile_path(&app_dir.join("app.contract"))
        .unwrap_or_else(|e| panic!("app.contract:{e}"));
    let baked = contract::bake(plan, exact_listbench_data::ListBench::default())
        .unwrap_or_else(|e| panic!("bake: {e:?}"));
    let out_dir = std::path::PathBuf::from(std::env::var("OUT_DIR").unwrap());
    std::fs::write(out_dir.join("app.plan"), baked.encode()).unwrap();
    let target = std::env::var("TARGET").unwrap_or_default();
    let manifest = contract::Manifest::read(&app_dir).unwrap_or_else(|e| panic!("app.json: {e}"));
    let source = exact_listbench_data::ListBench::default();
    let compat =
        exact_bake::compatibility_id(&app_dir, "linux", &target, &manifest, Some(source.grants()))
            .unwrap_or_else(|e| panic!("compatibility id: {e}"));
    std::fs::write(out_dir.join("compat.json"), compat.to_json()).unwrap();
}
