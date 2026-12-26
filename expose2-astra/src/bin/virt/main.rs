//! Expose2-Astra on QEMU virt. No firmware, heap, host ABI or runtime in the guest.
//! @ref LLP 0170#virtual-board — scope of the boot and isolation proof
#![no_std]
#![no_main]
#![deny(unsafe_op_in_unsafe_fn)]

mod memory;
mod serial;

use core::arch::{asm, global_asm};
use core::fmt::Write;
use core::ptr::addr_of;
use expose2_astra::{Decision, Session};
use serial::Serial;

global_asm!(include_str!("entry.S"));
global_asm!(include_str!("agent.S"));

#[repr(C)]
struct Frame {
    x: [u64; 31],
    pc: u64,
    status: u64,
}
const _: () = assert!(core::mem::offset_of!(Frame, pc) == 248);

extern "C" {
    fn enter(frame: &mut Frame);
    static isolation_probe: u8;
}

fn power_off() -> ! {
    // SAFETY: virt-8.2 with virtualization off uses HVC for PSCI SYSTEM_OFF.
    unsafe { asm!("hvc #0", in("x0") 0x8400_0008_u64, options(noreturn)) }
}

#[panic_handler]
fn panic(_: &core::panic::PanicInfo) -> ! {
    let _ = writeln!(Serial, "FAIL");
    power_off()
}

fn ticks() -> u64 {
    let count;
    // SAFETY: the generic timer is available at EL1. Order against prior work.
    unsafe { asm!("isb", "mrs {}, cntvct_el0", out(reg) count, options(nostack)) }
    count
}

#[no_mangle]
extern "C" fn boot() -> ! {
    // SAFETY: _start has installed the EL1 stack and cleared BSS on one CPU.
    unsafe { memory::enable() };
    writeln!(Serial, "Expose2-Astra virt EL1").unwrap();

    // The test supervisor binds one fresh port to the only runnable task.
    // Publishing the view gives no authority. A separate word supplies the
    // one-shot grant, with zero reserved for an observation-only session.
    let objects = [serial::word(), serial::word()];
    let epoch = serial::word();
    let grant = core::num::NonZeroU32::new(serial::word()).map(|id| id.get());
    let mut session = Session::new(objects, epoch, grant).unwrap();
    let mut frame = Frame {
        x: [0; 31],
        pc: addr_of!(memory::agent) as u64,
        status: 0x3c0, // EL0t, asynchronous exceptions masked
    };

    let mut calls = 0;
    let mut elapsed = 0;
    loop {
        let start = ticks();
        // SAFETY: enter restores this frame into EL0 and returns on its next
        // synchronous trap. Only the CPU can update the saved PC and PSTATE.
        unsafe { enter(&mut frame) };
        let syndrome: u64;
        unsafe { asm!("mrs {}, esr_el1", out(reg) syndrome) };
        if syndrome >> 26 == 0x24 {
            let fault: u64;
            unsafe { asm!("mrs {}, far_el1", out(reg) fault) };
            // Data abort from EL0, FAR valid, read permission fault at L3.
            assert_eq!(syndrome & 0x7ff, 0x0f);
            assert_eq!(fault, addr_of!(memory::__start) as u64);
            assert_eq!(frame.pc, addr_of!(isolation_probe) as u64);
            assert_eq!(calls, 5);
            writeln!(Serial, "EL0 kernel read blocked").unwrap();
            writeln!(Serial, "calls={calls} virtual_ticks={elapsed}").unwrap();
            power_off()
        }
        assert_eq!(syndrome >> 26, 0x15); // SVC64
        assert_eq!(syndrome & 0xffff, 0);
        let x = &mut frame.x;
        let (object, epoch) = (x[1], x[2]);
        let result = session.call(x[0], object, epoch);
        elapsed += ticks().wrapping_sub(start);
        calls += 1;
        x[..4].fill(0);
        match result {
            Decision::Observe {
                first,
                second,
                epoch,
            } => {
                x[1] = first.into();
                x[2] = second.into();
                x[3] = epoch.into();
                writeln!(Serial, "observe {first} {second} {epoch}").unwrap();
            }
            Decision::Denied => {
                x[0] = 1;
                writeln!(Serial, "denied {object} {epoch}").unwrap();
            }
            Decision::Invoke { object, epoch } => {
                writeln!(Serial, "invoke {object} {epoch}").unwrap();
                // Only return success to EL0 after the host verifies the commit.
                if serial::receive() != 1 {
                    writeln!(Serial, "delivery unconfirmed").unwrap();
                    power_off()
                }
            }
        }
    }
}
