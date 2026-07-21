//! Semantic tree for the Expose product slice.
//!
// @ref LLP 0138#workstream-c-build-a-host-runnable-product-slice — stable
// node IDs, roles, labels, state, actions, focus traversal, and a textual
// dump suitable for tests. This is a product interface: accessibility and
// agent-introspection consumers read this tree, not backend internals.

/// Stable identity of a semantic node. Assigned by the producer; never
/// reused within a tree.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub struct NodeId(pub u64);

/// Version of the textual dump format emitted by [`SemanticsTree::dump`].
pub const DUMP_FORMAT_VERSION: u32 = 1;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Role {
    Window,
    Group,
    Text,
    Button,
    StatusBar,
}

impl Role {
    fn as_str(&self) -> &'static str {
        match self {
            Role::Window => "window",
            Role::Group => "group",
            Role::Text => "text",
            Role::Button => "button",
            Role::StatusBar => "statusbar",
        }
    }
}

/// Actions a node supports. `Focus` marks a node as focusable for traversal.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    Focus,
    Activate,
    Dismiss,
}

impl Action {
    fn as_str(&self) -> &'static str {
        match self {
            Action::Focus => "focus",
            Action::Activate => "activate",
            Action::Dismiss => "dismiss",
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct NodeState {
    pub focused: bool,
    pub enabled: bool,
}

impl Default for NodeState {
    fn default() -> Self {
        NodeState {
            focused: false,
            enabled: true,
        }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Node {
    pub id: NodeId,
    pub role: Role,
    pub label: Option<String>,
    pub state: NodeState,
    pub actions: Vec<Action>,
    pub children: Vec<Node>,
}

impl Node {
    pub fn new(id: NodeId, role: Role) -> Self {
        Node {
            id,
            role,
            label: None,
            state: NodeState::default(),
            actions: Vec::new(),
            children: Vec::new(),
        }
    }

    pub fn label(mut self, label: &str) -> Self {
        self.label = Some(label.to_string());
        self
    }

    pub fn action(mut self, action: Action) -> Self {
        self.actions.push(action);
        self
    }

    pub fn child(mut self, child: Node) -> Self {
        self.children.push(child);
        self
    }

    fn is_focusable(&self) -> bool {
        self.actions.contains(&Action::Focus)
    }
}

/// A semantic tree with focus traversal over focusable nodes in depth-first
/// (pre-order) document order, wrapping at the ends.
#[derive(Clone, Debug, PartialEq)]
pub struct SemanticsTree {
    root: Node,
}

impl SemanticsTree {
    pub fn new(root: Node) -> Self {
        SemanticsTree { root }
    }

    pub fn root(&self) -> &Node {
        &self.root
    }

    pub fn node(&self, id: NodeId) -> Option<&Node> {
        fn find(node: &Node, id: NodeId) -> Option<&Node> {
            if node.id == id {
                return Some(node);
            }
            node.children.iter().find_map(|c| find(c, id))
        }
        find(&self.root, id)
    }

    /// The currently focused node, if any.
    pub fn focused(&self) -> Option<NodeId> {
        self.focus_order()
            .into_iter()
            .find(|id| self.node(*id).map(|n| n.state.focused) == Some(true))
    }

    /// Depth-first pre-order list of focusable node IDs.
    pub fn focus_order(&self) -> Vec<NodeId> {
        fn walk(node: &Node, out: &mut Vec<NodeId>) {
            if node.is_focusable() {
                out.push(node.id);
            }
            for child in &node.children {
                walk(child, out);
            }
        }
        let mut out = Vec::new();
        walk(&self.root, &mut out);
        out
    }

    /// Move focus to the next focusable node (wrapping). Returns the newly
    /// focused node, or `None` if the tree has no focusable nodes.
    pub fn focus_next(&mut self) -> Option<NodeId> {
        self.focus_step(1)
    }

    /// Move focus to the previous focusable node (wrapping).
    pub fn focus_prev(&mut self) -> Option<NodeId> {
        self.focus_step(-1)
    }

    fn focus_step(&mut self, dir: isize) -> Option<NodeId> {
        let order = self.focus_order();
        if order.is_empty() {
            return None;
        }
        let next = match self
            .focused()
            .and_then(|id| order.iter().position(|n| *n == id))
        {
            Some(i) => {
                let len = order.len() as isize;
                order[((i as isize + dir).rem_euclid(len)) as usize]
            }
            None => {
                if dir >= 0 {
                    order[0]
                } else {
                    *order.last().unwrap()
                }
            }
        };
        self.set_focus(Some(next));
        Some(next)
    }

    /// Set focus to exactly the given node (clearing any other focus).
    pub fn set_focus(&mut self, id: Option<NodeId>) {
        fn walk(node: &mut Node, id: Option<NodeId>) {
            node.state.focused = Some(node.id) == id;
            for child in &mut node.children {
                walk(child, id);
            }
        }
        walk(&mut self.root, id);
    }

    /// Stable textual dump, versioned by [`DUMP_FORMAT_VERSION`].
    ///
    /// Format: one header line `semantics dump v<N>`, then one line per node
    /// in depth-first pre-order, indented two spaces per depth:
    /// `#<id> <role> [label="..."] [focused] [disabled] [actions=a,b]`.
    /// Field order is fixed so dumps diff cleanly in tests.
    pub fn dump(&self) -> String {
        fn walk(node: &Node, depth: usize, out: &mut String) {
            out.push_str(&"  ".repeat(depth));
            out.push_str(&format!("#{} {}", node.id.0, node.role.as_str()));
            if let Some(label) = &node.label {
                out.push_str(&format!(" label=\"{label}\""));
            }
            if node.state.focused {
                out.push_str(" focused");
            }
            if !node.state.enabled {
                out.push_str(" disabled");
            }
            if !node.actions.is_empty() {
                let names: Vec<&str> = node.actions.iter().map(|a| a.as_str()).collect();
                out.push_str(&format!(" actions={}", names.join(",")));
            }
            out.push('\n');
            for child in &node.children {
                walk(child, depth + 1, out);
            }
        }
        let mut out = format!("semantics dump v{DUMP_FORMAT_VERSION}\n");
        walk(&self.root, 0, &mut out);
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_tree() -> SemanticsTree {
        SemanticsTree::new(
            Node::new(NodeId(1), Role::Window)
                .label("Expose Host")
                .child(Node::new(NodeId(2), Role::Text).label("EXPOSE"))
                .child(
                    Node::new(NodeId(3), Role::Button)
                        .label("Move")
                        .action(Action::Focus)
                        .action(Action::Activate),
                )
                .child(
                    Node::new(NodeId(4), Role::Button)
                        .label("Reset")
                        .action(Action::Focus)
                        .action(Action::Activate),
                ),
        )
    }

    #[test]
    fn dump_is_stable() {
        let expected = "semantics dump v1\n\
                        #1 window label=\"Expose Host\"\n\
                        \x20\x20#2 text label=\"EXPOSE\"\n\
                        \x20\x20#3 button label=\"Move\" actions=focus,activate\n\
                        \x20\x20#4 button label=\"Reset\" actions=focus,activate\n";
        assert_eq!(sample_tree().dump(), expected);
    }

    #[test]
    fn focus_traversal_wraps_both_ways() {
        let mut tree = sample_tree();
        assert_eq!(tree.focused(), None);
        assert_eq!(tree.focus_next(), Some(NodeId(3)));
        assert_eq!(tree.focus_next(), Some(NodeId(4)));
        assert_eq!(tree.focus_next(), Some(NodeId(3))); // wraps forward
        assert_eq!(tree.focus_prev(), Some(NodeId(4))); // wraps backward
        assert_eq!(tree.focused(), Some(NodeId(4)));
        // Focused state shows up in the dump.
        assert!(tree.dump().contains("#4 button label=\"Reset\" focused"));
    }

    #[test]
    fn focus_traversal_on_unfocusable_tree() {
        let mut tree = SemanticsTree::new(Node::new(NodeId(1), Role::Window));
        assert_eq!(tree.focus_next(), None);
        assert_eq!(tree.focused(), None);
    }
}
