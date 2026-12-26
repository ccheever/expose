//! @ref LLP 0170#virtual-board — a fixed map for virt-8.2, never a phone map
use core::arch::asm;
use core::ptr::{addr_of, addr_of_mut};

pub const UART: usize = 0x0900_0000;
const PAGE: usize = 4096;
const VALID: u64 = 0b11; // table or level-3 page
const ACCESSED: u64 = 1 << 10;
const RAM: u64 = VALID | ACCESSED | (0b11 << 8); // inner shareable, MAIR[0]
const RO: u64 = 1 << 7;
const USER: u64 = 1 << 6;
const PXN: u64 = 1 << 53;
const UXN: u64 = 1 << 54;
const DATA: u64 = RAM | PXN | UXN;
const DEVICE: u64 = VALID | ACCESSED | (1 << 2) | PXN | UXN; // MAIR[1]

#[repr(C, align(4096))]
struct Tables {
    root: [u64; 512],
    low: [u64; 512],
    high: [u64; 512],
    io: [u64; 512],
    ram: [u64; 512],
}

static mut TABLES: Tables = Tables {
    root: [0; 512],
    low: [0; 512],
    high: [0; 512],
    io: [0; 512],
    ram: [0; 512],
};

extern "C" {
    pub static __start: u8;
    static __ro: u8;
    static __rw: u8;
    static __stack_guard: u8;
    static __stack: u8;
    static __stack_top: u8;
    pub static agent: u8;
}

impl Tables {
    fn map_ram(&mut self, start: usize, end: usize, flags: u64) {
        for page in (start..end).step_by(PAGE) {
            let slot = (page - addr_of!(__start) as usize) / PAGE;
            self.ram[slot] = page as u64 | flags;
        }
    }
}

/// # Safety
/// Called exactly once, on the single boot CPU at EL1 with translation off.
pub unsafe fn enable() {
    let tables = unsafe { &mut *addr_of_mut!(TABLES) };
    tables.root[0] = tables.low.as_ptr() as u64 | VALID;
    tables.root[1] = tables.high.as_ptr() as u64 | VALID;
    tables.low[UART >> 21] = tables.io.as_ptr() as u64 | VALID;
    tables.io[0] = UART as u64 | DEVICE;
    tables.high[1] = tables.ram.as_ptr() as u64 | VALID;

    let start = addr_of!(__start) as usize;
    let ro = addr_of!(__ro) as usize;
    let rw = addr_of!(__rw) as usize;
    let user = addr_of!(agent) as usize;
    tables.map_ram(start, ro, RAM | RO | UXN);
    tables.map_ram(ro, rw, DATA | RO);
    tables.map_ram(rw, addr_of!(__stack_guard) as usize, DATA);
    tables.map_ram(
        addr_of!(__stack) as usize,
        addr_of!(__stack_top) as usize,
        DATA,
    );
    tables.map_ram(user, user + PAGE, RAM | USER | RO | PXN);

    // 39-bit VA, 4 KiB granule, inner-shareable WBWA walks, TTBR1 disabled.
    const TCR: u64 =
        25 | (0b01 << 8) | (0b01 << 10) | (0b11 << 12) | (25 << 16) | (1 << 23) | (0b10 << 30);
    // M, C, SA, SA0, I and WXN. Retain the CPU's reserved bits.
    const ENABLE: u64 = 1 | (1 << 2) | (1 << 3) | (1 << 4) | (1 << 12) | (1 << 19);
    unsafe {
        asm!(
            "dsb sy",
            "msr mair_el1, {attrs}",
            "msr tcr_el1, {tcr}",
            "msr ttbr0_el1, {root}",
            "isb",
            "tlbi vmalle1",
            "dsb sy",
            "isb",
            "mrs {tmp}, sctlr_el1",
            "orr {tmp}, {tmp}, {enable}",
            "msr sctlr_el1, {tmp}",
            "isb",
            attrs = in(reg) 0xff_u64, // WBWA normal RAM and Device-nGnRnE
            tcr = in(reg) TCR,
            root = in(reg) tables.root.as_ptr(),
            enable = in(reg) ENABLE,
            tmp = out(reg) _,
            options(nostack)
        );
    }
}
