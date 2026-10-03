//! Expose's GPU compositor: OpenGL ES 3.0, one shader, retained layers.
//!
//! Every primitive of a display list is one instance of a four-vertex strip;
//! a list is drawn with one `glDrawArraysInstanced` per picture it samples.
//! A layer's instances are uploaded once, into a buffer with one vertex array
//! per batch, and drawn again each frame at a new offset (a uniform) until
//! the producer frees it: scrolling a list of unchanged rows uploads nothing
//! and issues one draw a row. The fragment shader is the CPU compositor's
//! coverage math (`expose_display::cpu`): a rounded rect's signed distance
//! with half a pixel of antialiasing, an optional ring hole, the instance's
//! rounded clip and the draw's, premultiplied source-over.
//!
//! [`present`] runs a renderer on its own thread over a window, so the
//! producer records frame N+1 while frame N is drawn and swapped (Android's
//! UI-thread / RenderThread split).

#[cfg(target_os = "android")]
pub mod ffi;
#[cfg(target_os = "android")]
pub mod hint;
#[cfg(target_os = "android")]
mod renderer;
#[cfg(target_os = "android")]
pub use renderer::*;

/// The vertex shader: a unit strip stretched over the instance's rect (a
/// solid grown by a pixel for its antialiased edge), texture coordinates
/// carried along, everything else flat.
pub const VERTEX: &str = r#"#version 300 es
precision highp float;
layout(location = 0) in vec4 a_rect;
layout(location = 1) in vec4 a_radii;
layout(location = 2) in vec4 a_inner;
layout(location = 3) in vec4 a_inner_radii;
layout(location = 4) in vec4 a_uv;
layout(location = 5) in vec4 a_clip;
layout(location = 6) in vec4 a_clip_radii;
layout(location = 7) in vec4 a_color;
layout(location = 8) in uint a_kind;
uniform vec2 u_viewport;
uniform vec2 u_offset;
uniform vec4 u_clip;
uniform vec4 u_clip_radii;
out vec2 v_pos;
out vec2 v_uv;
flat out vec4 v_rect;
flat out vec4 v_radii;
flat out vec4 v_inner;
flat out vec4 v_inner_radii;
flat out vec4 v_clip;
flat out vec4 v_clip_radii;
flat out vec4 v_color;
flat out uint v_kind;
// Bits of v_kind above the low byte: which coverage terms the pixels need.
// A square clip is applied here, to the quad, so its pixels test nothing.
const uint ROUND = 256u;
const uint RING = 512u;
const uint CLIP = 1024u;
const uint UCLIP = 2048u;
void main() {
    vec2 corner = vec2(float(gl_VertexID & 1), float(gl_VertexID >> 1));
    bool solid = a_kind != 1u;
    float pad = solid ? 1.0 : 0.0;
    bool clip_round = any(greaterThan(a_clip_radii, vec4(0.0)));
    bool uclip_round = any(greaterThan(u_clip_radii, vec4(0.0)));
    vec2 lo = a_rect.xy - pad;
    vec2 hi = a_rect.zw + pad;
    // Square clips cut the quad (rounded ones only bound it).
    lo = max(lo, a_clip.xy - (clip_round ? 1.0 : 0.0));
    hi = min(hi, a_clip.zw + (clip_round ? 1.0 : 0.0));
    lo = max(lo, u_clip.xy - u_offset - (uclip_round ? 1.0 : 0.0));
    hi = min(hi, u_clip.zw - u_offset + (uclip_round ? 1.0 : 0.0));
    hi = max(hi, lo);
    vec2 p = mix(lo, hi, corner);
    vec2 size = max(a_rect.zw - a_rect.xy, vec2(1e-6));
    v_uv = mix(a_uv.xy, a_uv.zw, (p - a_rect.xy) / size);
    v_pos = p;
    vec2 device = p + u_offset;
    gl_Position = vec4(device.x / u_viewport.x * 2.0 - 1.0, 1.0 - device.y / u_viewport.y * 2.0, 0.0, 1.0);
    uint flags = a_kind;
    if (solid && any(greaterThan(a_radii, vec4(0.0)))) flags |= ROUND;
    if (a_inner.z > a_inner.x) flags |= RING;
    if (clip_round) flags |= CLIP;
    if (uclip_round) flags |= UCLIP;
    v_rect = a_rect;
    v_radii = a_radii;
    v_inner = a_inner;
    v_inner_radii = a_inner_radii;
    v_clip = a_clip;
    v_clip_radii = a_clip_radii;
    v_color = a_color;
    v_kind = flags;
}
"#;

/// The fragment shader (see the module comment).
pub const FRAGMENT: &str = r#"#version 300 es
precision highp float;
in vec2 v_pos;
in vec2 v_uv;
flat in vec4 v_rect;
flat in vec4 v_radii;
flat in vec4 v_inner;
flat in vec4 v_inner_radii;
flat in vec4 v_clip;
flat in vec4 v_clip_radii;
flat in vec4 v_color;
flat in uint v_kind;
uniform vec2 u_offset;
uniform vec4 u_clip;
uniform vec4 u_clip_radii;
uniform sampler2D u_mask;
uniform sampler2D u_image;
out vec4 o_color;
float sd(vec2 p, vec4 r, vec4 radii) {
    vec2 c = (r.xy + r.zw) * 0.5;
    vec2 h = (r.zw - r.xy) * 0.5;
    vec2 q = p - c;
    float rr = q.x < 0.0 ? (q.y < 0.0 ? radii.x : radii.w) : (q.y < 0.0 ? radii.y : radii.z);
    rr = clamp(rr, 0.0, min(h.x, h.y));
    vec2 d = abs(q) - h + rr;
    return min(max(d.x, d.y), 0.0) + length(max(d, 0.0)) - rr;
}
void main() {
    uint kind = v_kind & 255u;
    float cov = 1.0;
    if ((v_kind & 256u) != 0u) {
        cov = clamp(0.5 - sd(v_pos, v_rect, v_radii), 0.0, 1.0);
    } else if (kind != 1u) {
        // A square rect: the box's antialiased edge, no corner math.
        vec2 e = min(v_pos - v_rect.xy, v_rect.zw - v_pos);
        cov = clamp(min(e.x, e.y) + 0.5, 0.0, 1.0);
    }
    if ((v_kind & 512u) != 0u) cov *= clamp(0.5 + sd(v_pos, v_inner, v_inner_radii), 0.0, 1.0);
    if ((v_kind & 1024u) != 0u) cov *= clamp(0.5 - sd(v_pos, v_clip, v_clip_radii), 0.0, 1.0);
    if ((v_kind & 2048u) != 0u) cov *= clamp(0.5 - sd(v_pos + u_offset, u_clip, u_clip_radii), 0.0, 1.0);
    vec4 c = v_color;
    if (kind == 1u) c *= texture(u_mask, v_uv).r;
    else if (kind == 2u) c = texture(u_image, v_uv) * v_color.a;
    else if (kind == 3u) c *= texture(u_image, v_uv).a;
    o_color = c * cov;
}
"#;
