//! Developer-visible host window backend — stub.
//!
//! This crate will present rendered frames in a real host window (likely via
//! winit plus softbuffer or wgpu) so a developer can watch scenarios run. It
//! is intentionally empty in this increment: the base slice is proven
//! headless first, and windowing/GPU dependencies are added only when this
//! backend lands.
//!
//! When implemented it must implement `expose_scene::backend::RenderBackend`
//! and reuse the same scene, input, and semantic fixtures as the headless
//! backend — it gets no interfaces of its own.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — the host
// window backend is required by the base slice but is a later increment; the
// portability contract (backends implement product interfaces) already binds
// it via the RenderBackend trait in expose-scene.
