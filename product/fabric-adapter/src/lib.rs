//! Fail-closed Fabric-to-Expose adapter for the bounded host proof.
//!
//! This crate is intentionally narrower than a general React Native host. It
//! accepts one checked descriptor manifest, one app-owned Fabric root, and the
//! five mutation classes required by the gate. Fabric supplies all layout
//! bounds; this crate validates and maps them into the existing Expose scene,
//! input, and semantics interfaces.
//!
//! @ref LLP 0138#bounded-hermesfabric-gate — ACK pixels are creditable only
//! after one Expose-routed event is dispatched to the owning Fabric root,
//! acknowledged by its Hermes handler, and followed by a newer mount revision.

use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

use expose_input::{InputEvent, PointerPhase, RoutedEvent};
use expose_scene::{
    Color, Content, LayerId, Op, Rect, Scene, SurfaceId, Transaction, TransactionError,
};
use expose_semantics::{Action, Node, NodeId, Role, SemanticsTree};

pub mod protocol;

pub const ADAPTER_PROTOCOL_VERSION: u32 = 1;
pub const MAX_MUTATIONS_PER_MOUNT: usize = 64;
pub const MAX_DESCRIPTOR_BYTES: usize = 64;
pub const MAX_TEXT_BYTES: usize = 64;
pub const PINNED_HERMES_COMPILER: &str = "250829098.0.14";
pub const PINNED_HERMES_BYTECODE_VERSION: u32 = 98;

pub const READY_COLOR: Color = Color::rgb(0, 160, 70);
pub const ACK_COLOR: Color = Color::rgb(25, 95, 220);
pub const TEXT_COLOR: Color = Color::rgb(245, 245, 245);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct AppInstanceId(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct FabricRootId(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct FabricTag(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct EventId(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct TransportSequence(pub u64);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct MountRevision(pub u64);

/// The descriptors admitted by one reviewed upstream baseline.
///
/// The manifest hash is evidence supplied by the dependency gate. The adapter
/// still compares every descriptor exactly; a new component never falls
/// through to a permissive generic renderer.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct DescriptorManifest {
    pub version: u32,
    pub sha256: String,
    view: String,
    paragraph: String,
}

impl DescriptorManifest {
    pub fn new(
        version: u32,
        sha256: impl Into<String>,
        view: impl Into<String>,
        paragraph: impl Into<String>,
    ) -> Result<Self, AdapterError> {
        let manifest = Self {
            version,
            sha256: sha256.into(),
            view: view.into(),
            paragraph: paragraph.into(),
        };
        if manifest.version != 1 {
            return Err(AdapterError::InvalidDescriptorManifest(format!(
                "unsupported manifest version {}",
                manifest.version
            )));
        }
        validate_digest(&manifest.sha256, "descriptor manifest")?;
        validate_descriptor(&manifest.view)?;
        validate_descriptor(&manifest.paragraph)?;
        if manifest.view == manifest.paragraph {
            return Err(AdapterError::InvalidDescriptorManifest(
                "view and paragraph descriptors must differ".to_string(),
            ));
        }
        Ok(manifest)
    }

    pub fn view(&self) -> &str {
        &self.view
    }

    pub fn paragraph(&self) -> &str {
        &self.paragraph
    }

    fn kind(&self, descriptor: &str) -> Result<NodeKind, AdapterError> {
        if descriptor == self.view {
            Ok(NodeKind::View)
        } else if descriptor == self.paragraph {
            Ok(NodeKind::Paragraph)
        } else {
            Err(AdapterError::UnknownDescriptor(descriptor.to_string()))
        }
    }
}

/// Runtime evidence bound during the process handshake.
///
/// These fields do not manufacture attestation: the runner and dependency
/// verifier must supply and record them. Keeping them in the session prevents
/// a later unverified runner from inheriting an already-created surface.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum EvidenceClass {
    /// Host-only fixtures exercise rejection behavior but cannot satisfy the
    /// pinned upstream Fantom/HBC evidence boundary.
    SyntheticNonCredit,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct RuntimeAttestation {
    pub evidence_class: EvidenceClass,
    pub source_bundle_sha256: String,
    pub hbc_sha256: String,
    pub descriptor_manifest_sha256: String,
    pub hermes_compiler: String,
    pub hbc_bytecode_version: u32,
    pub runtime_bytecode_version: u32,
    pub hermes_internal_present: bool,
    pub hbc_executed: bool,
}

impl RuntimeAttestation {
    fn validate(&self, manifest: &DescriptorManifest) -> Result<(), AdapterError> {
        validate_digest(&self.source_bundle_sha256, "source bundle")?;
        validate_digest(&self.hbc_sha256, "Hermes bytecode")?;
        if self.descriptor_manifest_sha256 != manifest.sha256 {
            return Err(AdapterError::AttestationMismatch(
                "descriptor manifest SHA-256".to_string(),
            ));
        }
        if self.hermes_compiler != PINNED_HERMES_COMPILER {
            return Err(AdapterError::AttestationMismatch(
                "Hermes compiler identity".to_string(),
            ));
        }
        if self.hbc_bytecode_version != PINNED_HERMES_BYTECODE_VERSION
            || self.runtime_bytecode_version != PINNED_HERMES_BYTECODE_VERSION
            || self.hbc_bytecode_version != self.runtime_bytecode_version
        {
            return Err(AdapterError::AttestationMismatch(
                "Hermes bytecode version".to_string(),
            ));
        }
        if !self.hermes_internal_present {
            return Err(AdapterError::AttestationMismatch(
                "global.HermesInternal is absent".to_string(),
            ));
        }
        if !self.hbc_executed {
            return Err(AdapterError::AttestationMismatch(
                "runner did not attest HBC execution".to_string(),
            ));
        }
        Ok(())
    }

    pub fn is_creditable(&self) -> bool {
        false
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum NodeProps {
    View { background: Color, pressable: bool },
    Paragraph { text: String, color: Color },
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Parent {
    Root,
    Tag(FabricTag),
}

#[derive(Clone, Debug, PartialEq)]
pub enum Mutation {
    Create {
        tag: FabricTag,
        descriptor: String,
        layout: Rect,
        props: NodeProps,
    },
    Insert {
        parent: Parent,
        child: FabricTag,
        index: usize,
    },
    Update {
        tag: FabricTag,
        layout: Rect,
        props: NodeProps,
    },
    Remove {
        parent: Parent,
        child: FabricTag,
        index: usize,
    },
    Delete {
        tag: FabricTag,
    },
}

#[derive(Clone, Debug, PartialEq)]
pub struct MountBatch {
    pub transport_sequence: TransportSequence,
    pub revision: MountRevision,
    /// Event acknowledged from inside the Hermes handler before this mount
    /// was emitted. The process transport carries it in the same sealed frame
    /// as the resulting revision, so acknowledgement cannot be spliced from a
    /// different record.
    pub hermes_ack_event: Option<EventId>,
    pub mutations: Vec<Mutation>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum GateStatus {
    Ready,
    Ack,
}

impl GateStatus {
    pub fn label(self) -> &'static str {
        match self {
            Self::Ready => "READY",
            Self::Ack => "ACK",
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum TraceRecord {
    SurfaceAttached {
        app: AppInstanceId,
        root: FabricRootId,
        surface: SurfaceId,
    },
    MountCommitted {
        revision: MountRevision,
        status: GateStatus,
    },
    Routed {
        event_id: EventId,
        surface: SurfaceId,
    },
    Targeted {
        event_id: EventId,
        tag: FabricTag,
    },
    ClickDispatched {
        event_id: EventId,
        tag: FabricTag,
    },
    HermesAcknowledged {
        event_id: EventId,
    },
    AckMountCommitted {
        event_id: EventId,
        revision: MountRevision,
    },
    TeardownCommitted {
        revision: MountRevision,
    },
    SurfaceDestroyed {
        app: AppInstanceId,
        root: FabricRootId,
        surface: SurfaceId,
    },
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct DispatchCommand {
    pub app: AppInstanceId,
    pub root: FabricRootId,
    pub tag: FabricTag,
    pub event_id: EventId,
    pub native_event: &'static str,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct OwnershipRecord {
    pub app: AppInstanceId,
    pub root: FabricRootId,
    pub surface: SurfaceId,
}

#[derive(Clone, Debug, PartialEq)]
struct FabricNode {
    kind: NodeKind,
    descriptor: String,
    layout: Rect,
    props: NodeProps,
    layer: LayerId,
    parent: Option<Parent>,
    children: Vec<FabricTag>,
    attached: bool,
}

#[derive(Clone, Copy, Debug)]
struct ProofNodes<'a> {
    view: &'a FabricNode,
    paragraph: &'a FabricNode,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum NodeKind {
    View,
    Paragraph,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum EventStage {
    Dispatched {
        tag: FabricTag,
        dispatched_at: MountRevision,
    },
    Acknowledged {
        tag: FabricTag,
        dispatched_at: MountRevision,
    },
    Committed {
        tag: FabricTag,
        revision: MountRevision,
    },
}

#[derive(Clone, Debug, PartialEq)]
struct Session {
    ownership: OwnershipRecord,
    viewport: Rect,
    manifest: DescriptorManifest,
    attestation: RuntimeAttestation,
    next_transport_sequence: u64,
    next_revision: u64,
    status: Option<GateStatus>,
    nodes: BTreeMap<FabricTag, FabricNode>,
    retired_tags: BTreeSet<FabricTag>,
    paint_order: Vec<FabricTag>,
    events: BTreeMap<EventId, EventStage>,
    trace: Vec<TraceRecord>,
    poisoned: bool,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct FabricHost {
    sessions: BTreeMap<AppInstanceId, Session>,
    roots: BTreeMap<FabricRootId, AppInstanceId>,
    surfaces: BTreeMap<SurfaceId, AppInstanceId>,
    retired_apps: BTreeSet<AppInstanceId>,
    retired_roots: BTreeSet<FabricRootId>,
    retired_surfaces: BTreeSet<SurfaceId>,
    completed_traces: BTreeMap<AppInstanceId, Vec<TraceRecord>>,
    next_layer_id: u64,
}

impl FabricHost {
    pub fn new() -> Self {
        Self {
            next_layer_id: 1 << 32,
            ..Self::default()
        }
    }

    /// Attach an app-owned root before accepting any mount.
    ///
    /// @ref LLP 0138#bounded-hermesfabric-gate — ownership is host-issued and
    /// process-bound; a payload-supplied app ID cannot claim another surface.
    pub fn attach(
        &mut self,
        scene: &mut Scene,
        ownership: OwnershipRecord,
        width: f32,
        height: f32,
        manifest: DescriptorManifest,
        attestation: RuntimeAttestation,
    ) -> Result<(), AdapterError> {
        require_nonzero(ownership.app.0, "app instance")?;
        require_nonzero(ownership.root.0, "Fabric root")?;
        require_nonzero(ownership.surface.0, "Expose surface")?;
        if self.sessions.contains_key(&ownership.app) {
            return Err(AdapterError::DuplicateApp(ownership.app));
        }
        if self.retired_apps.contains(&ownership.app) {
            return Err(AdapterError::RetiredApp(ownership.app));
        }
        if self.roots.contains_key(&ownership.root) {
            return Err(AdapterError::DuplicateRoot(ownership.root));
        }
        if self.retired_roots.contains(&ownership.root) {
            return Err(AdapterError::RetiredRoot(ownership.root));
        }
        if self.surfaces.contains_key(&ownership.surface) {
            return Err(AdapterError::DuplicateSurface(ownership.surface));
        }
        if self.retired_surfaces.contains(&ownership.surface) {
            return Err(AdapterError::RetiredSurface(ownership.surface));
        }
        if !width.is_finite() || !height.is_finite() || width <= 0.0 || height <= 0.0 {
            return Err(AdapterError::InvalidLayout("invalid viewport".to_string()));
        }
        attestation.validate(&manifest)?;

        scene.apply(&Transaction::new().push(Op::CreateSurface {
            surface: ownership.surface,
            rect: Rect::new(0.0, 0.0, width, height),
        }))?;

        let attached = TraceRecord::SurfaceAttached {
            app: ownership.app,
            root: ownership.root,
            surface: ownership.surface,
        };
        self.roots.insert(ownership.root, ownership.app);
        self.surfaces.insert(ownership.surface, ownership.app);
        self.sessions.insert(
            ownership.app,
            Session {
                ownership,
                viewport: Rect::new(0.0, 0.0, width, height),
                manifest,
                attestation,
                next_transport_sequence: 1,
                next_revision: 1,
                status: None,
                nodes: BTreeMap::new(),
                retired_tags: BTreeSet::new(),
                paint_order: Vec::new(),
                events: BTreeMap::new(),
                trace: vec![attached],
                poisoned: false,
            },
        );
        Ok(())
    }

    pub fn ownership(&self, app: AppInstanceId) -> Option<OwnershipRecord> {
        self.sessions.get(&app).map(|session| session.ownership)
    }

    pub fn runtime_attestation(&self, app: AppInstanceId) -> Option<&RuntimeAttestation> {
        self.sessions.get(&app).map(|session| &session.attestation)
    }

    pub fn status(&self, app: AppInstanceId) -> Option<GateStatus> {
        self.sessions.get(&app).and_then(|session| session.status)
    }

    pub fn trace(&self, app: AppInstanceId) -> Option<&[TraceRecord]> {
        self.sessions
            .get(&app)
            .map(|session| session.trace.as_slice())
    }

    pub fn completed_trace(&self, app: AppInstanceId) -> Option<&[TraceRecord]> {
        self.completed_traces.get(&app).map(Vec::as_slice)
    }

    pub fn layer_for_tag(&self, app: AppInstanceId, tag: FabricTag) -> Option<LayerId> {
        self.sessions
            .get(&app)
            .and_then(|session| session.nodes.get(&tag))
            .map(|node| node.layer)
    }

    /// Validate a complete mount against cloned state, apply one atomic Expose
    /// transaction, then publish the new adapter state.
    ///
    /// @ref LLP 0138#bounded-hermesfabric-gate — malformed/out-of-order
    /// records and unsolicited ACK revisions fail instead of being skipped.
    pub fn apply_mount(
        &mut self,
        scene: &mut Scene,
        caller: AppInstanceId,
        target: AppInstanceId,
        batch: &MountBatch,
    ) -> Result<GateStatus, AdapterError> {
        if caller != target {
            return Err(AdapterError::OwnerMismatch { caller, target });
        }
        if batch.mutations.len() > MAX_MUTATIONS_PER_MOUNT {
            return Err(AdapterError::MutationOverflow(batch.mutations.len()));
        }

        let mut staged = self.clone();
        let mut transaction = Transaction::new();
        let before_status = staged
            .sessions
            .get(&target)
            .ok_or(AdapterError::UnknownApp(target))?
            .status;

        {
            let session = staged
                .sessions
                .get(&target)
                .ok_or(AdapterError::UnknownApp(target))?;
            if batch.transport_sequence.0 != session.next_transport_sequence {
                return Err(AdapterError::OutOfOrderTransport {
                    expected: session.next_transport_sequence,
                    observed: batch.transport_sequence.0,
                });
            }
            if batch.revision.0 != session.next_revision {
                return Err(AdapterError::OutOfOrderRevision {
                    expected: session.next_revision,
                    observed: batch.revision.0,
                });
            }
            if session.poisoned {
                return Err(AdapterError::PoisonedSession(target));
            }
        }

        if let Some(event_id) = batch.hermes_ack_event {
            staged.record_hermes_ack(target, event_id)?;
        }
        for mutation in &batch.mutations {
            staged.apply_mutation(target, mutation, &mut transaction)?;
        }

        let after_status = staged.derive_status(target)?;
        let ack_event = staged.validate_status_transition(
            target,
            before_status,
            after_status,
            batch.revision,
        )?;

        scene.apply(&transaction)?;
        let session = staged
            .sessions
            .get_mut(&target)
            .ok_or(AdapterError::UnknownApp(target))?;
        session.status = Some(after_status);
        session.next_transport_sequence += 1;
        session.next_revision += 1;
        session.trace.push(TraceRecord::MountCommitted {
            revision: batch.revision,
            status: after_status,
        });
        if let Some(event_id) = ack_event {
            session.trace.push(TraceRecord::AckMountCommitted {
                event_id,
                revision: batch.revision,
            });
        }
        *self = staged;
        Ok(after_status)
    }

    /// Route a product event through the surface boundary and Yoga bounds.
    ///
    /// The returned command is the single admitted native `click` dispatch.
    /// Merely routing it never changes scene state.
    pub fn dispatch_routed_event(
        &mut self,
        routed: &RoutedEvent,
        writer: &mut impl std::io::Write,
    ) -> Result<DispatchCommand, AdapterError> {
        let event_id = EventId(routed.sequence.0);
        require_nonzero(event_id.0, "event")?;
        let app = *self
            .surfaces
            .get(&routed.surface)
            .ok_or(AdapterError::UnknownSurface(routed.surface))?;
        let session = self
            .sessions
            .get_mut(&app)
            .ok_or(AdapterError::UnknownApp(app))?;
        if session.poisoned {
            return Err(AdapterError::PoisonedSession(app));
        }
        if session.events.contains_key(&event_id) {
            return Err(AdapterError::DuplicateEvent(event_id));
        }
        if !session.events.is_empty() {
            return Err(AdapterError::EventAlreadyInFlight);
        }
        let pointer = match routed.event {
            InputEvent::Pointer(pointer) if pointer.phase == PointerPhase::Down => pointer,
            _ => return Err(AdapterError::UnsupportedInput),
        };

        let tag = session
            .paint_order
            .iter()
            .rev()
            .copied()
            .find(|tag| {
                session.nodes.get(tag).is_some_and(|node| {
                    node.attached
                        && matches!(
                            node.props,
                            NodeProps::View {
                                pressable: true,
                                ..
                            }
                        )
                        && node.layout.contains(pointer.x, pointer.y)
                })
            })
            .ok_or(AdapterError::NoFabricTarget)?;
        let dispatched_at = MountRevision(session.next_revision.saturating_sub(1));
        let command = DispatchCommand {
            app,
            root: session.ownership.root,
            tag,
            event_id,
            native_event: "click",
        };
        if let Err(error) = protocol::write_message(writer, &protocol::Message::Dispatch(command)) {
            // @ref LLP 0138#bounded-hermesfabric-gate — a partial/failed pipe
            // write permanently poisons this proof session; it cannot retry
            // the same visible input against an ambiguous runner state.
            session.poisoned = true;
            return Err(AdapterError::Protocol(error));
        }
        session
            .events
            .insert(event_id, EventStage::Dispatched { tag, dispatched_at });
        session.trace.extend([
            TraceRecord::Routed {
                event_id,
                surface: routed.surface,
            },
            TraceRecord::Targeted { event_id, tag },
            TraceRecord::ClickDispatched { event_id, tag },
        ]);

        Ok(command)
    }

    /// Record the acknowledgement emitted from inside the Hermes `onPress`
    /// handler, before its state update produces a newer mount.
    fn record_hermes_ack(
        &mut self,
        caller: AppInstanceId,
        event_id: EventId,
    ) -> Result<(), AdapterError> {
        let session = self
            .sessions
            .get_mut(&caller)
            .ok_or(AdapterError::UnknownApp(caller))?;
        let stage = *session
            .events
            .get(&event_id)
            .ok_or(AdapterError::UnknownEvent(event_id))?;
        let (tag, dispatched_at) = match stage {
            EventStage::Dispatched { tag, dispatched_at } => (tag, dispatched_at),
            _ => return Err(AdapterError::InvalidEventStage(event_id)),
        };
        session
            .events
            .insert(event_id, EventStage::Acknowledged { tag, dispatched_at });
        session
            .trace
            .push(TraceRecord::HermesAcknowledged { event_id });
        Ok(())
    }

    pub fn semantics(&self, app: AppInstanceId) -> Result<SemanticsTree, AdapterError> {
        let session = self
            .sessions
            .get(&app)
            .ok_or(AdapterError::UnknownApp(app))?;
        let status = session.status.ok_or(AdapterError::IncompleteFixture)?;
        let proof = proof_nodes(session)?;
        let view = proof.view;
        let paragraph = proof.paragraph;
        Ok(SemanticsTree::new(
            Node::new(NodeId(session.ownership.surface.0), Role::Window)
                .label("Fabric app surface")
                .child(
                    Node::new(NodeId(view.layer.0), Role::Button)
                        .label(status.label())
                        .action(Action::Focus)
                        .action(Action::Activate)
                        .child(
                            Node::new(NodeId(paragraph.layer.0), Role::Text).label(status.label()),
                        ),
                ),
        ))
    }

    /// Apply the runner's final Remove/Delete mount and retire its surface.
    ///
    /// @ref LLP 0138#bounded-hermesfabric-gate — successful evidence includes
    /// an ordered, app-owned teardown revision; host cleanup alone is not it.
    pub fn apply_teardown(
        &mut self,
        scene: &mut Scene,
        caller: AppInstanceId,
        target: AppInstanceId,
        batch: &MountBatch,
    ) -> Result<OwnershipRecord, AdapterError> {
        if caller != target {
            return Err(AdapterError::OwnerMismatch { caller, target });
        }
        if batch.mutations.len() > MAX_MUTATIONS_PER_MOUNT {
            return Err(AdapterError::MutationOverflow(batch.mutations.len()));
        }
        if batch.hermes_ack_event.is_some() {
            return Err(AdapterError::InvalidTeardownMutation);
        }

        let mut staged = self.clone();
        let session = staged
            .sessions
            .get(&target)
            .ok_or(AdapterError::UnknownApp(target))?;
        if session.poisoned {
            return Err(AdapterError::PoisonedSession(target));
        }
        if session.status != Some(GateStatus::Ack) {
            return Err(AdapterError::TeardownBeforeAck);
        }
        if batch.transport_sequence.0 != session.next_transport_sequence {
            return Err(AdapterError::OutOfOrderTransport {
                expected: session.next_transport_sequence,
                observed: batch.transport_sequence.0,
            });
        }
        if batch.revision.0 != session.next_revision {
            return Err(AdapterError::OutOfOrderRevision {
                expected: session.next_revision,
                observed: batch.revision.0,
            });
        }

        let mut transaction = Transaction::new();
        for mutation in &batch.mutations {
            if !matches!(mutation, Mutation::Remove { .. } | Mutation::Delete { .. }) {
                return Err(AdapterError::InvalidTeardownMutation);
            }
            staged.apply_mutation(target, mutation, &mut transaction)?;
        }
        let session = staged
            .sessions
            .get(&target)
            .ok_or(AdapterError::UnknownApp(target))?;
        if !session.nodes.is_empty() || !session.paint_order.is_empty() {
            return Err(AdapterError::NonEmptyTeardown);
        }
        let ownership = session.ownership;
        transaction.ops.push(Op::DestroySurface {
            surface: ownership.surface,
        });

        scene.apply(&transaction)?;
        let session = staged
            .sessions
            .get_mut(&target)
            .ok_or(AdapterError::UnknownApp(target))?;
        session.next_transport_sequence += 1;
        session.next_revision += 1;
        session.trace.push(TraceRecord::TeardownCommitted {
            revision: batch.revision,
        });
        staged.retire_session(target)?;
        *self = staged;
        Ok(ownership)
    }

    /// Host-forced cleanup for failed or abandoned non-credit sessions.
    pub fn abort(
        &mut self,
        scene: &mut Scene,
        caller: AppInstanceId,
        target: AppInstanceId,
    ) -> Result<OwnershipRecord, AdapterError> {
        if caller != target {
            return Err(AdapterError::OwnerMismatch { caller, target });
        }
        let session = self
            .sessions
            .get(&target)
            .ok_or(AdapterError::UnknownApp(target))?;
        let ownership = session.ownership;
        scene.apply(&Transaction::new().push(Op::DestroySurface {
            surface: ownership.surface,
        }))?;

        self.retire_session(target)?;
        Ok(ownership)
    }

    fn retire_session(&mut self, target: AppInstanceId) -> Result<(), AdapterError> {
        let mut removed = self
            .sessions
            .remove(&target)
            .ok_or(AdapterError::UnknownApp(target))?;
        let ownership = removed.ownership;
        self.roots.remove(&ownership.root);
        self.surfaces.remove(&ownership.surface);
        self.retired_apps.insert(ownership.app);
        self.retired_roots.insert(ownership.root);
        self.retired_surfaces.insert(ownership.surface);
        removed.trace.push(TraceRecord::SurfaceDestroyed {
            app: ownership.app,
            root: ownership.root,
            surface: ownership.surface,
        });
        self.completed_traces.insert(target, removed.trace);
        Ok(())
    }

    fn allocate_layer(&mut self) -> Result<LayerId, AdapterError> {
        let id = self.next_layer_id;
        self.next_layer_id = self
            .next_layer_id
            .checked_add(1)
            .ok_or(AdapterError::LayerIdOverflow)?;
        Ok(LayerId(id))
    }

    fn apply_mutation(
        &mut self,
        app: AppInstanceId,
        mutation: &Mutation,
        transaction: &mut Transaction,
    ) -> Result<(), AdapterError> {
        match mutation {
            Mutation::Create {
                tag,
                descriptor,
                layout,
                props,
            } => {
                require_nonzero(tag.0, "Fabric tag")?;
                let session = self
                    .sessions
                    .get(&app)
                    .ok_or(AdapterError::UnknownApp(app))?;
                if session.nodes.contains_key(tag) {
                    return Err(AdapterError::DuplicateTag(*tag));
                }
                if session.retired_tags.contains(tag) {
                    return Err(AdapterError::RetiredTag(*tag));
                }
                let kind = session.manifest.kind(descriptor)?;
                validate_node(kind, *layout, props, session.viewport)?;
                let layer = self.allocate_layer()?;
                let session = self
                    .sessions
                    .get_mut(&app)
                    .ok_or(AdapterError::UnknownApp(app))?;
                session.nodes.insert(
                    *tag,
                    FabricNode {
                        kind,
                        descriptor: descriptor.clone(),
                        layout: *layout,
                        props: props.clone(),
                        layer,
                        parent: None,
                        children: Vec::new(),
                        attached: false,
                    },
                );
                Ok(())
            }
            Mutation::Insert {
                parent,
                child,
                index,
            } => {
                let session = self
                    .sessions
                    .get_mut(&app)
                    .ok_or(AdapterError::UnknownApp(app))?;
                validate_parent_for_insert(session, *parent, *child, *index)?;
                attach_child(session, *parent, *child, *index)?;
                let tags = subtree_tags(session, *child)?;
                for tag in tags {
                    let node = session
                        .nodes
                        .get_mut(&tag)
                        .ok_or(AdapterError::UnknownTag(tag))?;
                    node.attached = true;
                    if !session.paint_order.contains(&tag) {
                        session.paint_order.push(tag);
                        transaction.ops.push(Op::CreateLayer {
                            surface: session.ownership.surface,
                            layer: node.layer,
                            rect: node.layout,
                            content: content_for(&node.props),
                        });
                    } else {
                        transaction.ops.extend([
                            Op::SetLayerRect {
                                layer: node.layer,
                                rect: node.layout,
                            },
                            Op::SetContent {
                                layer: node.layer,
                                content: content_for(&node.props),
                            },
                            Op::SetOpacity {
                                layer: node.layer,
                                opacity: 1.0,
                            },
                        ]);
                    }
                }
                Ok(())
            }
            Mutation::Update { tag, layout, props } => {
                let session = self
                    .sessions
                    .get_mut(&app)
                    .ok_or(AdapterError::UnknownApp(app))?;
                let node = session
                    .nodes
                    .get_mut(tag)
                    .ok_or(AdapterError::UnknownTag(*tag))?;
                validate_node(node.kind, *layout, props, session.viewport)?;
                node.layout = *layout;
                node.props = props.clone();
                if node.attached {
                    transaction.ops.extend([
                        Op::SetLayerRect {
                            layer: node.layer,
                            rect: *layout,
                        },
                        Op::SetContent {
                            layer: node.layer,
                            content: content_for(props),
                        },
                    ]);
                }
                Ok(())
            }
            Mutation::Remove {
                parent,
                child,
                index,
            } => {
                let session = self
                    .sessions
                    .get_mut(&app)
                    .ok_or(AdapterError::UnknownApp(app))?;
                detach_child(session, *parent, *child, *index)?;
                let tags = subtree_tags(session, *child)?;
                for tag in tags {
                    let node = session
                        .nodes
                        .get_mut(&tag)
                        .ok_or(AdapterError::UnknownTag(tag))?;
                    node.attached = false;
                    transaction.ops.push(Op::SetOpacity {
                        layer: node.layer,
                        opacity: 0.0,
                    });
                }
                Ok(())
            }
            Mutation::Delete { tag } => {
                let session = self
                    .sessions
                    .get_mut(&app)
                    .ok_or(AdapterError::UnknownApp(app))?;
                let node = session
                    .nodes
                    .get(tag)
                    .ok_or(AdapterError::UnknownTag(*tag))?;
                if node.attached || node.parent.is_some() {
                    return Err(AdapterError::DeleteAttachedTag(*tag));
                }
                if !node.children.is_empty() {
                    return Err(AdapterError::DeleteWithChildren(*tag));
                }
                let layer = node.layer;
                let realized = session.paint_order.contains(tag);
                session.nodes.remove(tag);
                session.retired_tags.insert(*tag);
                session.paint_order.retain(|candidate| candidate != tag);
                if realized {
                    transaction.ops.push(Op::DestroyLayer { layer });
                }
                Ok(())
            }
        }
    }

    fn derive_status(&self, app: AppInstanceId) -> Result<GateStatus, AdapterError> {
        let session = self
            .sessions
            .get(&app)
            .ok_or(AdapterError::UnknownApp(app))?;
        let proof = proof_nodes(session)?;
        let view = proof.view;
        let paragraph = proof.paragraph;
        match (&view.props, &paragraph.props) {
            (
                NodeProps::View {
                    background,
                    pressable: true,
                },
                NodeProps::Paragraph { text, .. },
            ) if *background == READY_COLOR && text == "READY" => Ok(GateStatus::Ready),
            (
                NodeProps::View {
                    background,
                    pressable: true,
                },
                NodeProps::Paragraph { text, .. },
            ) if *background == ACK_COLOR && text == "ACK" => Ok(GateStatus::Ack),
            _ => Err(AdapterError::VisualSemanticMismatch),
        }
    }

    fn validate_status_transition(
        &mut self,
        app: AppInstanceId,
        before: Option<GateStatus>,
        after: GateStatus,
        revision: MountRevision,
    ) -> Result<Option<EventId>, AdapterError> {
        let session = self
            .sessions
            .get_mut(&app)
            .ok_or(AdapterError::UnknownApp(app))?;
        match (before, after) {
            (None, GateStatus::Ready) => Ok(None),
            (Some(GateStatus::Ready), GateStatus::Ack) => {
                let acknowledged: Vec<(EventId, FabricTag, MountRevision)> = session
                    .events
                    .iter()
                    .filter_map(|(event_id, stage)| match stage {
                        EventStage::Acknowledged { tag, dispatched_at } => {
                            Some((*event_id, *tag, *dispatched_at))
                        }
                        _ => None,
                    })
                    .collect();
                if acknowledged.len() != 1 {
                    return Err(AdapterError::AckWithoutHermes);
                }
                let (event_id, tag, dispatched_at) = acknowledged[0];
                if revision.0 <= dispatched_at.0 {
                    return Err(AdapterError::AckRevisionNotNewer {
                        dispatched_at,
                        observed: revision,
                    });
                }
                session
                    .events
                    .insert(event_id, EventStage::Committed { tag, revision });
                Ok(Some(event_id))
            }
            (Some(GateStatus::Ready), GateStatus::Ready) => {
                if session
                    .events
                    .values()
                    .any(|stage| matches!(stage, EventStage::Acknowledged { .. }))
                {
                    Err(AdapterError::ExpectedAckMount)
                } else {
                    Ok(None)
                }
            }
            _ => Err(AdapterError::InvalidStatusTransition { before, after }),
        }
    }
}

fn require_nonzero(value: u64, label: &str) -> Result<(), AdapterError> {
    if value == 0 {
        Err(AdapterError::ZeroIdentity(label.to_string()))
    } else {
        Ok(())
    }
}

fn validate_digest(value: &str, label: &str) -> Result<(), AdapterError> {
    if value.len() != 64
        || !value
            .bytes()
            .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
    {
        return Err(AdapterError::InvalidDigest(label.to_string()));
    }
    Ok(())
}

fn validate_descriptor(value: &str) -> Result<(), AdapterError> {
    if value.is_empty()
        || value.len() > MAX_DESCRIPTOR_BYTES
        || !value
            .bytes()
            .all(|byte| byte.is_ascii_alphanumeric() || b":-_".contains(&byte))
    {
        return Err(AdapterError::InvalidDescriptorManifest(value.to_string()));
    }
    Ok(())
}

fn validate_layout(layout: Rect, viewport: Rect) -> Result<(), AdapterError> {
    const EPSILON: f32 = 0.001;
    let values = [layout.x, layout.y, layout.w, layout.h];
    if values.iter().any(|value| !value.is_finite())
        || layout.x < 0.0
        || layout.y < 0.0
        || layout.w <= 0.0
        || layout.h <= 0.0
        || layout.x + layout.w > viewport.w + EPSILON
        || layout.y + layout.h > viewport.h + EPSILON
    {
        return Err(AdapterError::InvalidLayout(format!("{layout:?}")));
    }
    Ok(())
}

fn validate_node(
    kind: NodeKind,
    layout: Rect,
    props: &NodeProps,
    viewport: Rect,
) -> Result<(), AdapterError> {
    validate_layout(layout, viewport)?;
    match (kind, props) {
        (NodeKind::View, NodeProps::View { .. }) => Ok(()),
        (NodeKind::Paragraph, NodeProps::Paragraph { text, .. }) => {
            if text.is_empty()
                || text.len() > MAX_TEXT_BYTES
                || !text
                    .bytes()
                    .all(|byte| byte.is_ascii_graphic() || byte == b' ')
            {
                Err(AdapterError::InvalidText)
            } else {
                Ok(())
            }
        }
        _ => Err(AdapterError::DescriptorPropsMismatch),
    }
}

fn content_for(props: &NodeProps) -> Content {
    match props {
        NodeProps::View { background, .. } => Content::Solid(*background),
        NodeProps::Paragraph { text, color } => Content::GlyphBlocks {
            text: text.clone(),
            color: *color,
        },
    }
}

fn proof_nodes(session: &Session) -> Result<ProofNodes<'_>, AdapterError> {
    let attached: Vec<(FabricTag, &FabricNode)> = session
        .nodes
        .iter()
        .filter_map(|(tag, node)| node.attached.then_some((*tag, node)))
        .collect();
    if attached.len() != 2 {
        return Err(AdapterError::IncompleteFixture);
    }
    let view = attached
        .iter()
        .copied()
        .find(|(_, node)| {
            node.kind == NodeKind::View
                && matches!(
                    node.props,
                    NodeProps::View {
                        pressable: true,
                        ..
                    }
                )
        })
        .ok_or(AdapterError::IncompleteFixture)?;
    let paragraph = attached
        .iter()
        .copied()
        .find(|(_, node)| node.kind == NodeKind::Paragraph)
        .ok_or(AdapterError::IncompleteFixture)?;

    // @ref LLP 0138#bounded-hermesfabric-gate — pixels, hit testing, and
    // semantics must all derive from the same exact Fabric topology.
    if view.1.parent != Some(Parent::Root)
        || view.1.children.as_slice() != [paragraph.0]
        || paragraph.1.parent != Some(Parent::Tag(view.0))
        || !paragraph.1.children.is_empty()
    {
        return Err(AdapterError::InvalidFixtureTopology);
    }
    Ok(ProofNodes {
        view: view.1,
        paragraph: paragraph.1,
    })
}

fn validate_parent_for_insert(
    session: &Session,
    parent: Parent,
    child: FabricTag,
    index: usize,
) -> Result<(), AdapterError> {
    let node = session
        .nodes
        .get(&child)
        .ok_or(AdapterError::UnknownTag(child))?;
    if node.parent.is_some() || node.attached {
        return Err(AdapterError::AlreadyInserted(child));
    }
    match parent {
        Parent::Root => {
            let root_children = session
                .nodes
                .values()
                .filter(|candidate| candidate.parent == Some(Parent::Root))
                .count();
            if index != root_children {
                return Err(AdapterError::UnsupportedInsertionOrder { parent, index });
            }
        }
        Parent::Tag(tag) => {
            let parent_node = session
                .nodes
                .get(&tag)
                .ok_or(AdapterError::UnknownParent(tag))?;
            if !parent_node.attached {
                return Err(AdapterError::DetachedParent(tag));
            }
            if index != parent_node.children.len() {
                return Err(AdapterError::UnsupportedInsertionOrder { parent, index });
            }
        }
    }
    Ok(())
}

fn attach_child(
    session: &mut Session,
    parent: Parent,
    child: FabricTag,
    index: usize,
) -> Result<(), AdapterError> {
    match parent {
        Parent::Root => {}
        Parent::Tag(tag) => {
            let parent_node = session
                .nodes
                .get_mut(&tag)
                .ok_or(AdapterError::UnknownParent(tag))?;
            parent_node.children.insert(index, child);
        }
    }
    session
        .nodes
        .get_mut(&child)
        .ok_or(AdapterError::UnknownTag(child))?
        .parent = Some(parent);
    Ok(())
}

fn detach_child(
    session: &mut Session,
    parent: Parent,
    child: FabricTag,
    index: usize,
) -> Result<(), AdapterError> {
    let node = session
        .nodes
        .get(&child)
        .ok_or(AdapterError::UnknownTag(child))?;
    if node.parent != Some(parent) || !node.attached {
        return Err(AdapterError::ParentMismatch(child));
    }
    match parent {
        Parent::Root => {
            let roots: Vec<FabricTag> = session
                .paint_order
                .iter()
                .copied()
                .filter(|tag| {
                    session
                        .nodes
                        .get(tag)
                        .is_some_and(|candidate| candidate.parent == Some(Parent::Root))
                })
                .collect();
            if roots.get(index) != Some(&child) {
                return Err(AdapterError::IndexMismatch { parent, index });
            }
        }
        Parent::Tag(tag) => {
            let parent_node = session
                .nodes
                .get_mut(&tag)
                .ok_or(AdapterError::UnknownParent(tag))?;
            if parent_node.children.get(index) != Some(&child) {
                return Err(AdapterError::IndexMismatch { parent, index });
            }
            parent_node.children.remove(index);
        }
    }
    session
        .nodes
        .get_mut(&child)
        .ok_or(AdapterError::UnknownTag(child))?
        .parent = None;
    Ok(())
}

fn subtree_tags(session: &Session, root: FabricTag) -> Result<Vec<FabricTag>, AdapterError> {
    fn walk(
        session: &Session,
        tag: FabricTag,
        seen: &mut BTreeSet<FabricTag>,
        output: &mut Vec<FabricTag>,
    ) -> Result<(), AdapterError> {
        if !seen.insert(tag) {
            return Err(AdapterError::Cycle(tag));
        }
        let node = session
            .nodes
            .get(&tag)
            .ok_or(AdapterError::UnknownTag(tag))?;
        output.push(tag);
        for child in &node.children {
            walk(session, *child, seen, output)?;
        }
        Ok(())
    }

    let mut seen = BTreeSet::new();
    let mut output = Vec::new();
    walk(session, root, &mut seen, &mut output)?;
    Ok(output)
}

#[derive(Clone, Debug, PartialEq)]
pub enum AdapterError {
    ZeroIdentity(String),
    InvalidDigest(String),
    InvalidDescriptorManifest(String),
    UnknownDescriptor(String),
    AttestationMismatch(String),
    DuplicateApp(AppInstanceId),
    RetiredApp(AppInstanceId),
    DuplicateRoot(FabricRootId),
    RetiredRoot(FabricRootId),
    DuplicateSurface(SurfaceId),
    RetiredSurface(SurfaceId),
    UnknownApp(AppInstanceId),
    UnknownSurface(SurfaceId),
    OwnerMismatch {
        caller: AppInstanceId,
        target: AppInstanceId,
    },
    MutationOverflow(usize),
    OutOfOrderTransport {
        expected: u64,
        observed: u64,
    },
    OutOfOrderRevision {
        expected: u64,
        observed: u64,
    },
    DuplicateTag(FabricTag),
    RetiredTag(FabricTag),
    UnknownTag(FabricTag),
    UnknownParent(FabricTag),
    DetachedParent(FabricTag),
    AlreadyInserted(FabricTag),
    ParentMismatch(FabricTag),
    IndexMismatch {
        parent: Parent,
        index: usize,
    },
    UnsupportedInsertionOrder {
        parent: Parent,
        index: usize,
    },
    DeleteAttachedTag(FabricTag),
    DeleteWithChildren(FabricTag),
    Cycle(FabricTag),
    InvalidLayout(String),
    InvalidText,
    DescriptorPropsMismatch,
    VisualSemanticMismatch,
    IncompleteFixture,
    LayerIdOverflow,
    UnsupportedInput,
    NoFabricTarget,
    DuplicateEvent(EventId),
    EventAlreadyInFlight,
    PoisonedSession(AppInstanceId),
    UnknownEvent(EventId),
    InvalidEventStage(EventId),
    AckWithoutHermes,
    ExpectedAckMount,
    TeardownBeforeAck,
    InvalidTeardownMutation,
    NonEmptyTeardown,
    AckRevisionNotNewer {
        dispatched_at: MountRevision,
        observed: MountRevision,
    },
    InvalidStatusTransition {
        before: Option<GateStatus>,
        after: GateStatus,
    },
    InvalidFixtureTopology,
    Protocol(protocol::ProtocolError),
    Scene(TransactionError),
}

impl fmt::Display for AdapterError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{self:?}")
    }
}

impl std::error::Error for AdapterError {}

impl From<TransactionError> for AdapterError {
    fn from(value: TransactionError) -> Self {
        Self::Scene(value)
    }
}

impl From<protocol::ProtocolError> for AdapterError {
    fn from(value: protocol::ProtocolError) -> Self {
        Self::Protocol(value)
    }
}
