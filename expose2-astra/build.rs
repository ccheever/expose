fn main() {
    println!("cargo:rerun-if-changed=virt.ld");
    let root = std::env::var("CARGO_MANIFEST_DIR").unwrap();
    println!("cargo:rustc-link-arg-bin=virt=-T{root}/virt.ld");
}
