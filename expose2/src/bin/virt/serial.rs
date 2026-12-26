//! Polling PL011 on QEMU virt. Only the supervisor can touch this page.
use crate::memory::UART;
use core::fmt;
use core::ptr::{read_volatile, write_volatile};

pub struct Serial;

fn wait_while(mask: u32) {
    // SAFETY: UARTFR is a mapped, aligned, read-only device register.
    while unsafe { read_volatile((UART + 0x18) as *const u32) } & mask != 0 {
        core::hint::spin_loop();
    }
}

impl fmt::Write for Serial {
    fn write_str(&mut self, text: &str) -> fmt::Result {
        for byte in text.bytes() {
            wait_while(1 << 5); // TXFF
                                // SAFETY: UARTDR is mapped as Device memory on the virtual board.
            unsafe { write_volatile(UART as *mut u32, byte.into()) };
        }
        Ok(())
    }
}

pub fn receive() -> u8 {
    wait_while(1 << 4); // RXFE
                        // SAFETY: same UARTDR, read from the single supervisor context.
    unsafe { read_volatile(UART as *const u32) as u8 }
}

pub fn word() -> u32 {
    u32::from_le_bytes(core::array::from_fn(|_| receive()))
}
