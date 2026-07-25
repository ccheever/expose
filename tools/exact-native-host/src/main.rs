//! Credited LLP 0143 integration-only host-gate entry point.

// @ref LLP 0143#initial-integration-input-approval — this entry point must not
// be compiled or executed before the generated integration inputs receive
// separate exact-byte owner approval.

fn main() {
    eprintln!("INTEGRATION_INPUTS_AWAITING_OWNER");
    std::process::exit(78);
}
