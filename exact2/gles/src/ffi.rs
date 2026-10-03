//! The EGL and OpenGL ES 3.0 entry points the compositor uses, declared by
//! hand (a few dozen functions; no loader, no generated bindings).
#![allow(
    non_snake_case,
    non_camel_case_types,
    dead_code,
    clippy::upper_case_acronyms
)]

use std::ffi::{c_char, c_void};

pub type GLenum = u32;
pub type GLuint = u32;
pub type GLint = i32;
pub type GLsizei = i32;
pub type GLboolean = u8;
pub type GLbitfield = u32;
pub type GLfloat = f32;
pub type GLsizeiptr = isize;
pub type GLintptr = isize;

pub type EGLDisplay = *mut c_void;
pub type EGLConfig = *mut c_void;
pub type EGLContext = *mut c_void;
pub type EGLSurface = *mut c_void;
pub type EGLint = i32;
pub type EGLBoolean = u32;

pub const GL_TRIANGLE_STRIP: GLenum = 0x0005;
pub const GL_BLEND: GLenum = 0x0BE2;
pub const GL_SCISSOR_TEST: GLenum = 0x0C11;
pub const GL_DEPTH_TEST: GLenum = 0x0B71;
pub const GL_DITHER: GLenum = 0x0BD0;
pub const GL_ONE: GLenum = 1;
pub const GL_ONE_MINUS_SRC_ALPHA: GLenum = 0x0303;
pub const GL_COLOR_BUFFER_BIT: GLbitfield = 0x4000;
pub const GL_ARRAY_BUFFER: GLenum = 0x8892;
pub const GL_STATIC_DRAW: GLenum = 0x88E4;
pub const GL_DYNAMIC_DRAW: GLenum = 0x88E8;
pub const GL_STREAM_DRAW: GLenum = 0x88E0;
pub const GL_FLOAT: GLenum = 0x1406;
pub const GL_UNSIGNED_BYTE: GLenum = 0x1401;
pub const GL_UNSIGNED_INT: GLenum = 0x1405;
pub const GL_TEXTURE_2D: GLenum = 0x0DE1;
pub const GL_TEXTURE0: GLenum = 0x84C0;
pub const GL_TEXTURE_MIN_FILTER: GLenum = 0x2801;
pub const GL_TEXTURE_MAG_FILTER: GLenum = 0x2800;
pub const GL_TEXTURE_WRAP_S: GLenum = 0x2802;
pub const GL_TEXTURE_WRAP_T: GLenum = 0x2803;
pub const GL_NEAREST: GLint = 0x2600;
pub const GL_LINEAR: GLint = 0x2601;
pub const GL_LINEAR_MIPMAP_LINEAR: GLint = 0x2703;
pub const GL_CLAMP_TO_EDGE: GLint = 0x812F;
pub const GL_R8: GLint = 0x8229;
pub const GL_RED: GLenum = 0x1903;
pub const GL_RGBA: GLenum = 0x1908;
pub const GL_RGBA8: GLint = 0x8058;
pub const GL_UNPACK_ALIGNMENT: GLenum = 0x0CF5;
pub const GL_PACK_ALIGNMENT: GLenum = 0x0D05;
pub const GL_VERTEX_SHADER: GLenum = 0x8B31;
pub const GL_FRAGMENT_SHADER: GLenum = 0x8B30;
pub const GL_COMPILE_STATUS: GLenum = 0x8B81;
pub const GL_LINK_STATUS: GLenum = 0x8B82;
pub const GL_INFO_LOG_LENGTH: GLenum = 0x8B84;
pub const GL_FRAMEBUFFER: GLenum = 0x8D40;
pub const GL_NO_ERROR: GLenum = 0;
pub const GL_RENDERER: GLenum = 0x1F01;
pub const GL_VERSION: GLenum = 0x1F02;
pub const GL_COLOR_ATTACHMENT0: GLenum = 0x8CE0;
pub const GL_RENDERBUFFER: GLenum = 0x8D41;
pub const GL_FRAMEBUFFER_COMPLETE: GLenum = 0x8CD5;

pub const EGL_DEFAULT_DISPLAY: *mut c_void = std::ptr::null_mut();
pub const EGL_NO_CONTEXT: EGLContext = std::ptr::null_mut();
pub const EGL_NO_SURFACE: EGLSurface = std::ptr::null_mut();
pub const EGL_NONE: EGLint = 0x3038;
pub const EGL_RED_SIZE: EGLint = 0x3024;
pub const EGL_GREEN_SIZE: EGLint = 0x3023;
pub const EGL_BLUE_SIZE: EGLint = 0x3022;
pub const EGL_ALPHA_SIZE: EGLint = 0x3021;
pub const EGL_DEPTH_SIZE: EGLint = 0x3025;
pub const EGL_STENCIL_SIZE: EGLint = 0x3026;
pub const EGL_SURFACE_TYPE: EGLint = 0x3033;
pub const EGL_WINDOW_BIT: EGLint = 0x0004;
pub const EGL_PBUFFER_BIT: EGLint = 0x0001;
pub const EGL_RENDERABLE_TYPE: EGLint = 0x3040;
pub const EGL_OPENGL_ES3_BIT: EGLint = 0x0040;
pub const EGL_CONTEXT_CLIENT_VERSION: EGLint = 0x3098;
pub const EGL_WIDTH: EGLint = 0x3057;
pub const EGL_HEIGHT: EGLint = 0x3056;

#[cfg_attr(target_os = "android", link(name = "EGL"))]

extern "C" {
    pub fn eglGetDisplay(id: *mut c_void) -> EGLDisplay;
    pub fn eglInitialize(d: EGLDisplay, major: *mut EGLint, minor: *mut EGLint) -> EGLBoolean;
    pub fn eglChooseConfig(
        d: EGLDisplay,
        attribs: *const EGLint,
        configs: *mut EGLConfig,
        size: EGLint,
        n: *mut EGLint,
    ) -> EGLBoolean;
    pub fn eglCreateContext(
        d: EGLDisplay,
        c: EGLConfig,
        share: EGLContext,
        attribs: *const EGLint,
    ) -> EGLContext;
    pub fn eglCreateWindowSurface(
        d: EGLDisplay,
        c: EGLConfig,
        win: *mut c_void,
        attribs: *const EGLint,
    ) -> EGLSurface;
    pub fn eglCreatePbufferSurface(
        d: EGLDisplay,
        c: EGLConfig,
        attribs: *const EGLint,
    ) -> EGLSurface;
    pub fn eglMakeCurrent(
        d: EGLDisplay,
        draw: EGLSurface,
        read: EGLSurface,
        ctx: EGLContext,
    ) -> EGLBoolean;
    pub fn eglSwapBuffers(d: EGLDisplay, s: EGLSurface) -> EGLBoolean;
    pub fn eglSwapInterval(d: EGLDisplay, interval: EGLint) -> EGLBoolean;
    pub fn eglDestroySurface(d: EGLDisplay, s: EGLSurface) -> EGLBoolean;
    pub fn eglDestroyContext(d: EGLDisplay, c: EGLContext) -> EGLBoolean;
    pub fn eglTerminate(d: EGLDisplay) -> EGLBoolean;
    pub fn eglGetError() -> EGLint;
}

#[cfg_attr(target_os = "android", link(name = "GLESv3"))]

extern "C" {
    pub fn glGetString(name: GLenum) -> *const u8;
    pub fn glGetError() -> GLenum;
    pub fn glViewport(x: GLint, y: GLint, w: GLsizei, h: GLsizei);
    pub fn glScissor(x: GLint, y: GLint, w: GLsizei, h: GLsizei);
    pub fn glEnable(cap: GLenum);
    pub fn glDisable(cap: GLenum);
    pub fn glBlendFunc(s: GLenum, d: GLenum);
    pub fn glClearColor(r: GLfloat, g: GLfloat, b: GLfloat, a: GLfloat);
    pub fn glClear(mask: GLbitfield);
    pub fn glCreateShader(kind: GLenum) -> GLuint;
    pub fn glShaderSource(s: GLuint, n: GLsizei, src: *const *const c_char, len: *const GLint);
    pub fn glCompileShader(s: GLuint);
    pub fn glGetShaderiv(s: GLuint, p: GLenum, out: *mut GLint);
    pub fn glGetShaderInfoLog(s: GLuint, max: GLsizei, len: *mut GLsizei, log: *mut c_char);
    pub fn glCreateProgram() -> GLuint;
    pub fn glAttachShader(p: GLuint, s: GLuint);
    pub fn glLinkProgram(p: GLuint);
    pub fn glGetProgramiv(p: GLuint, pname: GLenum, out: *mut GLint);
    pub fn glGetProgramInfoLog(p: GLuint, max: GLsizei, len: *mut GLsizei, log: *mut c_char);
    pub fn glUseProgram(p: GLuint);
    pub fn glGetUniformLocation(p: GLuint, name: *const c_char) -> GLint;
    pub fn glUniform1i(loc: GLint, v: GLint);
    pub fn glUniform2f(loc: GLint, a: GLfloat, b: GLfloat);
    pub fn glUniform4f(loc: GLint, a: GLfloat, b: GLfloat, c: GLfloat, d: GLfloat);
    pub fn glGenBuffers(n: GLsizei, out: *mut GLuint);
    pub fn glDeleteBuffers(n: GLsizei, b: *const GLuint);
    pub fn glBindBuffer(target: GLenum, b: GLuint);
    pub fn glBufferData(target: GLenum, size: GLsizeiptr, data: *const c_void, usage: GLenum);
    pub fn glBufferSubData(target: GLenum, offset: GLintptr, size: GLsizeiptr, data: *const c_void);
    pub fn glGenVertexArrays(n: GLsizei, out: *mut GLuint);
    pub fn glDeleteVertexArrays(n: GLsizei, a: *const GLuint);
    pub fn glBindVertexArray(a: GLuint);
    pub fn glEnableVertexAttribArray(i: GLuint);
    pub fn glVertexAttribPointer(
        i: GLuint,
        size: GLint,
        kind: GLenum,
        normalized: GLboolean,
        stride: GLsizei,
        offset: *const c_void,
    );
    pub fn glVertexAttribIPointer(
        i: GLuint,
        size: GLint,
        kind: GLenum,
        stride: GLsizei,
        offset: *const c_void,
    );
    pub fn glVertexAttribDivisor(i: GLuint, divisor: GLuint);
    pub fn glDrawArraysInstanced(mode: GLenum, first: GLint, count: GLsizei, instances: GLsizei);
    pub fn glGenTextures(n: GLsizei, out: *mut GLuint);
    pub fn glDeleteTextures(n: GLsizei, t: *const GLuint);
    pub fn glBindTexture(target: GLenum, t: GLuint);
    pub fn glActiveTexture(unit: GLenum);
    pub fn glTexParameteri(target: GLenum, p: GLenum, v: GLint);
    pub fn glTexImage2D(
        target: GLenum,
        level: GLint,
        internal: GLint,
        w: GLsizei,
        h: GLsizei,
        border: GLint,
        format: GLenum,
        kind: GLenum,
        data: *const c_void,
    );
    pub fn glTexSubImage2D(
        target: GLenum,
        level: GLint,
        x: GLint,
        y: GLint,
        w: GLsizei,
        h: GLsizei,
        format: GLenum,
        kind: GLenum,
        data: *const c_void,
    );
    pub fn glGenerateMipmap(target: GLenum);
    pub fn glPixelStorei(p: GLenum, v: GLint);
    pub fn glReadPixels(
        x: GLint,
        y: GLint,
        w: GLsizei,
        h: GLsizei,
        format: GLenum,
        kind: GLenum,
        data: *mut c_void,
    );
    pub fn glFinish();
    pub fn glFlush();
    pub fn glGenFramebuffers(n: GLsizei, out: *mut GLuint);
    pub fn glBindFramebuffer(target: GLenum, fb: GLuint);
    pub fn glGenRenderbuffers(n: GLsizei, out: *mut GLuint);
    pub fn glBindRenderbuffer(target: GLenum, rb: GLuint);
    pub fn glRenderbufferStorage(target: GLenum, internal: GLenum, w: GLsizei, h: GLsizei);
    pub fn glFramebufferRenderbuffer(
        target: GLenum,
        attachment: GLenum,
        rbtarget: GLenum,
        rb: GLuint,
    );
    pub fn glCheckFramebufferStatus(target: GLenum) -> GLenum;
}
