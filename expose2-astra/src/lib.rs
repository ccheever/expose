//! One task's authority over a single published view of two objects.
#![no_std]
#![forbid(unsafe_code)]

#[derive(Debug, PartialEq, Eq)]
pub enum Decision {
    Observe { first: u32, second: u32, epoch: u32 },
    Invoke { object: u32, epoch: u32 },
    Denied,
}

// @ref LLP 0170#one-delegated-action — observation and one use are separate rights
pub struct Session {
    objects: [u32; 2],
    epoch: u32,
    grant: Option<u32>,
}

impl Session {
    pub fn new(objects: [u32; 2], epoch: u32, grant: Option<u32>) -> Option<Self> {
        if objects[0] == objects[1] || grant.is_some_and(|id| !objects.contains(&id)) {
            return None;
        }
        Some(Self {
            objects,
            epoch,
            grant,
        })
    }

    pub fn revoke(&mut self) {
        self.grant = None;
    }

    /// The kernel selects this session from the running task. Register values
    /// are untrusted, including the upper halves of nominally 32-bit fields.
    pub fn call(&mut self, operation: u64, object: u64, epoch: u64) -> Decision {
        match (operation, self.grant) {
            (0, _) => Decision::Observe {
                first: self.objects[0],
                second: self.objects[1],
                epoch: self.epoch,
            },
            (1, Some(id)) if object == u64::from(id) && epoch == u64::from(self.epoch) => {
                // Consume before delivery. A lost reply must never allow a retry.
                self.revoke();
                Decision::Invoke {
                    object: id,
                    epoch: self.epoch,
                }
            }
            _ => Decision::Denied,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::{Decision::*, Session};

    #[test]
    fn ambiguous_or_unpublished_grants_are_invalid() {
        assert!(Session::new([2, 2], 7, Some(2)).is_none());
        assert!(Session::new([2, 3], 7, Some(4)).is_none());
    }

    #[test]
    fn observing_does_not_confer_authority() {
        let mut reader = Session::new([2, 3], 7, None).unwrap();
        assert_eq!(
            reader.call(0, 0, 0),
            Observe {
                first: 2,
                second: 3,
                epoch: 7
            }
        );
        assert_eq!(reader.call(1, 2, 7), Denied);
        assert_eq!(reader.call(1, 3, 7), Denied);
    }

    #[test]
    fn revoked_grant_cannot_be_used() {
        let mut task = Session::new([2, 3], 7, Some(3)).unwrap();
        task.revoke();
        assert_eq!(task.call(1, 3, 7), Denied);
    }

    #[test]
    fn exact_match_consumes_the_grant_once() {
        let mut task = Session::new([2, 3], 7, Some(3)).unwrap();
        for (op, id, epoch) in [
            (2, 3, 7),
            (1, 2, 7),
            (1, 3, 6),
            (1, 3, 8),
            (1, 3 + (1 << 32), 7),
            (1, 3, 7 + (1 << 32)),
        ] {
            assert_eq!(task.call(op, id, epoch), Denied);
        }
        assert_eq!(
            task.call(1, 3, 7),
            Invoke {
                object: 3,
                epoch: 7
            }
        );
        assert_eq!(task.call(1, 3, 7), Denied);
    }
}
