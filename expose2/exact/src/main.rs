//! Host-only Exact test peer. One runner, one synchronous turn, no device access.
//! @ref LLP 0170#one-delegated-action — verify the handler and the resulting tree
use exact_kernel::Kernel;
use exact_runner::{agent, Event, Runner};
use serde_json::Value;
use std::io::{self, Write};

fn tree(runner: &Runner<()>) -> Value {
    serde_json::from_str(&agent::tree(runner)).unwrap()
}

fn node<'a>(tree: &'a Value, name: &str) -> &'a Value {
    let mut matches = tree["nodes"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|node| node["props"]["testId"] == name);
    let node = matches.next().unwrap();
    assert!(matches.next().is_none());
    assert_ne!(node["hidden"], true);
    assert_ne!(node["inactive"], true);
    node
}

fn button(tree: &Value, name: &str) -> u32 {
    let node = node(tree, name);
    assert_eq!(node["props"]["accessibilityRole"], "button");
    assert_eq!(node["handlers"], serde_json::json!(["press"]));
    node["id"].as_u64().unwrap().try_into().unwrap()
}

fn check_labels(tree: &Value, thread: &str) {
    assert_eq!(node(tree, "thread-status")["props"]["text"], thread);
    assert_eq!(node(tree, "all-status")["props"]["text"], "Other alerts on");
}

fn main() {
    let plan = contract::compile(include_str!("../app.contract")).unwrap();
    let mut runner =
        Runner::boot(plan, (), Kernel::with_monospace(), Default::default(), "/").unwrap();
    let before = tree(&runner);
    check_labels(&before, "Thread active");
    let thread = button(&before, "mute-thread");
    let all = button(&before, "mute-all");
    let epoch = before["epoch"].as_u64().unwrap();
    println!("{thread} {all} {epoch}");
    io::stdout().flush().unwrap();

    let mut request = String::new();
    io::stdin().read_line(&mut request).unwrap();
    assert_eq!(request, format!("invoke {thread} {epoch}\n"));
    assert_eq!(tree(&runner), before);
    runner.dispatch(thread, Event::Press).unwrap();

    let after = tree(&runner);
    assert_eq!(after["generation"], before["generation"]);
    assert_eq!(after["incarnation"], before["incarnation"]);
    assert!(after["epoch"].as_u64().unwrap() > epoch);
    check_labels(&after, "Thread muted");
    println!("committed");
}
