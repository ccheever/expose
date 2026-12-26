.section .entry,"ax"
.global _start
_start:
    msr daifset, #0xf
    mrs x0, CurrentEL
    cmp x0, #4
    b.ne halt
    msr spsel, #1
    adr x0, __stack_top
    mov sp, x0
    adr x0, vectors
    msr vbar_el1, x0
    isb
    adr x0, __bss
    adr x1, __bss_end
1:  cmp x0, x1
    b.hs boot
    stp xzr, xzr, [x0], #16
    b 1b

halt:
    wfe
    b halt

.balign 2048
vectors:
    // Only synchronous exceptions from AArch64 EL0 return to the supervisor.
    .rept 8
    b halt
    .balign 128
    .endr
    b from_user
    .balign 128
    .rept 7
    b halt
    .balign 128
    .endr

.text
// enter(frame) returns on the next trap. Preserve the Rust caller's
// nonvolatile registers and keep the frame pointer on the EL1 stack.
.global enter
enter:
    sub sp, sp, #112
    stp x19, x20, [sp, #0]
    stp x21, x22, [sp, #16]
    stp x23, x24, [sp, #32]
    stp x25, x26, [sp, #48]
    stp x27, x28, [sp, #64]
    stp x29, x30, [sp, #80]
    str x0, [sp, #96]

    mov x30, x0
    ldp x0, x1, [x30, #248]
    msr elr_el1, x0
    msr spsr_el1, x1
    // The test task is register-only. EL0 has no writable pages.
    msr sp_el0, xzr
    ldp x0, x1, [x30, #0]
    ldp x2, x3, [x30, #16]
    ldp x4, x5, [x30, #32]
    ldp x6, x7, [x30, #48]
    ldp x8, x9, [x30, #64]
    ldp x10, x11, [x30, #80]
    ldp x12, x13, [x30, #96]
    ldp x14, x15, [x30, #112]
    ldp x16, x17, [x30, #128]
    ldp x18, x19, [x30, #144]
    ldp x20, x21, [x30, #160]
    ldp x22, x23, [x30, #176]
    ldp x24, x25, [x30, #192]
    ldp x26, x27, [x30, #208]
    ldp x28, x29, [x30, #224]
    ldr x30, [x30, #240]
    eret

from_user:
    str x30, [sp, #104]
    ldr x30, [sp, #96]
    stp x0, x1, [x30, #0]
    stp x2, x3, [x30, #16]
    stp x4, x5, [x30, #32]
    stp x6, x7, [x30, #48]
    stp x8, x9, [x30, #64]
    stp x10, x11, [x30, #80]
    stp x12, x13, [x30, #96]
    stp x14, x15, [x30, #112]
    stp x16, x17, [x30, #128]
    stp x18, x19, [x30, #144]
    stp x20, x21, [x30, #160]
    stp x22, x23, [x30, #176]
    stp x24, x25, [x30, #192]
    stp x26, x27, [x30, #208]
    stp x28, x29, [x30, #224]
    ldr x0, [sp, #104]
    str x0, [x30, #240]
    mrs x0, elr_el1
    mrs x1, spsr_el1
    stp x0, x1, [x30, #248]

    ldp x19, x20, [sp, #0]
    ldp x21, x22, [sp, #16]
    ldp x23, x24, [sp, #32]
    ldp x25, x26, [sp, #48]
    ldp x27, x28, [sp, #64]
    ldp x29, x30, [sp, #80]
    add sp, sp, #112
    ret
