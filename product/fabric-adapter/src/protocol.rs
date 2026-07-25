//! Bounded, length-delimited process transport for the host proof.
//!
//! There is deliberately no listener and no self-describing fallback. The
//! host spawns one pinned runner, binds the child pipes to one app session,
//! and accepts only these two exact frame types.
//!
//! @ref LLP 0138#bounded-hermesfabric-gate — process exit, truncation,
//! oversize frames, unknown operations, and trailing data fail the fixture.

use std::fmt;
use std::io::{self, Read, Write};

use expose_scene::{Color, Rect};

use crate::{
    DispatchCommand, EventId, EvidenceClass, FabricTag, MountBatch, MountRevision, Mutation,
    NodeProps, Parent, RuntimeAttestation, TransportSequence, ADAPTER_PROTOCOL_VERSION,
    MAX_DESCRIPTOR_BYTES, MAX_MUTATIONS_PER_MOUNT, MAX_TEXT_BYTES,
};

pub const MAX_FRAME_BYTES: usize = 64 * 1024;
const MAGIC: &[u8; 4] = b"EXF1";
const MESSAGE_HELLO: u8 = 1;
const MESSAGE_MOUNT: u8 = 2;
const MESSAGE_DISPATCH: u8 = 3;

const MUTATION_CREATE: u8 = 1;
const MUTATION_INSERT: u8 = 2;
const MUTATION_UPDATE: u8 = 3;
const MUTATION_REMOVE: u8 = 4;
const MUTATION_DELETE: u8 = 5;

const PROPS_VIEW: u8 = 1;
const PROPS_PARAGRAPH: u8 = 2;
const PARENT_ROOT: u8 = 0;
const PARENT_TAG: u8 = 1;
const EVIDENCE_SYNTHETIC_NON_CREDIT: u8 = 0;

#[derive(Clone, Debug, PartialEq)]
pub enum Message {
    Hello(RuntimeAttestation),
    Mount(MountBatch),
    Dispatch(DispatchCommand),
}

pub fn write_message(writer: &mut impl Write, message: &Message) -> Result<(), ProtocolError> {
    let payload = encode_message(message)?;
    if payload.is_empty() || payload.len() > MAX_FRAME_BYTES {
        return Err(ProtocolError::Oversize(payload.len()));
    }
    writer
        .write_all(&(payload.len() as u32).to_be_bytes())
        .map_err(ProtocolError::from_io)?;
    writer.write_all(&payload).map_err(ProtocolError::from_io)?;
    Ok(())
}

pub fn read_message(reader: &mut impl Read) -> Result<Message, ProtocolError> {
    let mut header = [0u8; 4];
    read_exact_classified(reader, &mut header, true)?;
    let length = u32::from_be_bytes(header) as usize;
    if length == 0 || length > MAX_FRAME_BYTES {
        return Err(ProtocolError::Oversize(length));
    }
    let mut payload = vec![0u8; length];
    read_exact_classified(reader, &mut payload, false)?;
    decode_message(&payload)
}

pub fn encode_message(message: &Message) -> Result<Vec<u8>, ProtocolError> {
    let mut encoder = Encoder::new();
    encoder.bytes(MAGIC);
    encoder.u16(
        u16::try_from(ADAPTER_PROTOCOL_VERSION)
            .map_err(|_| ProtocolError::FieldOverflow("protocol version"))?,
    );
    match message {
        Message::Hello(attestation) => {
            encoder.u8(MESSAGE_HELLO);
            encoder.u8(match attestation.evidence_class {
                EvidenceClass::SyntheticNonCredit => EVIDENCE_SYNTHETIC_NON_CREDIT,
            });
            encoder.text(&attestation.source_bundle_sha256, MAX_DESCRIPTOR_BYTES)?;
            encoder.text(&attestation.hbc_sha256, MAX_DESCRIPTOR_BYTES)?;
            encoder.text(
                &attestation.descriptor_manifest_sha256,
                MAX_DESCRIPTOR_BYTES,
            )?;
            encoder.text(&attestation.hermes_compiler, MAX_DESCRIPTOR_BYTES)?;
            encoder.u32(attestation.hbc_bytecode_version);
            encoder.u32(attestation.runtime_bytecode_version);
            encoder.boolean(attestation.hermes_internal_present);
            encoder.boolean(attestation.hbc_executed);
        }
        Message::Mount(batch) => {
            if batch.mutations.len() > MAX_MUTATIONS_PER_MOUNT {
                return Err(ProtocolError::FieldOverflow("mutation count"));
            }
            encoder.u8(MESSAGE_MOUNT);
            encoder.u64(batch.transport_sequence.0);
            encoder.u64(batch.revision.0);
            encoder.u64(batch.hermes_ack_event.map_or(0, |event| event.0));
            encoder.u16(
                u16::try_from(batch.mutations.len())
                    .map_err(|_| ProtocolError::FieldOverflow("mutation count"))?,
            );
            for mutation in &batch.mutations {
                encode_mutation(&mut encoder, mutation)?;
            }
        }
        Message::Dispatch(command) => {
            encoder.u8(MESSAGE_DISPATCH);
            encoder.u64(command.app.0);
            encoder.u64(command.root.0);
            encoder.u64(command.tag.0);
            encoder.u64(command.event_id.0);
            encoder.text(command.native_event, MAX_DESCRIPTOR_BYTES)?;
        }
    }
    if encoder.output.len() > MAX_FRAME_BYTES {
        return Err(ProtocolError::Oversize(encoder.output.len()));
    }
    Ok(encoder.output)
}

pub fn decode_message(payload: &[u8]) -> Result<Message, ProtocolError> {
    let mut decoder = Decoder::new(payload);
    if decoder.bytes(4)? != MAGIC {
        return Err(ProtocolError::BadMagic);
    }
    let version = decoder.u16()? as u32;
    if version != ADAPTER_PROTOCOL_VERSION {
        return Err(ProtocolError::UnsupportedVersion(version));
    }
    let message = match decoder.u8()? {
        MESSAGE_HELLO => {
            let evidence_class = match decoder.u8()? {
                EVIDENCE_SYNTHETIC_NON_CREDIT => EvidenceClass::SyntheticNonCredit,
                observed => return Err(ProtocolError::UnknownEvidenceClass(observed)),
            };
            Message::Hello(RuntimeAttestation {
                evidence_class,
                source_bundle_sha256: decoder.text(MAX_DESCRIPTOR_BYTES)?,
                hbc_sha256: decoder.text(MAX_DESCRIPTOR_BYTES)?,
                descriptor_manifest_sha256: decoder.text(MAX_DESCRIPTOR_BYTES)?,
                hermes_compiler: decoder.text(MAX_DESCRIPTOR_BYTES)?,
                hbc_bytecode_version: decoder.u32()?,
                runtime_bytecode_version: decoder.u32()?,
                hermes_internal_present: decoder.boolean()?,
                hbc_executed: decoder.boolean()?,
            })
        }
        MESSAGE_MOUNT => {
            let transport_sequence = TransportSequence(decoder.u64()?);
            let revision = MountRevision(decoder.u64()?);
            let ack = decoder.u64()?;
            let count = decoder.u16()? as usize;
            if count > MAX_MUTATIONS_PER_MOUNT {
                return Err(ProtocolError::FieldOverflow("mutation count"));
            }
            let mut mutations = Vec::with_capacity(count);
            for _ in 0..count {
                mutations.push(decode_mutation(&mut decoder)?);
            }
            Message::Mount(MountBatch {
                transport_sequence,
                revision,
                hermes_ack_event: (ack != 0).then_some(EventId(ack)),
                mutations,
            })
        }
        MESSAGE_DISPATCH => {
            let app = crate::AppInstanceId(decoder.u64()?);
            let root = crate::FabricRootId(decoder.u64()?);
            let tag = FabricTag(decoder.u64()?);
            let event_id = EventId(decoder.u64()?);
            let event = decoder.text(MAX_DESCRIPTOR_BYTES)?;
            if event != "click" {
                return Err(ProtocolError::UnknownNativeEvent(event));
            }
            Message::Dispatch(DispatchCommand {
                app,
                root,
                tag,
                event_id,
                native_event: "click",
            })
        }
        observed => return Err(ProtocolError::UnknownMessage(observed)),
    };
    if !decoder.is_empty() {
        return Err(ProtocolError::TrailingBytes(decoder.remaining()));
    }
    Ok(message)
}

fn encode_mutation(encoder: &mut Encoder, mutation: &Mutation) -> Result<(), ProtocolError> {
    match mutation {
        Mutation::Create {
            tag,
            descriptor,
            layout,
            props,
        } => {
            encoder.u8(MUTATION_CREATE);
            encoder.u64(tag.0);
            encoder.text(descriptor, MAX_DESCRIPTOR_BYTES)?;
            encoder.rect(*layout);
            encode_props(encoder, props)?;
        }
        Mutation::Insert {
            parent,
            child,
            index,
        } => {
            encoder.u8(MUTATION_INSERT);
            encode_parent(encoder, *parent);
            encoder.u64(child.0);
            encoder.u16(
                u16::try_from(*index).map_err(|_| ProtocolError::FieldOverflow("child index"))?,
            );
        }
        Mutation::Update { tag, layout, props } => {
            encoder.u8(MUTATION_UPDATE);
            encoder.u64(tag.0);
            encoder.rect(*layout);
            encode_props(encoder, props)?;
        }
        Mutation::Remove {
            parent,
            child,
            index,
        } => {
            encoder.u8(MUTATION_REMOVE);
            encode_parent(encoder, *parent);
            encoder.u64(child.0);
            encoder.u16(
                u16::try_from(*index).map_err(|_| ProtocolError::FieldOverflow("child index"))?,
            );
        }
        Mutation::Delete { tag } => {
            encoder.u8(MUTATION_DELETE);
            encoder.u64(tag.0);
        }
    }
    Ok(())
}

fn decode_mutation(decoder: &mut Decoder<'_>) -> Result<Mutation, ProtocolError> {
    match decoder.u8()? {
        MUTATION_CREATE => Ok(Mutation::Create {
            tag: FabricTag(decoder.u64()?),
            descriptor: decoder.text(MAX_DESCRIPTOR_BYTES)?,
            layout: decoder.rect()?,
            props: decode_props(decoder)?,
        }),
        MUTATION_INSERT => Ok(Mutation::Insert {
            parent: decode_parent(decoder)?,
            child: FabricTag(decoder.u64()?),
            index: decoder.u16()? as usize,
        }),
        MUTATION_UPDATE => Ok(Mutation::Update {
            tag: FabricTag(decoder.u64()?),
            layout: decoder.rect()?,
            props: decode_props(decoder)?,
        }),
        MUTATION_REMOVE => Ok(Mutation::Remove {
            parent: decode_parent(decoder)?,
            child: FabricTag(decoder.u64()?),
            index: decoder.u16()? as usize,
        }),
        MUTATION_DELETE => Ok(Mutation::Delete {
            tag: FabricTag(decoder.u64()?),
        }),
        observed => Err(ProtocolError::UnknownMutation(observed)),
    }
}

fn encode_parent(encoder: &mut Encoder, parent: Parent) {
    match parent {
        Parent::Root => encoder.u8(PARENT_ROOT),
        Parent::Tag(tag) => {
            encoder.u8(PARENT_TAG);
            encoder.u64(tag.0);
        }
    }
}

fn decode_parent(decoder: &mut Decoder<'_>) -> Result<Parent, ProtocolError> {
    match decoder.u8()? {
        PARENT_ROOT => Ok(Parent::Root),
        PARENT_TAG => Ok(Parent::Tag(FabricTag(decoder.u64()?))),
        observed => Err(ProtocolError::UnknownParent(observed)),
    }
}

fn encode_props(encoder: &mut Encoder, props: &NodeProps) -> Result<(), ProtocolError> {
    match props {
        NodeProps::View {
            background,
            pressable,
        } => {
            encoder.u8(PROPS_VIEW);
            encoder.color(*background);
            encoder.u8(u8::from(*pressable));
        }
        NodeProps::Paragraph { text, color } => {
            encoder.u8(PROPS_PARAGRAPH);
            encoder.text(text, MAX_TEXT_BYTES)?;
            encoder.color(*color);
        }
    }
    Ok(())
}

fn decode_props(decoder: &mut Decoder<'_>) -> Result<NodeProps, ProtocolError> {
    match decoder.u8()? {
        PROPS_VIEW => {
            let background = decoder.color()?;
            let pressable = match decoder.u8()? {
                0 => false,
                1 => true,
                observed => return Err(ProtocolError::InvalidBoolean(observed)),
            };
            Ok(NodeProps::View {
                background,
                pressable,
            })
        }
        PROPS_PARAGRAPH => Ok(NodeProps::Paragraph {
            text: decoder.text(MAX_TEXT_BYTES)?,
            color: decoder.color()?,
        }),
        observed => Err(ProtocolError::UnknownProps(observed)),
    }
}

fn read_exact_classified(
    reader: &mut impl Read,
    output: &mut [u8],
    header: bool,
) -> Result<(), ProtocolError> {
    let mut offset = 0;
    while offset < output.len() {
        match reader.read(&mut output[offset..]) {
            Ok(0) if offset == 0 && header => return Err(ProtocolError::ProcessExit),
            Ok(0) => {
                return Err(ProtocolError::Truncated {
                    expected: output.len(),
                    observed: offset,
                })
            }
            Ok(count) => offset += count,
            Err(error) if error.kind() == io::ErrorKind::Interrupted => {}
            Err(error) => return Err(ProtocolError::from_io(error)),
        }
    }
    Ok(())
}

struct Encoder {
    output: Vec<u8>,
}

impl Encoder {
    fn new() -> Self {
        Self { output: Vec::new() }
    }

    fn bytes(&mut self, value: &[u8]) {
        self.output.extend_from_slice(value);
    }

    fn u8(&mut self, value: u8) {
        self.output.push(value);
    }

    fn u16(&mut self, value: u16) {
        self.bytes(&value.to_be_bytes());
    }

    fn u32(&mut self, value: u32) {
        self.bytes(&value.to_be_bytes());
    }

    fn u64(&mut self, value: u64) {
        self.bytes(&value.to_be_bytes());
    }

    fn boolean(&mut self, value: bool) {
        self.u8(u8::from(value));
    }

    fn f32(&mut self, value: f32) {
        self.bytes(&value.to_bits().to_be_bytes());
    }

    fn rect(&mut self, value: Rect) {
        self.f32(value.x);
        self.f32(value.y);
        self.f32(value.w);
        self.f32(value.h);
    }

    fn color(&mut self, value: Color) {
        self.bytes(&[value.r, value.g, value.b, value.a]);
    }

    fn text(&mut self, value: &str, maximum: usize) -> Result<(), ProtocolError> {
        if value.len() > maximum {
            return Err(ProtocolError::FieldOverflow("text"));
        }
        let length =
            u16::try_from(value.len()).map_err(|_| ProtocolError::FieldOverflow("text"))?;
        self.u16(length);
        self.bytes(value.as_bytes());
        Ok(())
    }
}

struct Decoder<'a> {
    input: &'a [u8],
    offset: usize,
}

impl<'a> Decoder<'a> {
    fn new(input: &'a [u8]) -> Self {
        Self { input, offset: 0 }
    }

    fn remaining(&self) -> usize {
        self.input.len().saturating_sub(self.offset)
    }

    fn is_empty(&self) -> bool {
        self.remaining() == 0
    }

    fn bytes(&mut self, count: usize) -> Result<&'a [u8], ProtocolError> {
        let end = self
            .offset
            .checked_add(count)
            .ok_or(ProtocolError::FieldOverflow("frame offset"))?;
        if end > self.input.len() {
            return Err(ProtocolError::Truncated {
                expected: end,
                observed: self.input.len(),
            });
        }
        let value = &self.input[self.offset..end];
        self.offset = end;
        Ok(value)
    }

    fn u8(&mut self) -> Result<u8, ProtocolError> {
        Ok(self.bytes(1)?[0])
    }

    fn u16(&mut self) -> Result<u16, ProtocolError> {
        let bytes: [u8; 2] = self.bytes(2)?.try_into().expect("exact length");
        Ok(u16::from_be_bytes(bytes))
    }

    fn u32(&mut self) -> Result<u32, ProtocolError> {
        let bytes: [u8; 4] = self.bytes(4)?.try_into().expect("exact length");
        Ok(u32::from_be_bytes(bytes))
    }

    fn u64(&mut self) -> Result<u64, ProtocolError> {
        let bytes: [u8; 8] = self.bytes(8)?.try_into().expect("exact length");
        Ok(u64::from_be_bytes(bytes))
    }

    fn boolean(&mut self) -> Result<bool, ProtocolError> {
        match self.u8()? {
            0 => Ok(false),
            1 => Ok(true),
            observed => Err(ProtocolError::InvalidBoolean(observed)),
        }
    }

    fn f32(&mut self) -> Result<f32, ProtocolError> {
        let bytes: [u8; 4] = self.bytes(4)?.try_into().expect("exact length");
        Ok(f32::from_bits(u32::from_be_bytes(bytes)))
    }

    fn rect(&mut self) -> Result<Rect, ProtocolError> {
        Ok(Rect::new(
            self.f32()?,
            self.f32()?,
            self.f32()?,
            self.f32()?,
        ))
    }

    fn color(&mut self) -> Result<Color, ProtocolError> {
        let bytes = self.bytes(4)?;
        Ok(Color::rgba(bytes[0], bytes[1], bytes[2], bytes[3]))
    }

    fn text(&mut self, maximum: usize) -> Result<String, ProtocolError> {
        let length = self.u16()? as usize;
        if length > maximum {
            return Err(ProtocolError::FieldOverflow("text"));
        }
        let bytes = self.bytes(length)?;
        std::str::from_utf8(bytes)
            .map(str::to_string)
            .map_err(|_| ProtocolError::InvalidUtf8)
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub enum ProtocolError {
    ProcessExit,
    Truncated { expected: usize, observed: usize },
    Oversize(usize),
    BadMagic,
    UnsupportedVersion(u32),
    UnknownMessage(u8),
    UnknownMutation(u8),
    UnknownProps(u8),
    UnknownParent(u8),
    UnknownEvidenceClass(u8),
    UnknownNativeEvent(String),
    InvalidBoolean(u8),
    InvalidUtf8,
    TrailingBytes(usize),
    FieldOverflow(&'static str),
    Io(String),
}

impl ProtocolError {
    fn from_io(error: io::Error) -> Self {
        Self::Io(error.kind().to_string())
    }
}

impl fmt::Display for ProtocolError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(formatter, "{self:?}")
    }
}

impl std::error::Error for ProtocolError {}
