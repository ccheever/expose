/* QEMU virt-8.2, 128 MiB. Keep the low 2 MiB of RAM free for the DTB. */
ENTRY(_start)
SECTIONS {
    . = 0x40200000;
    __start = .;
    .text : { KEEP(*(.entry)) *(.text .text.*) }
    . = ALIGN(4096);
    __ro = .;
    .rodata : { *(.rodata .rodata.*) }
    . = ALIGN(4096);
    __rw = .;
    .data : { *(.data .data.*) *(.got .got.*) }
    .bss (NOLOAD) : ALIGN(16) {
        __bss = .;
        *(.bss .bss.* COMMON)
        . = ALIGN(16);
        __bss_end = .;
    }
    . = ALIGN(4096);
    __stack_guard = .;
    . += 4096;
    __stack = .;
    . += 16384;
    __stack_top = .;
    .user : ALIGN(4096) { KEEP(*(.user)) }
    __end = ALIGN(4096);
    ASSERT(SIZEOF(.user) <= 4096, "EL0 stub exceeds its code page")
    ASSERT(__end - __start <= 0x200000, "image exceeds the RAM page table")
    /DISCARD/ : { *(.eh_frame*) *(.comment*) }
}
