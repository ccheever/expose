#![cfg_attr(all(test, not(target_os = "linux")), allow(dead_code))]

use std::ptr::NonNull;
use std::slice;

const NANOS_PER_MILLISECOND: u64 = 1_000_000;
const NANOS_PER_SECOND: u64 = 1_000_000_000;

/// One adapter-owned writable cell used for exactly one atomic submission.
pub(crate) struct OutFenceCell {
    value: i32,
}

impl OutFenceCell {
    pub(crate) const fn new() -> Self {
        Self { value: -1 }
    }

    pub(crate) fn address(&mut self) -> u64 {
        (&mut self.value as *mut i32 as usize) as u64
    }

    pub(crate) fn take_written(&mut self) -> Option<i32> {
        let value = std::mem::replace(&mut self.value, -1);
        (value >= 0).then_some(value)
    }

    #[cfg(test)]
    const fn value(&self) -> i32 {
        self.value
    }
}

/// Symbolic completion slots and their uniquely owned pending resources.
pub(crate) struct PendingSlots<T> {
    entries: Vec<(u64, T)>,
}

impl<T> PendingSlots<T> {
    pub(crate) const fn new() -> Self {
        Self {
            entries: Vec::new(),
        }
    }

    pub(crate) fn contains(&self, slot: u64) -> bool {
        self.entries.iter().any(|(candidate, _)| *candidate == slot)
    }

    pub(crate) fn insert(&mut self, slot: u64, value: T) -> Result<(), T> {
        if self.contains(slot) {
            Err(value)
        } else {
            self.entries.push((slot, value));
            Ok(())
        }
    }

    pub(crate) fn remove(&mut self, slot: u64) -> Option<T> {
        let index = self
            .entries
            .iter()
            .position(|(candidate, _)| *candidate == slot)?;
        Some(self.entries.swap_remove(index).1)
    }

    pub(crate) fn clear(&mut self) {
        self.entries.clear();
    }
}

/// Saturating nanoseconds on the monotonic clock's time line.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) struct MonotonicTime(u64);

impl MonotonicTime {
    pub(crate) const fn from_parts(seconds: u64, nanoseconds: u32) -> Self {
        let seconds = seconds.saturating_mul(NANOS_PER_SECOND);
        let nanoseconds = if nanoseconds >= NANOS_PER_SECOND as u32 {
            NANOS_PER_SECOND - 1
        } else {
            nanoseconds as u64
        };
        Self(seconds.saturating_add(nanoseconds))
    }

    #[cfg(test)]
    const fn from_nanos(nanoseconds: u64) -> Self {
        Self(nanoseconds)
    }
}

/// One absolute monotonic deadline. Recomputing from it after `EINTR` cannot
/// extend the original timeout.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Deadline {
    expires: MonotonicTime,
}

impl Deadline {
    pub(crate) const fn after(now: MonotonicTime, timeout_millis: u32) -> Self {
        let delta = (timeout_millis as u64).saturating_mul(NANOS_PER_MILLISECOND);
        Self {
            expires: MonotonicTime(now.0.saturating_add(delta)),
        }
    }

    /// Remaining whole milliseconds, rounded up so conversion to `poll(2)`
    /// never shortens the absolute deadline.
    pub(crate) const fn remaining_poll_millis(self, now: MonotonicTime) -> i32 {
        let remaining = self.expires.0.saturating_sub(now.0);
        if remaining == 0 {
            return 0;
        }
        let rounded = remaining.saturating_add(NANOS_PER_MILLISECOND - 1) / NANOS_PER_MILLISECOND;
        if rounded > i32::MAX as u64 {
            i32::MAX
        } else {
            rounded as i32
        }
    }
}

/// Exact byte view over an allocation whose lifetime is owned elsewhere.
///
/// Production wraps this view in a mapping owner that calls `munmap`. Keeping
/// length handling here lets host tests prove the slice boundary independently
/// of a DRM device.
pub(crate) struct MappingView {
    address: NonNull<u8>,
    length: usize,
}

impl MappingView {
    /// The caller must keep `length` readable and writable bytes at `address`
    /// alive for the entire lifetime of this view.
    pub(crate) unsafe fn from_raw_parts(address: *mut u8, length: usize) -> Option<Self> {
        Some(Self {
            address: NonNull::new(address)?,
            length,
        })
    }

    pub(crate) const fn address(&self) -> *mut u8 {
        self.address.as_ptr()
    }

    pub(crate) fn as_slice(&self) -> &[u8] {
        // SAFETY: `from_raw_parts` requires this exact byte range to remain
        // readable for the view's lifetime, and the immutable borrow prevents
        // mutable access through this view while the slice exists.
        unsafe { slice::from_raw_parts(self.address.as_ptr(), self.length) }
    }

    pub(crate) fn as_mut_slice(&mut self) -> &mut [u8] {
        // SAFETY: `from_raw_parts` requires this exact byte range to remain
        // writable for the view's lifetime, and `&mut self` makes this view's
        // access exclusive while the slice exists.
        unsafe { slice::from_raw_parts_mut(self.address.as_ptr(), self.length) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn out_fence_cell_starts_negative_and_admits_one_kernel_write() {
        let mut cell = OutFenceCell::new();
        assert_eq!(cell.value(), -1);

        let address = cell.address() as usize as *mut i32;
        // SAFETY: `address` points to the live writable `i32` owned by `cell`.
        unsafe { address.write(41) };

        assert_eq!(cell.take_written(), Some(41));
        assert_eq!(cell.value(), -1);
        assert_eq!(cell.take_written(), None);
    }

    #[test]
    fn pending_slots_reject_duplicates_and_remove_exactly_once() {
        let mut pending = PendingSlots::new();
        assert_eq!(pending.insert(7, 70), Ok(()));
        assert_eq!(pending.insert(7, 71), Err(71));
        assert!(pending.contains(7));
        assert_eq!(pending.remove(7), Some(70));
        assert_eq!(pending.remove(7), None);
    }

    #[test]
    fn deadline_addition_and_poll_conversion_saturate() {
        let deadline = Deadline::after(MonotonicTime::from_nanos(u64::MAX - 10), u32::MAX);
        assert_eq!(deadline.expires, MonotonicTime::from_nanos(u64::MAX));
        assert_eq!(
            deadline.remaining_poll_millis(MonotonicTime::from_nanos(0)),
            i32::MAX
        );
        assert_eq!(
            Deadline::after(MonotonicTime::from_nanos(0), 1)
                .remaining_poll_millis(MonotonicTime::from_nanos(1)),
            1
        );
    }

    #[test]
    fn interrupted_wait_reuses_the_original_remaining_deadline() {
        let start = MonotonicTime::from_parts(10, 0);
        let deadline = Deadline::after(start, 1_500);
        assert_eq!(deadline.remaining_poll_millis(start), 1_500);

        // Simulate poll returning EINTR after 400ms, then again after another
        // 1,099.5ms. Each retry derives from the original absolute deadline.
        let first_interrupt = MonotonicTime::from_parts(10, 400_000_000);
        assert_eq!(deadline.remaining_poll_millis(first_interrupt), 1_100);
        let second_interrupt = MonotonicTime::from_parts(11, 499_500_000);
        assert_eq!(deadline.remaining_poll_millis(second_interrupt), 1);
        assert_eq!(
            deadline.remaining_poll_millis(MonotonicTime::from_parts(11, 500_000_000)),
            0
        );
    }

    #[test]
    fn mapping_view_exposes_exactly_the_declared_allocation_length() {
        let mut allocation = vec![0xa5; 32];
        // SAFETY: the vector keeps all 32 bytes alive and exclusively borrowed
        // while the 19-byte view is used.
        let mut view = unsafe { MappingView::from_raw_parts(allocation.as_mut_ptr(), 19) }
            .expect("a Vec allocation is non-null");

        assert_eq!(view.as_slice().len(), 19);
        view.as_mut_slice().fill(0x5a);
        assert_eq!(&allocation[..19], &[0x5a; 19]);
        assert_eq!(&allocation[19..], &[0xa5; 13]);
    }
}
