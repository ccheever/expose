//! Semantic-tree gate: the scenario's semantic tree dumps to a stable
//! textual format and supports focus traversal.

use expose_host::scenario_semantics;
use expose_semantics::NodeId;

#[test]
fn scenario_semantics_dump_is_stable() {
    let expected = "semantics dump v1\n\
                    #1 window label=\"Expose Host\"\n\
                    \x20\x20#2 text label=\"EXPOSE\"\n\
                    \x20\x20#3 button label=\"Move\" actions=focus,activate\n\
                    \x20\x20#4 statusbar label=\"Status\"\n\
                    \x20\x20\x20\x20#5 text label=\"OK\"\n";
    assert_eq!(scenario_semantics().dump(), expected);
}

#[test]
fn scenario_focus_traversal() {
    let mut tree = scenario_semantics();
    assert_eq!(tree.focused(), None);
    // Only the Move button is focusable in this fixture; traversal wraps to
    // itself in both directions.
    assert_eq!(tree.focus_next(), Some(NodeId(3)));
    assert_eq!(tree.focus_next(), Some(NodeId(3)));
    assert_eq!(tree.focus_prev(), Some(NodeId(3)));
    assert!(tree.dump().contains("#3 button label=\"Move\" focused"));
}
