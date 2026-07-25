//! Host/static fixtures for the bounded Fabric adapter.
//!
//! These use a clearly synthetic descriptor/attestation manifest. They prove
//! fail-closed adapter behavior; they are not the pinned upstream Fantom/HBC
//! evidence required for gate credit.
//!
//! @ref LLP 0138#bounded-hermesfabric-gate — positive and negative fixtures
//! preserve the exact event-to-newer-mount causal boundary on the host.

use std::io::{self, Write};

use expose_backend_headless::HeadlessBackend;
use expose_fabric_adapter::{
    AdapterError, AppInstanceId, DescriptorManifest, EventId, EvidenceClass, FabricHost,
    FabricRootId, FabricTag, GateStatus, MountBatch, MountRevision, Mutation, NodeProps,
    OwnershipRecord, Parent, RuntimeAttestation, TraceRecord, TransportSequence, ACK_COLOR,
    READY_COLOR, TEXT_COLOR,
};
use expose_input::{InputEvent, InputRouter, PointerEvent, PointerPhase, RoutedEvent};
use expose_scene::backend::RenderBackend;
use expose_scene::{Color, Rect, Scene, SurfaceId};

const APP: AppInstanceId = AppInstanceId(101);
const OTHER_APP: AppInstanceId = AppInstanceId(102);
const ROOT: FabricRootId = FabricRootId(201);
const SURFACE: SurfaceId = SurfaceId(301);
const VIEW: FabricTag = FabricTag(11);
const TEXT: FabricTag = FabricTag(12);
const EXTRA: FabricTag = FabricTag(13);

fn manifest() -> DescriptorManifest {
    DescriptorManifest::new(1, "a".repeat(64), "RN:View", "Paragraph").unwrap()
}

fn attestation() -> RuntimeAttestation {
    RuntimeAttestation {
        evidence_class: EvidenceClass::SyntheticNonCredit,
        source_bundle_sha256: "b".repeat(64),
        hbc_sha256: "c".repeat(64),
        descriptor_manifest_sha256: "a".repeat(64),
        hermes_compiler: "250829098.0.14".to_string(),
        hbc_bytecode_version: 98,
        runtime_bytecode_version: 98,
        hermes_internal_present: true,
        hbc_executed: true,
    }
}

fn attach() -> (FabricHost, Scene) {
    let mut host = FabricHost::new();
    let mut scene = Scene::new();
    host.attach(
        &mut scene,
        OwnershipRecord {
            app: APP,
            root: ROOT,
            surface: SURFACE,
        },
        160.0,
        80.0,
        manifest(),
        attestation(),
    )
    .unwrap();
    assert_eq!(
        host.runtime_attestation(APP)
            .map(RuntimeAttestation::is_creditable),
        Some(false),
        "synthetic fixtures can never be reported as upstream gate credit"
    );
    (host, scene)
}

fn create_view(tag: FabricTag, layout: Rect, background: Color, pressable: bool) -> Mutation {
    Mutation::Create {
        tag,
        descriptor: "RN:View".to_string(),
        layout,
        props: NodeProps::View {
            background,
            pressable,
        },
    }
}

fn create_text(text: &str) -> Mutation {
    Mutation::Create {
        tag: TEXT,
        descriptor: "Paragraph".to_string(),
        layout: Rect::new(8.0, 12.0, 36.0, 8.0),
        props: NodeProps::Paragraph {
            text: text.to_string(),
            color: TEXT_COLOR,
        },
    }
}

fn initial_batch(sequence: u64, revision: u64) -> MountBatch {
    MountBatch {
        transport_sequence: TransportSequence(sequence),
        revision: MountRevision(revision),
        hermes_ack_event: None,
        mutations: vec![
            // 80x40 is supplied as the baseline's Yoga LayoutMetrics for a
            // 50% child of the fixed 160x80 Fabric viewport. Rust does not
            // calculate or substitute these dimensions.
            create_view(VIEW, Rect::new(0.0, 0.0, 80.0, 40.0), READY_COLOR, true),
            create_text("READY"),
            Mutation::Insert {
                parent: Parent::Root,
                child: VIEW,
                index: 0,
            },
            Mutation::Insert {
                parent: Parent::Tag(VIEW),
                child: TEXT,
                index: 0,
            },
        ],
    }
}

fn ack_batch(sequence: u64, revision: u64) -> MountBatch {
    MountBatch {
        transport_sequence: TransportSequence(sequence),
        revision: MountRevision(revision),
        hermes_ack_event: None,
        mutations: vec![
            Mutation::Update {
                tag: VIEW,
                layout: Rect::new(0.0, 0.0, 80.0, 40.0),
                props: NodeProps::View {
                    background: ACK_COLOR,
                    pressable: true,
                },
            },
            Mutation::Update {
                tag: TEXT,
                layout: Rect::new(8.0, 12.0, 36.0, 8.0),
                props: NodeProps::Paragraph {
                    text: "ACK".to_string(),
                    color: TEXT_COLOR,
                },
            },
        ],
    }
}

fn teardown_batch(sequence: u64, revision: u64) -> MountBatch {
    MountBatch {
        transport_sequence: TransportSequence(sequence),
        revision: MountRevision(revision),
        hermes_ack_event: None,
        mutations: vec![
            Mutation::Remove {
                parent: Parent::Tag(VIEW),
                child: TEXT,
                index: 0,
            },
            Mutation::Delete { tag: TEXT },
            Mutation::Remove {
                parent: Parent::Root,
                child: VIEW,
                index: 0,
            },
            Mutation::Delete { tag: VIEW },
        ],
    }
}

fn route_pointer_with(router: &mut InputRouter, scene: &Scene, x: f32, y: f32) -> RoutedEvent {
    router
        .route(
            scene,
            InputEvent::Pointer(PointerEvent {
                x,
                y,
                phase: PointerPhase::Down,
            }),
        )
        .expect("pointer must reach the app-owned surface")
}

fn route_pointer(scene: &Scene, x: f32, y: f32) -> RoutedEvent {
    route_pointer_with(&mut InputRouter::new(), scene, x, y)
}

fn dispatch(
    host: &mut FabricHost,
    routed: &RoutedEvent,
) -> Result<expose_fabric_adapter::DispatchCommand, AdapterError> {
    host.dispatch_routed_event(routed, &mut Vec::new())
}

fn render_hash(scene: &Scene) -> String {
    HeadlessBackend::new().render(scene, 160, 80).sha256_hex()
}

#[test]
fn complete_round_trip_changes_pixels_only_after_hermes_and_newer_mount() {
    let (mut host, mut scene) = attach();
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1)),
        Ok(GateStatus::Ready)
    );

    let view_layer = host.layer_for_tag(APP, VIEW).unwrap();
    assert_eq!(
        scene.layer(view_layer).unwrap().rect,
        Rect::new(0.0, 0.0, 80.0, 40.0),
        "the exact Yoga-provided bounds must drive Expose geometry"
    );
    let ready_hash = render_hash(&scene);
    let ready_semantics = host.semantics(APP).unwrap().dump();
    assert!(ready_semantics.contains("label=\"READY\""));

    let routed = route_pointer(&scene, 20.0, 20.0);
    let event_id = EventId(routed.sequence.0);
    let command = dispatch(&mut host, &routed).unwrap();
    assert_eq!(command.app, APP);
    assert_eq!(command.root, ROOT);
    assert_eq!(command.tag, VIEW);
    assert_eq!(command.native_event, "click");

    // Routing and native dispatch alone cannot manufacture ACK.
    assert_eq!(render_hash(&scene), ready_hash);
    assert_eq!(host.status(APP), Some(GateStatus::Ready));

    let mut acknowledged_mount = ack_batch(2, 2);
    acknowledged_mount.hermes_ack_event = Some(event_id);
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &acknowledged_mount),
        Ok(GateStatus::Ack)
    );
    let ack_hash = render_hash(&scene);
    assert_ne!(ready_hash, ack_hash);
    assert!(host
        .semantics(APP)
        .unwrap()
        .dump()
        .contains("label=\"ACK\""));

    let trace = host.trace(APP).unwrap();
    assert!(trace.windows(4).any(|records| {
        records
            == [
                TraceRecord::Routed {
                    event_id,
                    surface: SURFACE,
                },
                TraceRecord::Targeted {
                    event_id,
                    tag: VIEW,
                },
                TraceRecord::ClickDispatched {
                    event_id,
                    tag: VIEW,
                },
                TraceRecord::HermesAcknowledged { event_id },
            ]
    }));
    assert!(trace.contains(&TraceRecord::AckMountCommitted {
        event_id,
        revision: MountRevision(2),
    }));

    assert_eq!(
        host.apply_teardown(&mut scene, APP, APP, &teardown_batch(3, 3))
            .unwrap(),
        OwnershipRecord {
            app: APP,
            root: ROOT,
            surface: SURFACE,
        }
    );
    assert!(scene.surface(SURFACE).is_none());
    assert!(host.ownership(APP).is_none());
    assert!(host.completed_trace(APP).unwrap().ends_with(&[
        TraceRecord::AckMountCommitted {
            event_id,
            revision: MountRevision(2),
        },
        TraceRecord::TeardownCommitted {
            revision: MountRevision(3),
        },
        TraceRecord::SurfaceDestroyed {
            app: APP,
            root: ROOT,
            surface: SURFACE,
        },
    ]));
}

#[test]
fn different_app_cannot_mutate_or_destroy_owned_surface() {
    let (mut host, mut scene) = attach();
    let before = scene.clone();
    assert_eq!(
        host.apply_mount(&mut scene, OTHER_APP, APP, &initial_batch(1, 1)),
        Err(AdapterError::OwnerMismatch {
            caller: OTHER_APP,
            target: APP,
        })
    );
    assert_eq!(scene, before);
    assert_eq!(
        host.abort(&mut scene, OTHER_APP, APP),
        Err(AdapterError::OwnerMismatch {
            caller: OTHER_APP,
            target: APP,
        })
    );
    assert!(scene.surface(SURFACE).is_some());
}

#[test]
fn teardown_requires_ack_and_the_complete_final_fabric_removal() {
    let (mut host, mut scene) = attach();
    host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1))
        .unwrap();
    assert_eq!(
        host.apply_teardown(&mut scene, APP, APP, &teardown_batch(2, 2)),
        Err(AdapterError::TeardownBeforeAck)
    );

    let routed = route_pointer(&scene, 20.0, 20.0);
    let event_id = EventId(routed.sequence.0);
    dispatch(&mut host, &routed).unwrap();
    let mut acknowledged = ack_batch(2, 2);
    acknowledged.hermes_ack_event = Some(event_id);
    host.apply_mount(&mut scene, APP, APP, &acknowledged)
        .unwrap();

    let mut incomplete = teardown_batch(3, 3);
    incomplete.mutations.truncate(2);
    let before = scene.clone();
    assert_eq!(
        host.apply_teardown(&mut scene, APP, APP, &incomplete),
        Err(AdapterError::NonEmptyTeardown)
    );
    assert_eq!(scene, before);
    assert!(host.ownership(APP).is_some());
}

#[test]
fn unsolicited_ack_mount_is_atomic_failure() {
    let (mut host, mut scene) = attach();
    host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1))
        .unwrap();
    let before_scene = scene.clone();
    let before_hash = render_hash(&scene);
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &ack_batch(2, 2)),
        Err(AdapterError::AckWithoutHermes)
    );
    assert_eq!(scene, before_scene);
    assert_eq!(render_hash(&scene), before_hash);
    assert_eq!(host.status(APP), Some(GateStatus::Ready));
}

#[test]
fn runner_disabled_event_cannot_change_semantics_or_pixels() {
    let (mut host, mut scene) = attach();
    host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1))
        .unwrap();
    let before_hash = render_hash(&scene);
    let before_semantics = host.semantics(APP).unwrap().dump();

    // The Expose event is routed and a command is formed, but the disabled
    // runner emits neither a Hermes acknowledgement nor a Fabric revision.
    dispatch(&mut host, &route_pointer(&scene, 20.0, 20.0)).unwrap();

    assert_eq!(render_hash(&scene), before_hash);
    assert_eq!(host.semantics(APP).unwrap().dump(), before_semantics);
    assert_eq!(host.status(APP), Some(GateStatus::Ready));
}

#[test]
fn wrong_event_ack_and_duplicate_dispatch_fail_closed() {
    let (mut host, mut scene) = attach();
    host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1))
        .unwrap();
    let mut router = InputRouter::new();
    let routed = route_pointer_with(&mut router, &scene, 20.0, 20.0);
    let second_routed = route_pointer_with(&mut router, &scene, 20.0, 20.0);
    let event_id = EventId(routed.sequence.0);
    let wrong_event = EventId(second_routed.sequence.0);
    dispatch(&mut host, &routed).unwrap();
    let mut wrong_ack = ack_batch(2, 2);
    wrong_ack.hermes_ack_event = Some(wrong_event);
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &wrong_ack),
        Err(AdapterError::UnknownEvent(wrong_event))
    );
    assert_eq!(
        dispatch(&mut host, &routed),
        Err(AdapterError::DuplicateEvent(event_id))
    );
    assert_eq!(
        dispatch(&mut host, &second_routed),
        Err(AdapterError::EventAlreadyInFlight)
    );
}

#[test]
fn out_of_order_and_unknown_descriptor_batches_do_not_partially_apply() {
    let (mut host, mut scene) = attach();
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &initial_batch(2, 1)),
        Err(AdapterError::OutOfOrderTransport {
            expected: 1,
            observed: 2,
        })
    );
    assert_eq!(scene.layer_count(), 0);

    let mut unknown = initial_batch(1, 1);
    match &mut unknown.mutations[1] {
        Mutation::Create { descriptor, .. } => *descriptor = "RN:Image".to_string(),
        _ => unreachable!(),
    }
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &unknown),
        Err(AdapterError::UnknownDescriptor("RN:Image".to_string()))
    );
    assert_eq!(scene.layer_count(), 0);
    assert_eq!(host.status(APP), None);
}

#[test]
fn all_five_mutation_classes_are_strictly_supported_and_tags_are_retired() {
    let (mut host, mut scene) = attach();
    host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1))
        .unwrap();

    let remove_delete = MountBatch {
        transport_sequence: TransportSequence(2),
        revision: MountRevision(2),
        hermes_ack_event: None,
        mutations: vec![
            Mutation::Update {
                tag: VIEW,
                layout: Rect::new(0.0, 0.0, 80.0, 40.0),
                props: NodeProps::View {
                    background: READY_COLOR,
                    pressable: true,
                },
            },
            create_view(
                EXTRA,
                Rect::new(100.0, 50.0, 20.0, 10.0),
                Color::rgb(90, 90, 90),
                false,
            ),
            Mutation::Insert {
                parent: Parent::Root,
                child: EXTRA,
                index: 1,
            },
            Mutation::Remove {
                parent: Parent::Root,
                child: EXTRA,
                index: 1,
            },
            Mutation::Delete { tag: EXTRA },
        ],
    };
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &remove_delete),
        Ok(GateStatus::Ready)
    );
    assert_eq!(scene.layer_count(), 2);

    let recreate_retired = MountBatch {
        transport_sequence: TransportSequence(3),
        revision: MountRevision(3),
        hermes_ack_event: None,
        mutations: vec![create_view(
            EXTRA,
            Rect::new(100.0, 50.0, 20.0, 10.0),
            Color::rgb(90, 90, 90),
            false,
        )],
    };
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &recreate_retired),
        Err(AdapterError::RetiredTag(EXTRA))
    );
}

#[test]
fn yoga_bounds_drive_hit_testing_without_rust_percentage_fallback() {
    let (mut host, mut scene) = attach();
    host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1))
        .unwrap();
    let mut router = InputRouter::new();
    let miss = route_pointer_with(&mut router, &scene, 100.0, 20.0);
    let hit = route_pointer_with(&mut router, &scene, 79.0, 39.0);

    assert_eq!(
        dispatch(&mut host, &miss),
        Err(AdapterError::NoFabricTarget)
    );
    assert!(dispatch(&mut host, &hit).is_ok());
}

#[test]
fn invalid_manifest_or_bytecode_version_cannot_attach_a_surface() {
    assert!(matches!(
        DescriptorManifest::new(2, "a".repeat(64), "RN:View", "Paragraph"),
        Err(AdapterError::InvalidDescriptorManifest(_))
    ));

    let mut host = FabricHost::new();
    let mut scene = Scene::new();
    let mut wrong_version = attestation();
    wrong_version.runtime_bytecode_version = 99;
    assert_eq!(
        host.attach(
            &mut scene,
            OwnershipRecord {
                app: APP,
                root: ROOT,
                surface: SURFACE,
            },
            160.0,
            80.0,
            manifest(),
            wrong_version,
        ),
        Err(AdapterError::AttestationMismatch(
            "Hermes bytecode version".to_string()
        ))
    );
    assert!(scene.surface(SURFACE).is_none());
}

#[test]
fn create_then_delete_without_insert_does_not_destroy_an_unrealized_layer() {
    let (mut host, mut scene) = attach();
    let batch = MountBatch {
        transport_sequence: TransportSequence(1),
        revision: MountRevision(1),
        hermes_ack_event: None,
        mutations: vec![
            create_view(
                EXTRA,
                Rect::new(100.0, 50.0, 20.0, 10.0),
                Color::rgb(90, 90, 90),
                false,
            ),
            Mutation::Delete { tag: EXTRA },
            create_view(VIEW, Rect::new(0.0, 0.0, 80.0, 40.0), READY_COLOR, true),
            create_text("READY"),
            Mutation::Insert {
                parent: Parent::Root,
                child: VIEW,
                index: 0,
            },
            Mutation::Insert {
                parent: Parent::Tag(VIEW),
                child: TEXT,
                index: 0,
            },
        ],
    };
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &batch),
        Ok(GateStatus::Ready)
    );
    assert_eq!(scene.layer_count(), 2);
}

struct BrokenWriter;

impl Write for BrokenWriter {
    fn write(&mut self, _input: &[u8]) -> io::Result<usize> {
        Err(io::Error::from(io::ErrorKind::BrokenPipe))
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

#[test]
fn failed_dispatch_write_permanently_poisons_the_session() {
    let (mut host, mut scene) = attach();
    host.apply_mount(&mut scene, APP, APP, &initial_batch(1, 1))
        .unwrap();
    let routed = route_pointer(&scene, 20.0, 20.0);
    let before_trace = host.trace(APP).unwrap().to_vec();

    assert!(matches!(
        host.dispatch_routed_event(&routed, &mut BrokenWriter),
        Err(AdapterError::Protocol(_))
    ));
    assert_eq!(host.trace(APP).unwrap(), before_trace);
    assert_eq!(
        host.dispatch_routed_event(&routed, &mut Vec::new()),
        Err(AdapterError::PoisonedSession(APP))
    );
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &ack_batch(2, 2)),
        Err(AdapterError::PoisonedSession(APP))
    );
}

#[test]
fn detached_visual_and_semantic_topology_is_atomic_failure() {
    let (mut host, mut scene) = attach();
    let mut malformed = initial_batch(1, 1);
    malformed.mutations[3] = Mutation::Insert {
        parent: Parent::Root,
        child: TEXT,
        index: 1,
    };
    assert_eq!(
        host.apply_mount(&mut scene, APP, APP, &malformed),
        Err(AdapterError::InvalidFixtureTopology)
    );
    assert_eq!(scene.layer_count(), 0);
    assert_eq!(host.status(APP), None);
}
