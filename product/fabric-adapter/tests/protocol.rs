//! Strict local-process transport fixtures.
//!
//! @ref LLP 0138#bounded-hermesfabric-gate — malformed, truncated, oversized,
//! unknown, and post-frame data must stop the runner boundary.

use std::io::{Cursor, Read};

use expose_fabric_adapter::protocol::{
    decode_message, encode_message, read_message, write_message, Message, ProtocolError,
    MAX_FRAME_BYTES,
};
use expose_fabric_adapter::{
    AppInstanceId, DispatchCommand, EventId, EvidenceClass, FabricRootId, FabricTag, MountBatch,
    MountRevision, Mutation, NodeProps, Parent, RuntimeAttestation, TransportSequence, ACK_COLOR,
    TEXT_COLOR,
};
use expose_scene::Rect;

fn mount_message() -> Message {
    Message::Mount(MountBatch {
        transport_sequence: TransportSequence(2),
        revision: MountRevision(7),
        hermes_ack_event: Some(EventId(99)),
        mutations: vec![
            Mutation::Create {
                tag: FabricTag(10),
                descriptor: "RN:View".to_string(),
                layout: Rect::new(1.0, 2.0, 80.0, 40.0),
                props: NodeProps::View {
                    background: ACK_COLOR,
                    pressable: true,
                },
            },
            Mutation::Insert {
                parent: Parent::Root,
                child: FabricTag(10),
                index: 0,
            },
            Mutation::Update {
                tag: FabricTag(10),
                layout: Rect::new(2.0, 3.0, 80.0, 40.0),
                props: NodeProps::Paragraph {
                    text: "ACK".to_string(),
                    color: TEXT_COLOR,
                },
            },
            Mutation::Remove {
                parent: Parent::Tag(FabricTag(20)),
                child: FabricTag(10),
                index: 3,
            },
            Mutation::Delete { tag: FabricTag(10) },
        ],
    })
}

fn attestation() -> RuntimeAttestation {
    RuntimeAttestation {
        evidence_class: EvidenceClass::SyntheticNonCredit,
        source_bundle_sha256: "a".repeat(64),
        hbc_sha256: "b".repeat(64),
        descriptor_manifest_sha256: "c".repeat(64),
        hermes_compiler: "250829098.0.14".to_string(),
        hbc_bytecode_version: 98,
        runtime_bytecode_version: 98,
        hermes_internal_present: true,
        hbc_executed: true,
    }
}

#[test]
fn hello_round_trips_every_runtime_attestation_field() {
    let message = Message::Hello(attestation());
    let encoded = encode_message(&message).unwrap();
    assert_eq!(decode_message(&encoded), Ok(message));
}

#[test]
fn every_mutation_round_trips_without_unparsed_fields() {
    let message = mount_message();
    let encoded = encode_message(&message).unwrap();
    assert_eq!(decode_message(&encoded), Ok(message));
}

#[test]
fn dispatch_round_trips_as_exact_click_only() {
    let message = Message::Dispatch(DispatchCommand {
        app: AppInstanceId(1),
        root: FabricRootId(2),
        tag: FabricTag(3),
        event_id: EventId(4),
        native_event: "click",
    });
    let mut framed = Vec::new();
    write_message(&mut framed, &message).unwrap();
    assert_eq!(read_message(&mut Cursor::new(framed)), Ok(message));
}

#[test]
fn process_exit_and_truncated_frames_are_distinct_failures() {
    assert_eq!(
        read_message(&mut Cursor::new(Vec::<u8>::new())),
        Err(ProtocolError::ProcessExit)
    );
    assert_eq!(
        read_message(&mut Cursor::new(vec![0, 0])),
        Err(ProtocolError::Truncated {
            expected: 4,
            observed: 2,
        })
    );
    assert_eq!(
        read_message(&mut Cursor::new(vec![0, 0, 0, 5, 1, 2])),
        Err(ProtocolError::Truncated {
            expected: 5,
            observed: 2,
        })
    );
}

#[test]
fn overlong_frame_is_rejected_before_allocation() {
    let header = ((MAX_FRAME_BYTES + 1) as u32).to_be_bytes();
    assert_eq!(
        read_message(&mut Cursor::new(header)),
        Err(ProtocolError::Oversize(MAX_FRAME_BYTES + 1))
    );
}

#[test]
fn unknown_message_mutation_and_trailing_bytes_are_rejected() {
    let mut hello = encode_message(&Message::Hello(attestation())).unwrap();
    hello[7] = 99;
    assert_eq!(
        decode_message(&hello),
        Err(ProtocolError::UnknownEvidenceClass(99))
    );

    let mut empty_mount = encode_message(&Message::Mount(MountBatch {
        transport_sequence: TransportSequence(1),
        revision: MountRevision(1),
        hermes_ack_event: None,
        mutations: Vec::new(),
    }))
    .unwrap();
    empty_mount[6] = 99;
    assert_eq!(
        decode_message(&empty_mount),
        Err(ProtocolError::UnknownMessage(99))
    );

    let mut delete_mount = encode_message(&Message::Mount(MountBatch {
        transport_sequence: TransportSequence(1),
        revision: MountRevision(1),
        hermes_ack_event: None,
        mutations: vec![Mutation::Delete { tag: FabricTag(7) }],
    }))
    .unwrap();
    // Header through mutation count is exactly 33 bytes.
    delete_mount[33] = 99;
    assert_eq!(
        decode_message(&delete_mount),
        Err(ProtocolError::UnknownMutation(99))
    );

    let mut trailing = encode_message(&mount_message()).unwrap();
    trailing.push(0);
    assert_eq!(
        decode_message(&trailing),
        Err(ProtocolError::TrailingBytes(1))
    );
}

struct OneByteReader {
    inner: Cursor<Vec<u8>>,
}

impl Read for OneByteReader {
    fn read(&mut self, output: &mut [u8]) -> std::io::Result<usize> {
        if output.is_empty() {
            return Ok(0);
        }
        self.inner.read(&mut output[..1])
    }
}

#[test]
fn fragmented_pipe_reads_reassemble_one_exact_frame() {
    let message = mount_message();
    let mut frame = Vec::new();
    write_message(&mut frame, &message).unwrap();
    let mut reader = OneByteReader {
        inner: Cursor::new(frame),
    };
    assert_eq!(read_message(&mut reader), Ok(message));
}
