//! Exact-free Expose projection and routing boundary.
//!
//! The integration-only host executable converts the pinned Exact public API
//! into these bounded normalized types. This crate never imports Exact.
//!
//! @ref LLP 0143#reuse-boundary — Expose owns presentation and input routing;
//! Exact remains the producer, authenticated transport, decoder, and layout
//! authority.

use std::collections::BTreeMap;
use std::fmt;

use expose_input::{InputEvent, InputRouter, InputSequence, PointerPhase};
use expose_scene::{
    Color, Content, LayerId, Op, Rect, Scene, SurfaceId, TextRole, Transaction, TransactionError,
};
use expose_semantics::{
    Action as ExposeAction, Node as ExposeNode, NodeId, Role as ExposeRole, SemanticsTree,
};

mod scroll;
mod text_input;
pub use scroll::*;
pub use text_input::*;

/// The accepted replay ceiling is part of the integration input identity.
pub const MAX_REPLAY_FRAMES: usize = 64;

/// Direct-manipulation scroll appends at least one replay frame per accepted
/// pointer event, so a five-minute attended session overflows the generic
/// 64-frame ceiling long before its window closes: image 202 failed with
/// `direct-scroll_replay_history_exceeds_its_reviewed_bound` at host_sequence
/// 98 (~15 s in). Scroll keeps full-session replay evidence rather than
/// trimming it, so its ceiling scales to the attended window (300 s × the
/// ~60 events/s an Exact round-trip per action can sustain) instead of
/// reusing the counter bound. The byte ceiling still bounds memory.
/// @ref LLP 0157#6-fling-physics — scroll-specific reviewed replay bound.
pub const MAX_SCROLL_REPLAY_FRAMES: usize = 20_000;

/// Raw authenticated protocol bytes retained from the admitted full snapshot.
pub const MAX_REPLAY_BYTES: usize = 8 * 1024 * 1024;

pub const MAX_TEXT_BYTES: usize = 64;
pub const MAX_VIEWPORT_EXTENT: f32 = 100_000.0;
/// Maximum admitted RGBA8 framebuffer: 64 MiB before allocator overhead.
pub const MAX_VIEWPORT_PIXELS: u64 = 16 * 1024 * 1024;

pub const EXACT_COUNTER_ROOT_ID: &str = "exact.native.counter";
pub const EXACT_COUNTER_ROOT_TEST_ID: &str = "rust-counter-root";
pub const EXACT_COUNTER_COUNT_TEST_ID: &str = "rust-counter-count";
pub const EXACT_COUNTER_HANDLER_TEST_ID: &str = "rust-counter-increment";

/// Pinned producer-visible style allowlist for Exact's admitted Rust counter.
pub const COUNTER_COLUMN_BACKGROUND: Color = Color::rgb(17, 24, 39);
pub const COUNTER_TEXT_FOREGROUND: Color = Color::rgb(249, 250, 251);
pub const COUNTER_TEXT_FONT_SIZE: f32 = 24.0;
pub const COUNTER_TEXT_FONT_WEIGHT: u16 = 700;
pub const COUNTER_BUTTON_BACKGROUND: Color = Color::rgb(37, 99, 235);
pub const COUNTER_BUTTON_FOREGROUND: Color = Color::rgb(255, 255, 255);
pub const COUNTER_BUTTON_BORDER_COLOR: Color = Color::rgb(96, 165, 250);
pub const COUNTER_BUTTON_BORDER_WIDTH: f32 = 1.0;
pub const COUNTER_BUTTON_RADIUS: f32 = 8.0;
pub const COUNTER_LABEL_FONT_SIZE: f32 = 16.0;
pub const COUNTER_LABEL_FONT_WEIGHT: u16 = 400;

pub const COUNTER_BASE_STYLE_MASK_LO: u64 = (1 << 14) | (1 << 18);
pub const COUNTER_BASE_STYLE_MASK_HI: u64 = (1 << 8) | (1 << 9);
pub const COUNTER_COLUMN_STYLE_MASK_LO: u64 = COUNTER_BASE_STYLE_MASK_LO
    | (1 << 0)
    | (1 << 1)
    | (1 << 6)
    | (1 << 7)
    | (1 << 8)
    | (1 << 9)
    | (1 << 29)
    | (1 << 32)
    | (1 << 33);
pub const COUNTER_TEXT_STYLE_MASK_LO: u64 =
    COUNTER_BASE_STYLE_MASK_LO | (1 << 47) | (1 << 59) | (1 << 60);
pub const COUNTER_BUTTON_STYLE_MASK_LO: u64 = COUNTER_BASE_STYLE_MASK_LO
    | (1 << 6)
    | (1 << 7)
    | (1 << 8)
    | (1 << 9)
    | (1 << 29)
    | (1 << 31)
    | (1 << 36)
    | (1 << 37)
    | (1 << 60);
pub const COUNTER_LABEL_STYLE_MASK_LO: u64 = COUNTER_BASE_STYLE_MASK_LO;
pub const COUNTER_STYLE_MASK_HI: u64 = COUNTER_BASE_STYLE_MASK_HI;
pub const COUNTER_RAW_TEXT_STYLE_MASK_LO: u64 = 0;
pub const COUNTER_RAW_TEXT_STYLE_MASK_HI: u64 = 0;

const WINDOW_NODE_NAMESPACE: u64 = 1 << 63;
const COLUMN_LAYER: LayerId = LayerId(1);
const TEXT_LAYER: LayerId = LayerId(2);
const BUTTON_BACKGROUND_LAYER: LayerId = LayerId(3);
const BUTTON_LABEL_LAYER: LayerId = LayerId(4);

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct AppOwnerId(pub u64);

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct RootId(pub u64);

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct Generation(pub u64);

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct ViewId(pub u32);

#[derive(Clone, Copy, Debug, Eq, Hash, Ord, PartialEq, PartialOrd)]
pub struct HandlerId(pub u32);

/// Host-issued ownership tuple for the one admitted app/root/surface session.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Ownership {
    pub app: AppOwnerId,
    pub root: RootId,
    pub surface: SurfaceId,
    pub generation: Generation,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Viewport {
    pub width: f32,
    pub height: f32,
}

impl Viewport {
    pub const fn new(width: f32, height: f32) -> Self {
        Self { width, height }
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct CounterState(u32);

impl CounterState {
    #[allow(non_upper_case_globals)]
    pub const Count0: Self = Self(0);
    #[allow(non_upper_case_globals)]
    pub const Count1: Self = Self(1);

    pub const fn new(value: u32) -> Self {
        Self(value)
    }

    pub const fn value(self) -> u32 {
        self.0
    }

    pub fn count_text(self) -> String {
        format!("Count: {}", self.0)
    }

    const fn projection_stage(self) -> ProjectionStage {
        if self.0 == 0 {
            ProjectionStage::Ready
        } else {
            ProjectionStage::Interactive
        }
    }
}

/// Exact's authenticated projection transaction boundary.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ProjectionStage {
    Ready,
    Interactive,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum NodeKind {
    Column,
    Text,
    Button,
    RawText,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum NormalizedFlexDirection {
    Row,
    Column,
    RowReverse,
    ColumnReverse,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum NormalizedDirection {
    Ltr,
    Rtl,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum NormalizedWritingMode {
    HorizontalTb,
    VerticalRl,
    VerticalLr,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum NormalizedDimension {
    Points(f32),
    Percent(f32),
    Auto,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct NormalizedEdges {
    pub top: Option<NormalizedDimension>,
    pub right: Option<NormalizedDimension>,
    pub bottom: Option<NormalizedDimension>,
    pub left: Option<NormalizedDimension>,
}

impl NormalizedEdges {
    pub const fn none() -> Self {
        Self {
            top: None,
            right: None,
            bottom: None,
            left: None,
        }
    }

    pub const fn all(value: NormalizedDimension) -> Self {
        Self {
            top: Some(value),
            right: Some(value),
            bottom: Some(value),
            left: Some(value),
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct NormalizedStyle {
    pub style_mask_lo: u64,
    pub style_mask_hi: u64,
    pub flex_direction: Option<NormalizedFlexDirection>,
    pub flex_shrink: Option<f32>,
    pub direction: Option<NormalizedDirection>,
    pub writing_mode: Option<NormalizedWritingMode>,
    pub width: Option<NormalizedDimension>,
    pub height: Option<NormalizedDimension>,
    pub padding: NormalizedEdges,
    pub row_gap: Option<f32>,
    pub column_gap: Option<f32>,
    pub background: Option<Color>,
    pub foreground: Option<Color>,
    pub border_width: f32,
    pub border_color: Option<Color>,
    pub radius: f32,
    pub font_size: Option<f32>,
    pub font_weight: Option<u16>,
}

impl NormalizedStyle {
    pub const fn column(background: Color) -> Self {
        Self {
            style_mask_lo: COUNTER_COLUMN_STYLE_MASK_LO,
            style_mask_hi: COUNTER_STYLE_MASK_HI,
            flex_direction: Some(NormalizedFlexDirection::Column),
            flex_shrink: Some(0.0),
            direction: Some(NormalizedDirection::Ltr),
            writing_mode: Some(NormalizedWritingMode::HorizontalTb),
            width: Some(NormalizedDimension::Percent(100.0)),
            height: Some(NormalizedDimension::Percent(100.0)),
            padding: NormalizedEdges::all(NormalizedDimension::Points(24.0)),
            row_gap: Some(16.0),
            column_gap: Some(16.0),
            background: Some(background),
            foreground: None,
            border_width: 0.0,
            border_color: None,
            radius: 0.0,
            font_size: None,
            font_weight: None,
        }
    }

    pub const fn text(foreground: Color) -> Self {
        Self {
            style_mask_lo: COUNTER_TEXT_STYLE_MASK_LO,
            style_mask_hi: COUNTER_STYLE_MASK_HI,
            flex_direction: Some(NormalizedFlexDirection::Column),
            flex_shrink: Some(0.0),
            direction: Some(NormalizedDirection::Ltr),
            writing_mode: Some(NormalizedWritingMode::HorizontalTb),
            width: None,
            height: None,
            padding: NormalizedEdges::none(),
            row_gap: None,
            column_gap: None,
            background: None,
            foreground: Some(foreground),
            border_width: 0.0,
            border_color: None,
            radius: 0.0,
            font_size: Some(COUNTER_TEXT_FONT_SIZE),
            font_weight: Some(COUNTER_TEXT_FONT_WEIGHT),
        }
    }

    pub const fn button(background: Color, foreground: Color) -> Self {
        Self {
            style_mask_lo: COUNTER_BUTTON_STYLE_MASK_LO,
            style_mask_hi: COUNTER_STYLE_MASK_HI,
            flex_direction: Some(NormalizedFlexDirection::Column),
            flex_shrink: Some(0.0),
            direction: Some(NormalizedDirection::Ltr),
            writing_mode: Some(NormalizedWritingMode::HorizontalTb),
            width: None,
            height: None,
            padding: NormalizedEdges::all(NormalizedDimension::Points(12.0)),
            row_gap: None,
            column_gap: None,
            background: Some(background),
            foreground: Some(foreground),
            border_width: COUNTER_BUTTON_BORDER_WIDTH,
            border_color: Some(COUNTER_BUTTON_BORDER_COLOR),
            radius: COUNTER_BUTTON_RADIUS,
            font_size: None,
            font_weight: None,
        }
    }

    pub const fn label() -> Self {
        Self {
            style_mask_lo: COUNTER_LABEL_STYLE_MASK_LO,
            style_mask_hi: COUNTER_STYLE_MASK_HI,
            flex_direction: Some(NormalizedFlexDirection::Column),
            flex_shrink: Some(0.0),
            direction: Some(NormalizedDirection::Ltr),
            writing_mode: Some(NormalizedWritingMode::HorizontalTb),
            width: None,
            height: None,
            padding: NormalizedEdges::none(),
            row_gap: None,
            column_gap: None,
            background: None,
            foreground: None,
            border_width: 0.0,
            border_color: None,
            radius: 0.0,
            font_size: None,
            font_weight: None,
        }
    }

    pub const fn raw_text() -> Self {
        Self {
            style_mask_lo: COUNTER_RAW_TEXT_STYLE_MASK_LO,
            style_mask_hi: COUNTER_RAW_TEXT_STYLE_MASK_HI,
            flex_direction: None,
            flex_shrink: None,
            direction: None,
            writing_mode: None,
            width: None,
            height: None,
            padding: NormalizedEdges::none(),
            row_gap: None,
            column_gap: None,
            background: None,
            foreground: None,
            border_width: 0.0,
            border_color: None,
            radius: 0.0,
            font_size: None,
            font_weight: None,
        }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct NormalizedNode {
    pub id: ViewId,
    pub parent: Option<ViewId>,
    pub kind: NodeKind,
    pub test_id: Option<String>,
    /// Exact-kernel-produced absolute, surface-local layout.
    pub rect: Rect,
    pub style: NormalizedStyle,
    pub text: Option<String>,
    pub handler: Option<HandlerId>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SemanticRole {
    Group,
    Text,
    Button,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SemanticAction {
    Activate,
    Focus,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct NormalizedSemanticNode {
    pub view_id: ViewId,
    pub parent: Option<ViewId>,
    pub role: SemanticRole,
    pub label: Option<String>,
    pub actions: Vec<SemanticAction>,
    pub handler: Option<HandlerId>,
}

/// One complete Exact-produced projection after canonical parsing, execution,
/// layout, and semantics normalization in the integration-only crate.
///
/// The three sequence fields map one-for-one to `ExternalRootProjection`.
/// They must not be collapsed: protocol payloads precede the authenticated
/// Observation, and a Ready barrier may follow that Observation.
#[derive(Clone, Debug, PartialEq)]
pub struct NormalizedProjection {
    pub ownership: Ownership,
    pub stage: ProjectionStage,
    pub state: CounterState,
    pub observation_producer_sequence: u64,
    pub terminal_producer_sequence: u64,
    pub acknowledged_host_sequence: u64,
    pub nodes: Vec<NormalizedNode>,
    pub semantics: Vec<NormalizedSemanticNode>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ProtocolFrameKind {
    FullSnapshot,
    Incremental,
}

/// Raw authenticated protocol payload retained solely for bounded fresh-kernel
/// replay by the integration layer. These fields map one-for-one to
/// `ExternalProtocolFrame`; authenticated non-protocol frames are deliberately
/// absent but still consume producer sequence numbers.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ReplayFrame {
    pub kind: ProtocolFrameKind,
    pub generation: Generation,
    pub producer_sequence: u64,
    pub acknowledged_host_sequence: u64,
    pub payload_schema: String,
    pub payload: Vec<u8>,
}

#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub struct ReplayUsage {
    pub frames: usize,
    pub bytes: usize,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum ActivationSource {
    Pointer,
    Semantic,
}

/// Exact-free intent returned before the integration layer invokes
/// `ExternalRootSession::dispatch_action`.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActionIntent {
    ownership: Ownership,
    input_sequence: InputSequence,
    handler: HandlerId,
    source: ActivationSource,
    ordinal: u64,
    correlation_id: String,
}

impl ActionIntent {
    pub const fn ownership(&self) -> Ownership {
        self.ownership
    }

    pub const fn input_sequence(&self) -> InputSequence {
        self.input_sequence
    }

    pub const fn handler(&self) -> HandlerId {
        self.handler
    }

    pub const fn source(&self) -> ActivationSource {
        self.source
    }

    pub fn correlation_id(&self) -> &str {
        &self.correlation_id
    }
}

/// Exact-free copy of every public field returned by
/// `ExternalRootSession::dispatch_action`.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct NormalizedActionDispatch {
    pub root_id: String,
    pub generation: u64,
    pub test_id: String,
    pub handler_id: u32,
    pub handler_projection_ordinal: u64,
    pub correlation_id: String,
    pub host_sequence: u64,
}

/// Evidence derived from an Exact action dispatch and its authenticated
/// terminal Interactive projection.
///
/// This is not a separately admitted wire message. [`ExactAdapter`] constructs
/// it only after the terminal projection acknowledges the host sequence
/// returned by `ExternalRootSession::dispatch_action`.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ActionReceipt {
    pub ownership: Ownership,
    pub input_sequence: InputSequence,
    pub source: ActivationSource,
    pub root_id: String,
    pub generation: u64,
    pub test_id: String,
    pub handler_id: u32,
    pub handler_projection_ordinal: u64,
    pub correlation_id: String,
    pub host_sequence: u64,
    pub acknowledged_host_sequence: u64,
    pub observation_producer_sequence: u64,
    pub terminal_producer_sequence: u64,
}

/// Opaque process-local identity for one privately staged joint publication.
#[derive(Clone, Eq, PartialEq)]
pub struct StageToken {
    ownership: Ownership,
    ordinal: u64,
    terminal_producer_sequence: u64,
}

impl fmt::Debug for StageToken {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter
            .debug_struct("StageToken")
            .field("ordinal", &self.ordinal)
            .field(
                "terminal_producer_sequence",
                &self.terminal_producer_sequence,
            )
            .finish_non_exhaustive()
    }
}

/// A privately staged Count:1 projection and the receipt derived from it.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct UpdateStage {
    token: StageToken,
    receipt: ActionReceipt,
}

impl UpdateStage {
    pub fn token(&self) -> StageToken {
        self.token.clone()
    }

    pub const fn receipt(&self) -> &ActionReceipt {
        &self.receipt
    }

    pub fn into_token(self) -> StageToken {
        self.token
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Lifecycle {
    AwaitingInitial,
    Active,
    Poisoned,
    TornDown,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct AdapterReadback {
    pub lifecycle: Lifecycle,
    pub visible_state: Option<CounterState>,
    pub surface_count: usize,
    pub semantic_node_count: usize,
    pub handler_count: usize,
    pub focused_surface: Option<SurfaceId>,
    pub focused_semantic_node: Option<NodeId>,
    pub replay: ReplayUsage,
    pub projection_pending: bool,
    pub action_pending: bool,
    pub poison_reason: Option<&'static str>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TeardownReceipt {
    pub ownership: Ownership,
    pub final_readback: AdapterReadback,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum AdapterError {
    InvalidIdentity,
    InvalidViewport,
    WrongLifecycle,
    WrongOwnership,
    ProjectionPending,
    InvalidTopology,
    InvalidGeometry,
    InvalidStyle,
    SemanticMismatch,
    HandlerMismatch,
    InvalidProtocolHistory,
    ReplayOverflow,
    SceneTransaction,
    UnsupportedInput,
    NoActionTarget,
    ActionAlreadyPending,
    ActionAlreadyCompleted,
    StaleActionIntent,
    InvalidHostSequence,
    DispatchMismatch,
    UpdateWithoutDispatchedAction,
    ReceiptMismatch,
    PublicationNotReady,
    StaleStageToken,
    TeardownBlocked,
}

impl AdapterError {
    const fn code(&self) -> &'static str {
        match self {
            Self::InvalidIdentity => "invalid-identity",
            Self::InvalidViewport => "invalid-viewport",
            Self::WrongLifecycle => "wrong-lifecycle",
            Self::WrongOwnership => "wrong-ownership",
            Self::ProjectionPending => "projection-pending",
            Self::InvalidTopology => "invalid-topology",
            Self::InvalidGeometry => "invalid-geometry",
            Self::InvalidStyle => "invalid-style",
            Self::SemanticMismatch => "semantic-mismatch",
            Self::HandlerMismatch => "handler-mismatch",
            Self::InvalidProtocolHistory => "invalid-protocol-history",
            Self::ReplayOverflow => "replay-overflow",
            Self::SceneTransaction => "scene-transaction",
            Self::UnsupportedInput => "unsupported-input",
            Self::NoActionTarget => "no-action-target",
            Self::ActionAlreadyPending => "action-already-pending",
            Self::ActionAlreadyCompleted => "action-already-completed",
            Self::StaleActionIntent => "stale-action-intent",
            Self::InvalidHostSequence => "invalid-host-sequence",
            Self::DispatchMismatch => "dispatch-mismatch",
            Self::UpdateWithoutDispatchedAction => "update-without-dispatched-action",
            Self::ReceiptMismatch => "receipt-mismatch",
            Self::PublicationNotReady => "publication-not-ready",
            Self::StaleStageToken => "stale-stage-token",
            Self::TeardownBlocked => "teardown-blocked",
        }
    }
}

impl fmt::Display for AdapterError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(self.code())
    }
}

impl std::error::Error for AdapterError {}

impl From<TransactionError> for AdapterError {
    fn from(_: TransactionError) -> Self {
        Self::SceneTransaction
    }
}

#[derive(Clone, Debug)]
struct ValidatedProjection {
    projection: NormalizedProjection,
    column: NormalizedNode,
    count_wrapper: NormalizedNode,
    count_raw: NormalizedNode,
    button: NormalizedNode,
    label_wrapper: NormalizedNode,
    label_raw: NormalizedNode,
    handler: HandlerId,
}

#[derive(Clone, Debug)]
struct VisibleProjection {
    scene: Scene,
    semantics: SemanticsTree,
    state: CounterState,
    observation_producer_sequence: u64,
    terminal_producer_sequence: u64,
    acknowledged_host_sequence: u64,
    button_view: ViewId,
    button_rect: Rect,
    handler: HandlerId,
}

#[derive(Clone, Debug)]
struct PendingPublication {
    token: StageToken,
    visible: VisibleProjection,
    replay: Vec<ReplayFrame>,
    receipt: Option<ActionReceipt>,
}

#[derive(Clone, Debug)]
struct InFlightAction {
    intent: ActionIntent,
    dispatch: Option<NormalizedActionDispatch>,
}

/// One fail-closed Exact counter session at the Expose presentation boundary.
///
/// @ref LLP 0143#fail-closed-transaction — candidate scene, semantics, and
/// replay history stay private until one opaque token publishes the complete
/// generation. No candidate mutates the accepted projection in place.
pub struct ExactAdapter {
    ownership: Ownership,
    viewport: Viewport,
    lifecycle: Lifecycle,
    visible: Option<VisibleProjection>,
    pending: Option<PendingPublication>,
    replay: Vec<ReplayFrame>,
    action: Option<InFlightAction>,
    next_stage_ordinal: u64,
    next_action_ordinal: u64,
    next_semantic_sequence: u64,
    router: InputRouter,
    focused_semantic_node: Option<NodeId>,
    poison_reason: Option<&'static str>,
}

impl ExactAdapter {
    pub fn new(ownership: Ownership, viewport: Viewport) -> Result<Self, AdapterError> {
        validate_identity(ownership)?;
        validate_viewport(viewport)?;
        Ok(Self {
            ownership,
            viewport,
            lifecycle: Lifecycle::AwaitingInitial,
            visible: None,
            pending: None,
            replay: Vec::new(),
            action: None,
            next_stage_ordinal: 1,
            next_action_ordinal: 1,
            next_semantic_sequence: 1,
            router: InputRouter::new(),
            focused_semantic_node: None,
            poison_reason: None,
        })
    }

    pub const fn ownership(&self) -> Ownership {
        self.ownership
    }

    pub const fn lifecycle(&self) -> Lifecycle {
        self.lifecycle
    }

    pub fn visible_scene(&self) -> Option<&Scene> {
        self.visible.as_ref().map(|visible| &visible.scene)
    }

    pub fn visible_semantics(&self) -> Option<&SemanticsTree> {
        self.visible.as_ref().map(|visible| &visible.semantics)
    }

    pub fn visible_state(&self) -> Option<CounterState> {
        self.visible.as_ref().map(|visible| visible.state)
    }

    pub fn replay_frames(&self) -> &[ReplayFrame] {
        &self.replay
    }

    pub fn replay_usage(&self) -> ReplayUsage {
        replay_usage(&self.replay)
    }

    /// Validate and privately stage Count:0. The accepted scene, semantics, and
    /// replay history remain empty until [`Self::publish`] receives this token.
    pub fn stage_initial(
        &mut self,
        projection: NormalizedProjection,
        frames: Vec<ReplayFrame>,
    ) -> Result<StageToken, AdapterError> {
        if self.lifecycle != Lifecycle::AwaitingInitial {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if self.pending.is_some() {
            return self.reject(AdapterError::ProjectionPending);
        }
        let replay = match validate_replay(&[], frames, true, 0, &projection) {
            Ok(replay) => replay,
            Err(error) => return self.reject(error),
        };
        let validated = match self.validate_projection(projection, CounterState::Count0) {
            Ok(validated) => validated,
            Err(error) => return self.reject(error),
        };
        let visible = match build_visible(self.ownership.surface, self.viewport, &validated) {
            Ok(visible) => visible,
            Err(error) => return self.reject(error),
        };
        let token = match self.mint_stage_token(visible.terminal_producer_sequence) {
            Ok(token) => token,
            Err(error) => return self.reject(error),
        };
        self.pending = Some(PendingPublication {
            token: token.clone(),
            visible,
            replay,
            receipt: None,
        });
        Ok(token)
    }

    /// Privately stage the next counter value and its candidate replay history.
    ///
    /// @ref LLP 0143#fail-closed-transaction — Exact's terminal authenticated
    /// Interactive observation is the receipt: it must acknowledge the exact
    /// host sequence returned when this Expose input was dispatched.
    pub fn stage_update(
        &mut self,
        projection: NormalizedProjection,
        frames: Vec<ReplayFrame>,
    ) -> Result<UpdateStage, AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if self.pending.is_some() {
            return self.reject(AdapterError::ProjectionPending);
        }
        if self
            .action
            .as_ref()
            .is_none_or(|action| action.dispatch.is_none())
        {
            return self.reject(AdapterError::UpdateWithoutDispatchedAction);
        }
        let accepted_terminal_sequence = self
            .visible
            .as_ref()
            .map_or(0, |visible| visible.terminal_producer_sequence);
        let replay = match validate_replay(
            &self.replay,
            frames,
            false,
            accepted_terminal_sequence,
            &projection,
        ) {
            Ok(replay) => replay,
            Err(error) => return self.reject(error),
        };
        let expected_state = match self
            .visible_state()
            .and_then(|state| state.value().checked_add(1))
            .map(CounterState::new)
        {
            Some(state) => state,
            None => return self.reject(AdapterError::InvalidProtocolHistory),
        };
        let validated = match self.validate_projection(projection, expected_state) {
            Ok(validated) => validated,
            Err(error) => return self.reject(error),
        };
        let visible = match build_visible(self.ownership.surface, self.viewport, &validated) {
            Ok(visible) => visible,
            Err(error) => return self.reject(error),
        };
        if !self.visible.as_ref().is_some_and(|accepted| {
            visible.observation_producer_sequence > accepted.terminal_producer_sequence
                && visible.terminal_producer_sequence > accepted.terminal_producer_sequence
        }) {
            return self.reject(AdapterError::InvalidProtocolHistory);
        }
        let receipt = match self.action_receipt_for_visible(&visible) {
            Ok(receipt) => receipt,
            Err(error) => return self.reject(error),
        };
        let token = match self.mint_stage_token(visible.terminal_producer_sequence) {
            Ok(token) => token,
            Err(error) => return self.reject(error),
        };
        self.pending = Some(PendingPublication {
            token: token.clone(),
            visible,
            replay,
            receipt: Some(receipt.clone()),
        });
        Ok(UpdateStage { token, receipt })
    }

    /// Atomically replace the visible scene/semantics pair and accepted replay.
    ///
    /// Publication is a single move of the private joint state. The integration
    /// layer acknowledges the corresponding Exact projection only after this
    /// succeeds.
    pub fn publish(&mut self, token: StageToken) -> Result<(), AdapterError> {
        let matches = self
            .pending
            .as_ref()
            .is_some_and(|pending| pending.token == token)
            && token.ownership == self.ownership;
        if !matches {
            return self.reject(AdapterError::StaleStageToken);
        }
        let pending = self.pending.take().expect("matched pending publication");
        if pending.visible.state != CounterState::Count0 && pending.receipt.is_none() {
            self.pending = Some(pending);
            return self.reject(AdapterError::PublicationNotReady);
        }
        let updated = pending.receipt.is_some();
        self.visible = Some(pending.visible);
        self.replay = pending.replay;
        self.lifecycle = Lifecycle::Active;
        if updated {
            self.action = None;
        }
        Ok(())
    }

    /// Route one raw Expose pointer event through the visible surface, then hit
    /// test the Exact-kernel-produced button rectangle.
    pub fn begin_pointer_activation(
        &mut self,
        event: InputEvent,
    ) -> Result<ActionIntent, AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        self.require_action_slot()?;
        let visible = self
            .visible
            .as_ref()
            .expect("active lifecycle has visible state");
        let routed = match self.router.route(&visible.scene, event) {
            Some(routed) => routed,
            None => return Err(AdapterError::NoActionTarget),
        };
        let pointer = match routed.event {
            InputEvent::Pointer(pointer) if pointer.phase == PointerPhase::Down => pointer,
            _ => return Err(AdapterError::UnsupportedInput),
        };
        if routed.surface != self.ownership.surface
            || !rect_contains(visible.button_rect, pointer.x, pointer.y)
        {
            return Err(AdapterError::NoActionTarget);
        }
        self.begin_action(routed.sequence, visible.handler, ActivationSource::Pointer)
    }

    /// Route semantic Activate to the same issued handler from a fresh session.
    pub fn begin_semantic_activation(
        &mut self,
        node_id: NodeId,
    ) -> Result<ActionIntent, AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        self.require_action_slot()?;
        let visible = self
            .visible
            .as_ref()
            .expect("active lifecycle has visible state");
        let node = match visible.semantics.node(node_id) {
            Some(node)
                if node.id == NodeId(u64::from(visible.button_view.0))
                    && node.actions.contains(&ExposeAction::Activate) =>
            {
                node
            }
            _ => return self.reject(AdapterError::NoActionTarget),
        };
        let _ = node;
        let sequence = InputSequence(self.next_semantic_sequence);
        self.next_semantic_sequence = match self.next_semantic_sequence.checked_add(1) {
            Some(next) => next,
            None => return self.reject(AdapterError::InvalidIdentity),
        };
        self.router.set_focus(Some(self.ownership.surface));
        self.focused_semantic_node = Some(node_id);
        self.begin_action(sequence, visible.handler, ActivationSource::Semantic)
    }

    /// Bind every public field returned by Exact to this Expose input.
    ///
    /// Exact validates the handler's private session nonce and projection
    /// ordinal before returning this record. The normalized boundary retains
    /// the public result; it does not manufacture a second wire receipt.
    pub fn mark_dispatched(
        &mut self,
        intent: &ActionIntent,
        dispatch: NormalizedActionDispatch,
    ) -> Result<(), AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        let matches_pending = self
            .action
            .as_ref()
            .is_some_and(|action| action.intent == *intent && action.dispatch.is_none());
        if !matches_pending {
            return self.reject(AdapterError::StaleActionIntent);
        }
        if dispatch.host_sequence == 0 {
            return self.reject(AdapterError::InvalidHostSequence);
        }
        if dispatch.root_id != EXACT_COUNTER_ROOT_ID
            || dispatch.generation != self.ownership.generation.0
            || dispatch.test_id != EXACT_COUNTER_HANDLER_TEST_ID
            || dispatch.handler_id != intent.handler.0
            || dispatch.handler_projection_ordinal == 0
            || dispatch.correlation_id != intent.correlation_id
        {
            return self.reject(AdapterError::DispatchMismatch);
        }
        self.action
            .as_mut()
            .expect("matched pending action")
            .dispatch = Some(dispatch);
        Ok(())
    }

    /// Fail a post-publication integration operation such as Exact projection
    /// acceptance or orderly transport handling.
    ///
    /// @ref LLP 0143#fail-closed-transaction — once a generation was visible,
    /// any terminal failure removes its scene and semantics together, clears
    /// routing/replay state, and permanently poisons the session.
    pub fn fail_visible(&mut self, reason: &'static str) {
        self.poison(reason);
    }

    pub fn teardown(&mut self) -> Result<TeardownReceipt, AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if self.pending.is_some() || self.action.is_some() {
            return self.reject(AdapterError::TeardownBlocked);
        }
        self.visible = None;
        self.replay.clear();
        self.router.set_focus(None);
        self.focused_semantic_node = None;
        self.lifecycle = Lifecycle::TornDown;
        Ok(TeardownReceipt {
            ownership: self.ownership,
            final_readback: self.readback(),
        })
    }

    pub fn readback(&self) -> AdapterReadback {
        AdapterReadback {
            lifecycle: self.lifecycle,
            visible_state: self.visible_state(),
            surface_count: self
                .visible
                .as_ref()
                .map_or(0, |visible| visible.scene.surfaces().len()),
            semantic_node_count: self
                .visible
                .as_ref()
                .map_or(0, |visible| count_semantic_nodes(visible.semantics.root())),
            handler_count: usize::from(self.visible.is_some()),
            focused_surface: self.router.focused_surface(),
            focused_semantic_node: self.focused_semantic_node,
            replay: self.replay_usage(),
            projection_pending: self.pending.is_some(),
            action_pending: self.action.is_some(),
            poison_reason: self.poison_reason,
        }
    }

    fn validate_projection(
        &self,
        projection: NormalizedProjection,
        expected_state: CounterState,
    ) -> Result<ValidatedProjection, AdapterError> {
        if projection.ownership != self.ownership {
            return Err(AdapterError::WrongOwnership);
        }
        let expected_stage = expected_state.projection_stage();
        let expected_count_text = expected_state.count_text();
        if projection.state != expected_state
            || projection.stage != expected_stage
            || projection.observation_producer_sequence == 0
            || projection.terminal_producer_sequence < projection.observation_producer_sequence
            || (projection.stage == ProjectionStage::Interactive
                && projection.terminal_producer_sequence
                    != projection.observation_producer_sequence)
            || (projection.stage == ProjectionStage::Ready
                && projection.terminal_producer_sequence
                    != projection.observation_producer_sequence
                && projection.observation_producer_sequence.checked_add(1)
                    != Some(projection.terminal_producer_sequence))
            || (projection.stage == ProjectionStage::Ready
                && projection.acknowledged_host_sequence != 0)
        {
            return Err(AdapterError::InvalidProtocolHistory);
        }
        // @ref LLP 0143#admitted-vertical — the pinned Exact counter projection
        // has four host-element wrappers and two distinct raw-text leaves.
        // Collapsing either wrapper/leaf pair loses Exact topology and makes
        // leaf geometry impossible to attest.
        if projection.nodes.len() != 6 || projection.semantics.len() != 6 {
            return Err(AdapterError::InvalidTopology);
        }
        let mut nodes = BTreeMap::new();
        for node in &projection.nodes {
            if node.id.0 == 0 || nodes.insert(node.id, node.clone()).is_some() {
                return Err(AdapterError::InvalidTopology);
            }
            validate_rect(node.rect, self.viewport)?;
            validate_text(node.text.as_deref())?;
            validate_text(node.test_id.as_deref())?;
        }
        let columns = projection
            .nodes
            .iter()
            .filter(|node| node.kind == NodeKind::Column)
            .collect::<Vec<_>>();
        let texts = projection
            .nodes
            .iter()
            .filter(|node| node.kind == NodeKind::Text)
            .collect::<Vec<_>>();
        let raw_texts = projection
            .nodes
            .iter()
            .filter(|node| node.kind == NodeKind::RawText)
            .collect::<Vec<_>>();
        let buttons = projection
            .nodes
            .iter()
            .filter(|node| node.kind == NodeKind::Button)
            .collect::<Vec<_>>();
        if columns.len() != 1 || texts.len() != 2 || raw_texts.len() != 2 || buttons.len() != 1 {
            return Err(AdapterError::InvalidTopology);
        }
        let column = (*columns[0]).clone();
        let button = (*buttons[0]).clone();
        let count_wrapper = texts
            .iter()
            .find(|node| {
                node.parent == Some(column.id)
                    && node.test_id.as_deref() == Some(EXACT_COUNTER_COUNT_TEST_ID)
                    && node.text.as_deref() == Some(expected_count_text.as_str())
            })
            .map(|node| (**node).clone())
            .ok_or(AdapterError::InvalidTopology)?;
        let label_wrapper = texts
            .iter()
            .find(|node| {
                node.parent == Some(button.id)
                    && node.test_id.is_none()
                    && node.text.as_deref() == Some("Increment")
            })
            .map(|node| (**node).clone())
            .ok_or(AdapterError::InvalidTopology)?;
        let count_raw = raw_texts
            .iter()
            .find(|node| {
                node.parent == Some(count_wrapper.id)
                    && node.test_id.is_none()
                    && node.text.as_deref() == Some(expected_count_text.as_str())
            })
            .map(|node| (**node).clone())
            .ok_or(AdapterError::InvalidTopology)?;
        let label_raw = raw_texts
            .iter()
            .find(|node| {
                node.parent == Some(label_wrapper.id)
                    && node.test_id.is_none()
                    && node.text.as_deref() == Some("Increment")
            })
            .map(|node| (**node).clone())
            .ok_or(AdapterError::InvalidTopology)?;
        let aggregate_text = format!("{expected_count_text}Increment");
        if column.parent.is_some()
            || count_wrapper.parent != Some(column.id)
            || count_raw.parent != Some(count_wrapper.id)
            || button.parent != Some(column.id)
            || label_wrapper.parent != Some(button.id)
            || label_raw.parent != Some(label_wrapper.id)
            || column.test_id.as_deref() != Some(EXACT_COUNTER_ROOT_TEST_ID)
            || count_wrapper.test_id.as_deref() != Some(EXACT_COUNTER_COUNT_TEST_ID)
            || count_raw.test_id.is_some()
            || button.test_id.as_deref() != Some(EXACT_COUNTER_HANDLER_TEST_ID)
            || label_wrapper.test_id.is_some()
            || label_raw.test_id.is_some()
            || column.text.as_deref() != Some(aggregate_text.as_str())
            || count_wrapper.text.as_deref() != Some(expected_count_text.as_str())
            || count_raw.text.as_deref() != Some(expected_count_text.as_str())
            || button.text.as_deref() != Some("Increment")
            || label_wrapper.text.as_deref() != Some("Increment")
            || label_raw.text.as_deref() != Some("Increment")
            || column.handler.is_some()
            || count_wrapper.handler.is_some()
            || count_raw.handler.is_some()
            || label_wrapper.handler.is_some()
            || label_raw.handler.is_some()
            || button.handler.is_none()
            || column.rect != Rect::new(0.0, 0.0, self.viewport.width, self.viewport.height)
            || !rect_contains_rect(column.rect, count_wrapper.rect)
            || !rect_contains_rect(count_wrapper.rect, count_raw.rect)
            || !rect_contains_rect(column.rect, button.rect)
            || !rect_contains_rect(button.rect, label_wrapper.rect)
            || !rect_contains_rect(label_wrapper.rect, label_raw.rect)
        {
            return Err(AdapterError::InvalidTopology);
        }
        validate_style(
            column.style,
            NormalizedStyle::column(COUNTER_COLUMN_BACKGROUND),
        )?;
        validate_style(
            count_wrapper.style,
            NormalizedStyle::text(COUNTER_TEXT_FOREGROUND),
        )?;
        validate_style(count_raw.style, NormalizedStyle::raw_text())?;
        validate_style(
            button.style,
            NormalizedStyle::button(COUNTER_BUTTON_BACKGROUND, COUNTER_BUTTON_FOREGROUND),
        )?;
        validate_style(label_wrapper.style, NormalizedStyle::label())?;
        validate_style(label_raw.style, NormalizedStyle::raw_text())?;
        let handler = button.handler.expect("checked button handler");
        if handler.0 == 0 {
            return Err(AdapterError::HandlerMismatch);
        }
        validate_semantics(
            &projection,
            [
                &column,
                &count_wrapper,
                &count_raw,
                &button,
                &label_wrapper,
                &label_raw,
            ],
            handler,
        )?;
        Ok(ValidatedProjection {
            projection,
            column,
            count_wrapper,
            count_raw,
            button,
            label_wrapper,
            label_raw,
            handler,
        })
    }

    fn require_action_slot(&mut self) -> Result<(), AdapterError> {
        if self.pending.is_some() || self.action.is_some() {
            return self.reject(AdapterError::ActionAlreadyPending);
        }
        if self.visible_state().is_none() {
            return self.reject(AdapterError::WrongLifecycle);
        }
        Ok(())
    }

    fn begin_action(
        &mut self,
        sequence: InputSequence,
        handler: HandlerId,
        source: ActivationSource,
    ) -> Result<ActionIntent, AdapterError> {
        if sequence.0 == 0 {
            return self.reject(AdapterError::InvalidIdentity);
        }
        let ordinal = self.next_action_ordinal;
        let correlation_id = action_correlation_id(self.ownership, sequence, handler, ordinal);
        let intent = ActionIntent {
            ownership: self.ownership,
            input_sequence: sequence,
            handler,
            source,
            ordinal,
            correlation_id,
        };
        self.next_action_ordinal = match self.next_action_ordinal.checked_add(1) {
            Some(next) => next,
            None => return self.reject(AdapterError::InvalidIdentity),
        };
        self.action = Some(InFlightAction {
            intent: intent.clone(),
            dispatch: None,
        });
        Ok(intent)
    }

    fn action_receipt_for_visible(
        &self,
        visible: &VisibleProjection,
    ) -> Result<ActionReceipt, AdapterError> {
        let action = self
            .action
            .as_ref()
            .ok_or(AdapterError::UpdateWithoutDispatchedAction)?;
        let dispatch = action
            .dispatch
            .as_ref()
            .ok_or(AdapterError::UpdateWithoutDispatchedAction)?;
        let accepted_terminal_sequence = self
            .visible
            .as_ref()
            .map_or(0, |accepted| accepted.terminal_producer_sequence);
        if visible.acknowledged_host_sequence < dispatch.host_sequence
            || visible.observation_producer_sequence <= accepted_terminal_sequence
            || visible.terminal_producer_sequence < visible.observation_producer_sequence
        {
            return Err(AdapterError::ReceiptMismatch);
        }
        Ok(ActionReceipt {
            ownership: self.ownership,
            input_sequence: action.intent.input_sequence,
            source: action.intent.source,
            root_id: dispatch.root_id.clone(),
            generation: dispatch.generation,
            test_id: dispatch.test_id.clone(),
            handler_id: dispatch.handler_id,
            handler_projection_ordinal: dispatch.handler_projection_ordinal,
            correlation_id: dispatch.correlation_id.clone(),
            host_sequence: dispatch.host_sequence,
            acknowledged_host_sequence: visible.acknowledged_host_sequence,
            observation_producer_sequence: visible.observation_producer_sequence,
            terminal_producer_sequence: visible.terminal_producer_sequence,
        })
    }

    fn mint_stage_token(
        &mut self,
        terminal_producer_sequence: u64,
    ) -> Result<StageToken, AdapterError> {
        let token = StageToken {
            ownership: self.ownership,
            ordinal: self.next_stage_ordinal,
            terminal_producer_sequence,
        };
        self.next_stage_ordinal = self
            .next_stage_ordinal
            .checked_add(1)
            .ok_or(AdapterError::InvalidIdentity)?;
        Ok(token)
    }

    fn reject<T>(&mut self, error: AdapterError) -> Result<T, AdapterError> {
        self.poison(error.code());
        Err(error)
    }

    fn poison(&mut self, reason: &'static str) {
        if self.lifecycle == Lifecycle::TornDown {
            return;
        }
        self.visible = None;
        self.pending = None;
        self.replay.clear();
        self.action = None;
        self.router.set_focus(None);
        self.focused_semantic_node = None;
        self.lifecycle = Lifecycle::Poisoned;
        self.poison_reason = Some(reason);
    }
}

fn validate_identity(ownership: Ownership) -> Result<(), AdapterError> {
    if ownership.app.0 == 0
        || ownership.root.0 == 0
        || ownership.surface.0 == 0
        || ownership.surface.0 >= WINDOW_NODE_NAMESPACE
        || ownership.generation.0 == 0
    {
        return Err(AdapterError::InvalidIdentity);
    }
    Ok(())
}

fn validate_viewport(viewport: Viewport) -> Result<(), AdapterError> {
    if !viewport.width.is_finite()
        || !viewport.height.is_finite()
        || viewport.width <= 0.0
        || viewport.height <= 0.0
        || viewport.width > MAX_VIEWPORT_EXTENT
        || viewport.height > MAX_VIEWPORT_EXTENT
    {
        return Err(AdapterError::InvalidViewport);
    }
    let pixel_width = viewport.width.ceil() as u64;
    let pixel_height = viewport.height.ceil() as u64;
    // @ref LLP 0143#required-fixtures — reject out-of-budget geometry before
    // it can become a potentially aborting RGBA framebuffer allocation.
    if pixel_width
        .checked_mul(pixel_height)
        .is_none_or(|pixels| pixels > MAX_VIEWPORT_PIXELS)
    {
        return Err(AdapterError::InvalidViewport);
    }
    Ok(())
}

fn validate_rect(rect: Rect, viewport: Viewport) -> Result<(), AdapterError> {
    if !rect.x.is_finite()
        || !rect.y.is_finite()
        || !rect.w.is_finite()
        || !rect.h.is_finite()
        || rect.x < 0.0
        || rect.y < 0.0
        || rect.w <= 0.0
        || rect.h <= 0.0
        || rect.x + rect.w > viewport.width
        || rect.y + rect.h > viewport.height
        || !(rect.x + rect.w).is_finite()
        || !(rect.y + rect.h).is_finite()
    {
        return Err(AdapterError::InvalidGeometry);
    }
    Ok(())
}

fn validate_text(text: Option<&str>) -> Result<(), AdapterError> {
    if let Some(text) = text {
        if text.is_empty()
            || text.len() > MAX_TEXT_BYTES
            || !text
                .bytes()
                .all(|byte| byte.is_ascii_graphic() || byte == b' ')
        {
            return Err(AdapterError::InvalidTopology);
        }
    }
    Ok(())
}

fn validate_style(style: NormalizedStyle, expected: NormalizedStyle) -> Result<(), AdapterError> {
    if !style.border_width.is_finite()
        || !style.radius.is_finite()
        || style.border_width < 0.0
        || style.radius < 0.0
        || !normalized_dimension_is_finite(style.width)
        || !normalized_dimension_is_finite(style.height)
        || !normalized_edges_are_finite(style.padding)
        || style
            .flex_shrink
            .is_some_and(|shrink| !shrink.is_finite() || shrink < 0.0)
        || style
            .row_gap
            .is_some_and(|gap| !gap.is_finite() || gap < 0.0)
        || style
            .column_gap
            .is_some_and(|gap| !gap.is_finite() || gap < 0.0)
        || style
            .font_size
            .is_some_and(|size| !size.is_finite() || size <= 0.0)
    {
        return Err(AdapterError::InvalidStyle);
    }
    // @ref LLP 0143#admitted-vertical — this first vertical is an exact
    // producer-style allowlist, not a general style bridge. Any drift is
    // rejected before scene/semantics publication.
    if style != expected {
        return Err(AdapterError::InvalidStyle);
    }
    Ok(())
}

fn normalized_dimension_is_finite(dimension: Option<NormalizedDimension>) -> bool {
    dimension.is_none_or(|dimension| match dimension {
        NormalizedDimension::Points(value) | NormalizedDimension::Percent(value) => {
            value.is_finite()
        }
        NormalizedDimension::Auto => true,
    })
}

fn normalized_edges_are_finite(edges: NormalizedEdges) -> bool {
    normalized_dimension_is_finite(edges.top)
        && normalized_dimension_is_finite(edges.right)
        && normalized_dimension_is_finite(edges.bottom)
        && normalized_dimension_is_finite(edges.left)
}

fn validate_semantics(
    projection: &NormalizedProjection,
    nodes_in_tree_order: [&NormalizedNode; 6],
    handler: HandlerId,
) -> Result<(), AdapterError> {
    let [column, count_wrapper, count_raw, button, label_wrapper, label_raw] = nodes_in_tree_order;
    let nodes = projection
        .nodes
        .iter()
        .map(|node| (node.id, node))
        .collect::<BTreeMap<_, _>>();
    let mut semantics = BTreeMap::new();
    for node in &projection.semantics {
        let Some(projected) = nodes.get(&node.view_id) else {
            return Err(AdapterError::SemanticMismatch);
        };
        // @ref LLP 0143#admitted-vertical — semantics retains the same six-node
        // parent graph as the Exact host projection; matching IDs without
        // parentage would admit a flattened or reparented accessibility tree.
        if node.parent != projected.parent || semantics.insert(node.view_id, node).is_some() {
            return Err(AdapterError::SemanticMismatch);
        }
    }
    let column_semantics = semantics
        .get(&column.id)
        .ok_or(AdapterError::SemanticMismatch)?;
    let count_wrapper_semantics = semantics
        .get(&count_wrapper.id)
        .ok_or(AdapterError::SemanticMismatch)?;
    let count_raw_semantics = semantics
        .get(&count_raw.id)
        .ok_or(AdapterError::SemanticMismatch)?;
    let button_semantics = semantics
        .get(&button.id)
        .ok_or(AdapterError::SemanticMismatch)?;
    let label_wrapper_semantics = semantics
        .get(&label_wrapper.id)
        .ok_or(AdapterError::SemanticMismatch)?;
    let label_raw_semantics = semantics
        .get(&label_raw.id)
        .ok_or(AdapterError::SemanticMismatch)?;
    if column_semantics.parent.is_some()
        || column_semantics.role != SemanticRole::Group
        || column_semantics.label.is_some()
        || !column_semantics.actions.is_empty()
        || column_semantics.handler.is_some()
        || count_wrapper_semantics.role != SemanticRole::Text
        || count_wrapper_semantics.label.as_deref() != count_wrapper.text.as_deref()
        || !count_wrapper_semantics.actions.is_empty()
        || count_wrapper_semantics.handler.is_some()
        || count_raw_semantics.role != SemanticRole::Text
        || count_raw_semantics.label.as_deref() != count_raw.text.as_deref()
        || !count_raw_semantics.actions.is_empty()
        || count_raw_semantics.handler.is_some()
        || button_semantics.role != SemanticRole::Button
        || button_semantics.label.as_deref() != label_raw.text.as_deref()
        || button_semantics.actions != [SemanticAction::Activate]
        || button_semantics.handler != Some(handler)
        || label_wrapper_semantics.role != SemanticRole::Text
        || label_wrapper_semantics.label.as_deref() != label_wrapper.text.as_deref()
        || !label_wrapper_semantics.actions.is_empty()
        || label_wrapper_semantics.handler.is_some()
        || label_raw_semantics.role != SemanticRole::Text
        || label_raw_semantics.label.as_deref() != label_raw.text.as_deref()
        || !label_raw_semantics.actions.is_empty()
        || label_raw_semantics.handler.is_some()
    {
        return Err(AdapterError::SemanticMismatch);
    }
    Ok(())
}

fn build_visible(
    surface: SurfaceId,
    viewport: Viewport,
    validated: &ValidatedProjection,
) -> Result<VisibleProjection, AdapterError> {
    let column_color = validated
        .column
        .style
        .background
        .ok_or(AdapterError::InvalidStyle)?;
    let text_color = validated
        .count_wrapper
        .style
        .foreground
        .ok_or(AdapterError::InvalidStyle)?;
    let button_background = validated
        .button
        .style
        .background
        .ok_or(AdapterError::InvalidStyle)?;
    let button_foreground = validated
        .button
        .style
        .foreground
        .ok_or(AdapterError::InvalidStyle)?;
    let button_border = validated
        .button
        .style
        .border_color
        .ok_or(AdapterError::InvalidStyle)?;
    let text_font_size = validated
        .count_wrapper
        .style
        .font_size
        .ok_or(AdapterError::InvalidStyle)?;
    let text_font_weight = validated
        .count_wrapper
        .style
        .font_weight
        .ok_or(AdapterError::InvalidStyle)?;

    // @ref LLP 0143#admitted-vertical — Exact's Text host wrappers carry
    // typography/inherited color, but only their raw-text children provide the
    // glyph geometry and drawable strings. The label's absent font values
    // resolve to Exact's deterministic 16/400 defaults.
    let transaction = Transaction::new()
        .push(Op::CreateSurface {
            surface,
            rect: Rect::new(0.0, 0.0, viewport.width, viewport.height),
        })
        .push(Op::CreateLayer {
            surface,
            layer: COLUMN_LAYER,
            rect: validated.column.rect,
            content: Content::Solid(column_color),
        })
        .push(Op::CreateLayer {
            surface,
            layer: TEXT_LAYER,
            rect: validated.count_raw.rect,
            content: Content::StyledGlyphBlocks {
                text: validated
                    .count_raw
                    .text
                    .clone()
                    .ok_or(AdapterError::InvalidTopology)?,
                color: text_color,
                font_size: text_font_size,
                font_weight: text_font_weight,
                role: TextRole::Text,
            },
        })
        .push(Op::CreateLayer {
            surface,
            layer: BUTTON_BACKGROUND_LAYER,
            rect: validated.button.rect,
            content: Content::RoundedRect {
                fill: button_background,
                border: Some(button_border),
                border_width: validated.button.style.border_width,
                radius: validated.button.style.radius,
            },
        })
        .push(Op::CreateLayer {
            surface,
            layer: BUTTON_LABEL_LAYER,
            rect: validated.label_raw.rect,
            content: Content::StyledGlyphBlocks {
                text: validated
                    .label_raw
                    .text
                    .clone()
                    .ok_or(AdapterError::InvalidTopology)?,
                color: button_foreground,
                font_size: COUNTER_LABEL_FONT_SIZE,
                font_weight: COUNTER_LABEL_FONT_WEIGHT,
                role: TextRole::Text,
            },
        });
    let mut scene = Scene::new();
    scene.apply(&transaction)?;

    let semantics = SemanticsTree::new(
        ExposeNode::new(window_node_id(surface), ExposeRole::Window)
            .label("Exact Native counter")
            .child(
                ExposeNode::new(NodeId(u64::from(validated.column.id.0)), ExposeRole::Group)
                    .child(
                        ExposeNode::new(
                            NodeId(u64::from(validated.count_wrapper.id.0)),
                            ExposeRole::Text,
                        )
                        .label(
                            validated
                                .count_wrapper
                                .text
                                .as_deref()
                                .ok_or(AdapterError::InvalidTopology)?,
                        )
                        .child(
                            ExposeNode::new(
                                NodeId(u64::from(validated.count_raw.id.0)),
                                ExposeRole::Text,
                            )
                            .label(
                                validated
                                    .count_raw
                                    .text
                                    .as_deref()
                                    .ok_or(AdapterError::InvalidTopology)?,
                            ),
                        ),
                    )
                    .child(
                        ExposeNode::new(
                            NodeId(u64::from(validated.button.id.0)),
                            ExposeRole::Button,
                        )
                        .label(
                            validated
                                .label_raw
                                .text
                                .as_deref()
                                .ok_or(AdapterError::InvalidTopology)?,
                        )
                        .action(ExposeAction::Focus)
                        .action(ExposeAction::Activate)
                        .child(
                            ExposeNode::new(
                                NodeId(u64::from(validated.label_wrapper.id.0)),
                                ExposeRole::Text,
                            )
                            .label(
                                validated
                                    .label_wrapper
                                    .text
                                    .as_deref()
                                    .ok_or(AdapterError::InvalidTopology)?,
                            )
                            .child(
                                ExposeNode::new(
                                    NodeId(u64::from(validated.label_raw.id.0)),
                                    ExposeRole::Text,
                                )
                                .label(
                                    validated
                                        .label_raw
                                        .text
                                        .as_deref()
                                        .ok_or(AdapterError::InvalidTopology)?,
                                ),
                            ),
                        ),
                    ),
            ),
    );
    Ok(VisibleProjection {
        scene,
        semantics,
        state: validated.projection.state,
        observation_producer_sequence: validated.projection.observation_producer_sequence,
        terminal_producer_sequence: validated.projection.terminal_producer_sequence,
        acknowledged_host_sequence: validated.projection.acknowledged_host_sequence,
        button_view: validated.button.id,
        button_rect: validated.button.rect,
        handler: validated.handler,
    })
}

fn validate_replay(
    accepted: &[ReplayFrame],
    candidate: Vec<ReplayFrame>,
    initial: bool,
    accepted_terminal_sequence: u64,
    projection: &NormalizedProjection,
) -> Result<Vec<ReplayFrame>, AdapterError> {
    let expected_stage = if initial {
        ProjectionStage::Ready
    } else {
        ProjectionStage::Interactive
    };
    if candidate.is_empty()
        || initial != accepted.is_empty()
        || projection.stage != expected_stage
        || projection.observation_producer_sequence == 0
        || projection.terminal_producer_sequence < projection.observation_producer_sequence
        || (initial && accepted_terminal_sequence != 0)
        || (!initial && accepted_terminal_sequence == 0)
        || (initial
            && projection.terminal_producer_sequence != projection.observation_producer_sequence
            && projection.observation_producer_sequence.checked_add(1)
                != Some(projection.terminal_producer_sequence))
        || (!initial
            && projection.terminal_producer_sequence != projection.observation_producer_sequence)
    {
        return Err(AdapterError::InvalidProtocolHistory);
    }
    if initial {
        if candidate.first().map(|frame| frame.kind) != Some(ProtocolFrameKind::FullSnapshot)
            || candidate
                .iter()
                .skip(1)
                .any(|frame| frame.kind != ProtocolFrameKind::Incremental)
        {
            return Err(AdapterError::InvalidProtocolHistory);
        }
    } else if candidate
        .iter()
        .any(|frame| frame.kind != ProtocolFrameKind::Incremental)
    {
        return Err(AdapterError::InvalidProtocolHistory);
    }

    // @ref LLP 0143#fail-closed-transaction — Exact's authenticated producer
    // sequence is global and contiguous. Replay omits Observation/Ready bytes,
    // so the prior accepted terminal watermark—not the prior protocol
    // payload—is the next transaction's sequence predecessor.
    let mut previous_sequence = accepted_terminal_sequence;
    let mut previous_acknowledgement = accepted
        .last()
        .map_or(0, |frame| frame.acknowledged_host_sequence);
    let mut usage = replay_usage(accepted);
    for frame in &candidate {
        let expected_sequence = previous_sequence
            .checked_add(1)
            .ok_or(AdapterError::InvalidProtocolHistory)?;
        if frame.generation != projection.ownership.generation
            || frame.producer_sequence != expected_sequence
            || frame.acknowledged_host_sequence < previous_acknowledgement
            || frame.acknowledged_host_sequence > projection.acknowledged_host_sequence
            || frame.payload_schema.is_empty()
            || frame.payload.is_empty()
        {
            return Err(AdapterError::InvalidProtocolHistory);
        }
        previous_sequence = frame.producer_sequence;
        previous_acknowledgement = frame.acknowledged_host_sequence;
        usage.frames = usage
            .frames
            .checked_add(1)
            .ok_or(AdapterError::ReplayOverflow)?;
        usage.bytes = usage
            .bytes
            .checked_add(frame.payload.len())
            .ok_or(AdapterError::ReplayOverflow)?;
        if usage.frames > MAX_REPLAY_FRAMES || usage.bytes > MAX_REPLAY_BYTES {
            return Err(AdapterError::ReplayOverflow);
        }
    }
    if previous_sequence
        .checked_add(1)
        .is_none_or(|expected| expected != projection.observation_producer_sequence)
    {
        return Err(AdapterError::InvalidProtocolHistory);
    }
    let mut replay = Vec::with_capacity(usage.frames);
    replay.extend_from_slice(accepted);
    replay.extend(candidate);
    Ok(replay)
}

fn replay_usage(frames: &[ReplayFrame]) -> ReplayUsage {
    ReplayUsage {
        frames: frames.len(),
        bytes: frames.iter().map(|frame| frame.payload.len()).sum(),
    }
}

fn rect_contains(rect: Rect, x: f32, y: f32) -> bool {
    x.is_finite()
        && y.is_finite()
        && x >= rect.x
        && y >= rect.y
        && x < rect.x + rect.w
        && y < rect.y + rect.h
}

fn rect_contains_rect(parent: Rect, child: Rect) -> bool {
    child.x >= parent.x
        && child.y >= parent.y
        && child.x + child.w <= parent.x + parent.w
        && child.y + child.h <= parent.y + parent.h
}

fn action_correlation_id(
    ownership: Ownership,
    input_sequence: InputSequence,
    handler: HandlerId,
    ordinal: u64,
) -> String {
    format!(
        "expose:{:016x}:{:016x}:{:016x}:{:016x}:{:016x}:{:08x}:{:016x}",
        ownership.app.0,
        ownership.root.0,
        ownership.surface.0,
        ownership.generation.0,
        input_sequence.0,
        handler.0,
        ordinal
    )
}

fn window_node_id(surface: SurfaceId) -> NodeId {
    NodeId(WINDOW_NODE_NAMESPACE | surface.0)
}

fn count_semantic_nodes(node: &ExposeNode) -> usize {
    1 + node
        .children
        .iter()
        .map(count_semantic_nodes)
        .sum::<usize>()
}

#[cfg(test)]
mod tests {
    use super::*;
    use expose_backend_drm::{
        AtomicPresentRequest, DrmConfig, DrmPresenter, DrmTransport, DRM_FORMAT_XRGB8888,
    };
    use expose_backend_headless::HeadlessBackend;
    use expose_input::{PointerEvent, PointerPhase};
    use expose_scene::backend::{Frame, RenderBackend};
    use std::convert::Infallible;

    const OWNER: Ownership = Ownership {
        app: AppOwnerId(1),
        root: RootId(2),
        surface: SurfaceId(3),
        generation: Generation(4),
    };
    const VIEWPORT: Viewport = Viewport::new(320.0, 240.0);
    const COLUMN: ViewId = ViewId(10);
    const COUNT_WRAPPER: ViewId = ViewId(11);
    const COUNT_RAW: ViewId = ViewId(12);
    const BUTTON: ViewId = ViewId(13);
    const LABEL_WRAPPER: ViewId = ViewId(14);
    const LABEL_RAW: ViewId = ViewId(15);
    const HANDLER: HandlerId = HandlerId(19);

    #[derive(Debug, PartialEq, Eq)]
    struct CapturedDrmFrame {
        width: u32,
        height: u32,
        source_stride: u32,
        format: u32,
        pixels: Vec<u8>,
    }

    #[derive(Default)]
    struct RecordingDrmTransport {
        master_acquisitions: usize,
        frames: Vec<CapturedDrmFrame>,
    }

    impl DrmTransport for RecordingDrmTransport {
        type Error = Infallible;

        fn acquire_master(&mut self) -> Result<(), Self::Error> {
            self.master_acquisitions += 1;
            Ok(())
        }

        fn commit_atomic(&mut self, request: AtomicPresentRequest<'_>) -> Result<(), Self::Error> {
            self.frames.push(CapturedDrmFrame {
                width: request.source.width(),
                height: request.source.height(),
                source_stride: request.source.source_stride(),
                format: request.source.format(),
                pixels: request.source.pixels().to_vec(),
            });
            Ok(())
        }
    }

    fn projection(
        state: CounterState,
        observation_producer_sequence: u64,
        terminal_producer_sequence: u64,
        acknowledged_host_sequence: u64,
    ) -> NormalizedProjection {
        NormalizedProjection {
            ownership: OWNER,
            stage: state.projection_stage(),
            state,
            observation_producer_sequence,
            terminal_producer_sequence,
            acknowledged_host_sequence,
            nodes: vec![
                NormalizedNode {
                    id: COLUMN,
                    parent: None,
                    kind: NodeKind::Column,
                    test_id: Some(EXACT_COUNTER_ROOT_TEST_ID.to_owned()),
                    rect: Rect::new(0.0, 0.0, 320.0, 240.0),
                    style: NormalizedStyle::column(Color::rgb(17, 24, 39)),
                    text: Some(format!("{}Increment", state.count_text())),
                    handler: None,
                },
                NormalizedNode {
                    id: COUNT_WRAPPER,
                    parent: Some(COLUMN),
                    kind: NodeKind::Text,
                    test_id: Some(EXACT_COUNTER_COUNT_TEST_ID.to_owned()),
                    rect: Rect::new(24.0, 24.0, 100.0, 28.0),
                    style: NormalizedStyle::text(Color::rgb(249, 250, 251)),
                    text: Some(state.count_text().to_owned()),
                    handler: None,
                },
                NormalizedNode {
                    id: COUNT_RAW,
                    parent: Some(COUNT_WRAPPER),
                    kind: NodeKind::RawText,
                    test_id: None,
                    rect: Rect::new(26.0, 26.0, 96.0, 24.0),
                    style: NormalizedStyle::raw_text(),
                    text: Some(state.count_text().to_owned()),
                    handler: None,
                },
                NormalizedNode {
                    id: BUTTON,
                    parent: Some(COLUMN),
                    kind: NodeKind::Button,
                    test_id: Some(EXACT_COUNTER_HANDLER_TEST_ID.to_owned()),
                    rect: Rect::new(24.0, 64.0, 120.0, 40.0),
                    style: NormalizedStyle::button(
                        Color::rgb(37, 99, 235),
                        Color::rgb(255, 255, 255),
                    ),
                    text: Some("Increment".to_owned()),
                    handler: Some(HANDLER),
                },
                NormalizedNode {
                    id: LABEL_WRAPPER,
                    parent: Some(BUTTON),
                    kind: NodeKind::Text,
                    test_id: None,
                    rect: Rect::new(34.0, 74.0, 100.0, 20.0),
                    style: NormalizedStyle::label(),
                    text: Some("Increment".to_owned()),
                    handler: None,
                },
                NormalizedNode {
                    id: LABEL_RAW,
                    parent: Some(LABEL_WRAPPER),
                    kind: NodeKind::RawText,
                    test_id: None,
                    rect: Rect::new(36.0, 76.0, 96.0, 16.0),
                    style: NormalizedStyle::raw_text(),
                    text: Some("Increment".to_owned()),
                    handler: None,
                },
            ],
            semantics: vec![
                NormalizedSemanticNode {
                    view_id: COLUMN,
                    parent: None,
                    role: SemanticRole::Group,
                    label: None,
                    actions: vec![],
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: COUNT_WRAPPER,
                    parent: Some(COLUMN),
                    role: SemanticRole::Text,
                    label: Some(state.count_text().to_owned()),
                    actions: vec![],
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: COUNT_RAW,
                    parent: Some(COUNT_WRAPPER),
                    role: SemanticRole::Text,
                    label: Some(state.count_text().to_owned()),
                    actions: vec![],
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: BUTTON,
                    parent: Some(COLUMN),
                    role: SemanticRole::Button,
                    label: Some("Increment".to_owned()),
                    actions: vec![SemanticAction::Activate],
                    handler: Some(HANDLER),
                },
                NormalizedSemanticNode {
                    view_id: LABEL_WRAPPER,
                    parent: Some(BUTTON),
                    role: SemanticRole::Text,
                    label: Some("Increment".to_owned()),
                    actions: vec![],
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: LABEL_RAW,
                    parent: Some(LABEL_WRAPPER),
                    role: SemanticRole::Text,
                    label: Some("Increment".to_owned()),
                    actions: vec![],
                    handler: None,
                },
            ],
        }
    }

    fn initial_frame() -> ReplayFrame {
        ReplayFrame {
            kind: ProtocolFrameKind::FullSnapshot,
            generation: OWNER.generation,
            producer_sequence: 1,
            acknowledged_host_sequence: 0,
            payload_schema: "exact:test/protocol".to_owned(),
            payload: b"full".to_vec(),
        }
    }

    fn update_frame() -> ReplayFrame {
        ReplayFrame {
            kind: ProtocolFrameKind::Incremental,
            generation: OWNER.generation,
            producer_sequence: 4,
            acknowledged_host_sequence: 0,
            payload_schema: "exact:test/protocol".to_owned(),
            payload: b"incremental".to_vec(),
        }
    }

    fn mounted() -> ExactAdapter {
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        let token = adapter
            .stage_initial(
                projection(CounterState::Count0, 2, 3, 0),
                vec![initial_frame()],
            )
            .unwrap();
        assert_eq!(adapter.visible_state(), None);
        adapter.publish(token).unwrap();
        adapter
    }

    fn pointer_down(x: f32, y: f32) -> InputEvent {
        InputEvent::Pointer(PointerEvent {
            x,
            y,
            phase: PointerPhase::Down,
        })
    }

    fn dispatch(intent: &ActionIntent, host_sequence: u64) -> NormalizedActionDispatch {
        NormalizedActionDispatch {
            root_id: EXACT_COUNTER_ROOT_ID.to_owned(),
            generation: OWNER.generation.0,
            test_id: EXACT_COUNTER_HANDLER_TEST_ID.to_owned(),
            handler_id: intent.handler().0,
            handler_projection_ordinal: 1,
            correlation_id: intent.correlation_id().to_owned(),
            host_sequence,
        }
    }

    fn frame_pixel(frame: &Frame, x: u32, y: u32) -> [u8; 4] {
        let offset = ((y * frame.width + x) * 4) as usize;
        frame.pixels[offset..offset + 4].try_into().unwrap()
    }

    fn assert_dispatch_rejected(mutate: fn(&mut NormalizedActionDispatch), expected: AdapterError) {
        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        let mut candidate = dispatch(&intent, 11);
        mutate(&mut candidate);
        assert_eq!(adapter.mark_dispatched(&intent, candidate), Err(expected));
        assert_eq!(adapter.lifecycle(), Lifecycle::Poisoned);
        assert_eq!(adapter.visible_state(), None);
    }

    fn assert_initial_rejected(candidate: NormalizedProjection, expected: AdapterError) {
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(candidate, vec![initial_frame()]),
            Err(expected)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::Poisoned);
        assert_eq!(adapter.readback().surface_count, 0);
        assert_eq!(adapter.readback().semantic_node_count, 0);
    }

    #[test]
    fn pointer_round_trip_is_receipt_gated_and_tears_down_completely() {
        let mut adapter = mounted();
        assert_eq!(adapter.readback().surface_count, 1);
        assert_eq!(adapter.readback().semantic_node_count, 7);
        assert_eq!(
            adapter.replay_usage(),
            ReplayUsage {
                frames: 1,
                bytes: 4
            }
        );

        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        assert_eq!(intent.source(), ActivationSource::Pointer);
        assert_eq!(intent.handler(), HANDLER);
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        let staged = adapter
            .stage_update(
                projection(CounterState::Count1, 5, 5, 11),
                vec![update_frame()],
            )
            .unwrap();
        assert_eq!(
            staged.receipt(),
            &ActionReceipt {
                ownership: OWNER,
                input_sequence: intent.input_sequence(),
                source: ActivationSource::Pointer,
                root_id: EXACT_COUNTER_ROOT_ID.to_owned(),
                generation: OWNER.generation.0,
                test_id: EXACT_COUNTER_HANDLER_TEST_ID.to_owned(),
                handler_id: HANDLER.0,
                handler_projection_ordinal: 1,
                correlation_id: intent.correlation_id().to_owned(),
                host_sequence: 11,
                acknowledged_host_sequence: 11,
                observation_producer_sequence: 5,
                terminal_producer_sequence: 5,
            }
        );
        assert_eq!(adapter.visible_state(), Some(CounterState::Count0));

        adapter.publish(staged.into_token()).unwrap();
        assert_eq!(adapter.visible_state(), Some(CounterState::Count1));
        assert!(adapter
            .visible_semantics()
            .unwrap()
            .dump()
            .contains("Count: 1"));
        assert_eq!(
            adapter.replay_usage(),
            ReplayUsage {
                frames: 2,
                bytes: 15
            }
        );
        assert_eq!(
            adapter
                .replay_frames()
                .iter()
                .map(|frame| frame.producer_sequence)
                .collect::<Vec<_>>(),
            vec![1, 4],
            "protocol-only replay omits the contiguous Observation/Ready sequences 2 and 3"
        );

        let teardown = adapter.teardown().unwrap();
        assert_eq!(teardown.ownership, OWNER);
        assert_eq!(
            teardown.final_readback,
            AdapterReadback {
                lifecycle: Lifecycle::TornDown,
                visible_state: None,
                surface_count: 0,
                semantic_node_count: 0,
                handler_count: 0,
                focused_surface: None,
                focused_semantic_node: None,
                replay: ReplayUsage::default(),
                projection_pending: false,
                action_pending: false,
                poison_reason: None,
            }
        );
        assert_eq!(
            adapter.begin_pointer_activation(pointer_down(30.0, 80.0)),
            Err(AdapterError::WrongLifecycle)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::TornDown);
    }

    #[test]
    fn pointer_miss_is_retryable_and_multiple_receipted_actions_advance() {
        let mut adapter = mounted();
        assert_eq!(
            adapter.begin_pointer_activation(pointer_down(250.0, 200.0)),
            Err(AdapterError::NoActionTarget)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::Active);
        assert_eq!(adapter.visible_state(), Some(CounterState::Count0));
        assert_eq!(adapter.readback().surface_count, 1);

        let first = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&first, dispatch(&first, 11))
            .unwrap();
        let first_stage = adapter
            .stage_update(
                projection(CounterState::Count1, 5, 5, 11),
                vec![update_frame()],
            )
            .unwrap();
        adapter.publish(first_stage.into_token()).unwrap();
        assert_eq!(adapter.visible_state(), Some(CounterState::Count1));

        let second = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&second, dispatch(&second, 12))
            .unwrap();
        let mut second_frame = update_frame();
        second_frame.producer_sequence = 6;
        second_frame.acknowledged_host_sequence = 12;
        let second_stage = adapter
            .stage_update(
                projection(CounterState::new(2), 7, 7, 12),
                vec![second_frame],
            )
            .unwrap();
        assert_eq!(second_stage.receipt().host_sequence, 12);
        adapter.publish(second_stage.into_token()).unwrap();
        assert_eq!(adapter.visible_state(), Some(CounterState::new(2)));
        assert!(adapter
            .visible_semantics()
            .unwrap()
            .dump()
            .contains("Count: 2"));
        assert_eq!(adapter.replay_usage().frames, 3);
    }

    #[test]
    fn exact_counter_pixels_include_terminal_glyphs_and_change_with_state() {
        let mut adapter = mounted();
        let mut backend = HeadlessBackend::new();
        let initial = backend.render(adapter.visible_scene().unwrap(), 320, 240);

        // "Increment" has nine glyphs. Its terminal `t` begins at x=84 with
        // the admitted 16px metrics and must survive the raw-leaf clip.
        assert!((76..92).any(|y| {
            (84..90).any(|x| {
                frame_pixel(&initial, x, y)
                    == [
                        COUNTER_BUTTON_FOREGROUND.r,
                        COUNTER_BUTTON_FOREGROUND.g,
                        COUNTER_BUTTON_FOREGROUND.b,
                        255,
                    ]
            })
        }));

        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        let staged = adapter
            .stage_update(
                projection(CounterState::Count1, 5, 5, 11),
                vec![update_frame()],
            )
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();
        let updated = backend.render(adapter.visible_scene().unwrap(), 320, 240);

        assert_ne!(initial.sha256_hex(), updated.sha256_hex());
        // The state-changing final digit begins at x=110. Both glyphs must be
        // present inside the 96px leaf, and some pixel in that region changes.
        let count_color = [
            COUNTER_TEXT_FOREGROUND.r,
            COUNTER_TEXT_FOREGROUND.g,
            COUNTER_TEXT_FOREGROUND.b,
            255,
        ];
        assert!(
            (26..50).any(|y| { (110..122).any(|x| frame_pixel(&initial, x, y) == count_color) })
        );
        assert!(
            (26..50).any(|y| { (110..122).any(|x| frame_pixel(&updated, x, y) == count_color) })
        );
        assert!((26..50).any(|y| {
            (110..122).any(|x| frame_pixel(&initial, x, y) != frame_pixel(&updated, x, y))
        }));
    }

    #[test]
    fn exact_counter_frames_cross_the_drm_presentation_seam() {
        let mut adapter = mounted();
        let mut backend = HeadlessBackend::new();
        let initial = backend.render(adapter.visible_scene().unwrap(), 320, 240);
        let config = DrmConfig::new(11, 22, 33, 320, 240).unwrap();
        let mut presenter = DrmPresenter::new(config, RecordingDrmTransport::default());

        presenter.present(&initial).unwrap();

        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        let staged = adapter
            .stage_update(
                projection(CounterState::Count1, 5, 5, 11),
                vec![update_frame()],
            )
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();
        let updated = backend.render(adapter.visible_scene().unwrap(), 320, 240);

        presenter.present(&updated).unwrap();

        let transport = presenter.into_transport();
        assert_eq!(transport.master_acquisitions, 1);
        assert_eq!(transport.frames.len(), 2);
        assert!(transport.frames.iter().all(|frame| {
            frame.width == 320
                && frame.height == 240
                && frame.source_stride == 1280
                && frame.format == DRM_FORMAT_XRGB8888
        }));
        assert_eq!(
            &transport.frames[0].pixels[..4],
            &[
                COUNTER_COLUMN_BACKGROUND.b,
                COUNTER_COLUMN_BACKGROUND.g,
                COUNTER_COLUMN_BACKGROUND.r,
                0xff,
            ]
        );
        assert_ne!(transport.frames[0].pixels, transport.frames[1].pixels);
    }

    #[test]
    fn semantic_activate_uses_the_same_issued_handler_in_a_fresh_session() {
        let mut adapter = mounted();
        let intent = adapter
            .begin_semantic_activation(NodeId(u64::from(BUTTON.0)))
            .unwrap();
        assert_eq!(intent.source(), ActivationSource::Semantic);
        assert_eq!(intent.input_sequence(), InputSequence(1));
        assert_eq!(intent.handler(), HANDLER);
        assert_eq!(adapter.readback().focused_surface, Some(OWNER.surface));
        assert_eq!(
            adapter.readback().focused_semantic_node,
            Some(NodeId(u64::from(BUTTON.0)))
        );
    }

    #[test]
    fn full_exact_action_dispatch_identity_is_bound_fail_closed() {
        assert_dispatch_rejected(
            |dispatch| dispatch.root_id = "exact.native.wrong".to_owned(),
            AdapterError::DispatchMismatch,
        );
        assert_dispatch_rejected(
            |dispatch| dispatch.generation += 1,
            AdapterError::DispatchMismatch,
        );
        assert_dispatch_rejected(
            |dispatch| dispatch.test_id = "wrong-handler".to_owned(),
            AdapterError::DispatchMismatch,
        );
        assert_dispatch_rejected(
            |dispatch| dispatch.handler_id += 1,
            AdapterError::DispatchMismatch,
        );
        assert_dispatch_rejected(
            |dispatch| dispatch.handler_projection_ordinal = 0,
            AdapterError::DispatchMismatch,
        );
        assert_dispatch_rejected(
            |dispatch| dispatch.correlation_id.push_str("-wrong"),
            AdapterError::DispatchMismatch,
        );
        assert_dispatch_rejected(
            |dispatch| dispatch.host_sequence = 0,
            AdapterError::InvalidHostSequence,
        );
    }

    #[test]
    fn interactive_projection_ack_is_the_only_receipt_authority() {
        let mut adapter = mounted();
        let intent = adapter
            .begin_semantic_activation(NodeId(u64::from(BUTTON.0)))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        assert_eq!(
            adapter.stage_update(
                projection(CounterState::Count1, 5, 5, 10),
                vec![update_frame()]
            ),
            Err(AdapterError::ReceiptMismatch)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::Poisoned);
        assert_eq!(adapter.visible_state(), None);
    }

    #[test]
    fn wrong_interactive_stage_poisons_and_removes_both_projections() {
        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        let mut wrong = projection(CounterState::Count1, 5, 5, 11);
        wrong.stage = ProjectionStage::Ready;
        assert_eq!(
            adapter.stage_update(wrong, vec![update_frame()]),
            Err(AdapterError::InvalidProtocolHistory)
        );
        let readback = adapter.readback();
        assert_eq!(readback.lifecycle, Lifecycle::Poisoned);
        assert_eq!(readback.surface_count, 0);
        assert_eq!(readback.semantic_node_count, 0);
        assert_eq!(readback.handler_count, 0);
        assert_eq!(readback.replay, ReplayUsage::default());
        assert_eq!(readback.focused_surface, None);
    }

    #[test]
    fn malformed_geometry_or_semantics_never_partially_publishes() {
        let mut invalid_geometry = projection(CounterState::Count0, 2, 3, 0);
        invalid_geometry.nodes[1].rect.x = f32::NAN;
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(invalid_geometry, vec![initial_frame()]),
            Err(AdapterError::InvalidGeometry)
        );
        assert_eq!(adapter.readback().surface_count, 0);
        assert_eq!(adapter.readback().semantic_node_count, 0);

        let mut invalid_semantics = projection(CounterState::Count0, 2, 3, 0);
        invalid_semantics.semantics[2].handler = Some(HandlerId(999));
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(invalid_semantics, vec![initial_frame()]),
            Err(AdapterError::SemanticMismatch)
        );
        assert_eq!(adapter.readback().surface_count, 0);
    }

    #[test]
    fn viewport_framebuffer_budget_fails_before_scene_allocation() {
        assert!(ExactAdapter::new(OWNER, Viewport::new(4096.0, 4096.0)).is_ok());
        assert_eq!(
            ExactAdapter::new(OWNER, Viewport::new(4096.1, 4096.0))
                .err()
                .unwrap(),
            AdapterError::InvalidViewport
        );
        assert_eq!(
            ExactAdapter::new(
                OWNER,
                Viewport::new(MAX_VIEWPORT_EXTENT, MAX_VIEWPORT_EXTENT)
            )
            .err()
            .unwrap(),
            AdapterError::InvalidViewport
        );
    }

    #[test]
    fn wrong_owner_and_duplicate_nodes_fail_closed() {
        let mut wrong_owner = projection(CounterState::Count0, 2, 3, 0);
        wrong_owner.ownership.app = AppOwnerId(99);
        assert_initial_rejected(wrong_owner, AdapterError::WrongOwnership);

        let mut duplicate = projection(CounterState::Count0, 2, 3, 0);
        duplicate.nodes[2].id = duplicate.nodes[1].id;
        assert_initial_rejected(duplicate, AdapterError::InvalidTopology);
    }

    #[test]
    fn raw_text_leaf_cardinality_parentage_and_kind_are_strict() {
        let mut missing_raw = projection(CounterState::Count0, 2, 3, 0);
        missing_raw.nodes.remove(2);
        missing_raw.semantics.remove(2);
        assert_initial_rejected(missing_raw, AdapterError::InvalidTopology);

        let mut extra_raw = projection(CounterState::Count0, 2, 3, 0);
        let mut extra_node = extra_raw.nodes[5].clone();
        extra_node.id = ViewId(16);
        extra_raw.nodes.push(extra_node);
        let mut extra_semantics = extra_raw.semantics[5].clone();
        extra_semantics.view_id = ViewId(16);
        extra_raw.semantics.push(extra_semantics);
        assert_initial_rejected(extra_raw, AdapterError::InvalidTopology);

        let mut reparented_raw = projection(CounterState::Count0, 2, 3, 0);
        reparented_raw.nodes[2].parent = Some(COLUMN);
        assert_initial_rejected(reparented_raw, AdapterError::InvalidTopology);

        let mut wrapper_leaf_confusion = projection(CounterState::Count0, 2, 3, 0);
        wrapper_leaf_confusion.nodes[1].kind = NodeKind::RawText;
        wrapper_leaf_confusion.nodes[2].kind = NodeKind::Text;
        assert_initial_rejected(wrapper_leaf_confusion, AdapterError::InvalidTopology);
    }

    #[test]
    fn exact_counter_test_ids_and_semantic_parents_are_strict() {
        for (node_index, drift) in [
            (0, Some("wrong-root")),
            (1, Some("wrong-count")),
            (2, Some("unexpected-count-leaf")),
            (3, Some("wrong-button")),
            (4, Some("unexpected-label-wrapper")),
            (5, Some("unexpected-raw-leaf")),
        ] {
            let mut candidate = projection(CounterState::Count0, 2, 3, 0);
            candidate.nodes[node_index].test_id = drift.map(str::to_owned);
            assert_initial_rejected(candidate, AdapterError::InvalidTopology);
        }

        let mut missing_required_id = projection(CounterState::Count0, 2, 3, 0);
        missing_required_id.nodes[1].test_id = None;
        assert_initial_rejected(missing_required_id, AdapterError::InvalidTopology);

        let mut semantic_parent_drift = projection(CounterState::Count0, 2, 3, 0);
        semantic_parent_drift.semantics[5].parent = Some(BUTTON);
        assert_initial_rejected(semantic_parent_drift, AdapterError::SemanticMismatch);
    }

    #[test]
    fn replay_count_and_byte_overflow_are_fatal_without_truncation() {
        let many = (1..=65)
            .map(|sequence| ReplayFrame {
                kind: if sequence == 1 {
                    ProtocolFrameKind::FullSnapshot
                } else {
                    ProtocolFrameKind::Incremental
                },
                generation: OWNER.generation,
                producer_sequence: sequence,
                acknowledged_host_sequence: 0,
                payload_schema: "exact:test/protocol".to_owned(),
                payload: vec![0],
            })
            .collect();
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(projection(CounterState::Count0, 66, 67, 0), many),
            Err(AdapterError::ReplayOverflow)
        );
        assert!(adapter.replay_frames().is_empty());

        let too_large = ReplayFrame {
            kind: ProtocolFrameKind::FullSnapshot,
            generation: OWNER.generation,
            producer_sequence: 1,
            acknowledged_host_sequence: 0,
            payload_schema: "exact:test/protocol".to_owned(),
            payload: vec![0; MAX_REPLAY_BYTES + 1],
        };
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(projection(CounterState::Count0, 2, 3, 0), vec![too_large]),
            Err(AdapterError::ReplayOverflow)
        );
        assert!(adapter.replay_frames().is_empty());
    }

    #[test]
    fn full_snapshot_and_exact_watermark_rules_are_strict() {
        let mut wrong_kind = initial_frame();
        wrong_kind.kind = ProtocolFrameKind::Incremental;
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(projection(CounterState::Count0, 2, 3, 0), vec![wrong_kind]),
            Err(AdapterError::InvalidProtocolHistory)
        );

        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        let mut update = update_frame();
        update.producer_sequence = 3;
        assert_eq!(
            adapter.stage_update(projection(CounterState::Count1, 4, 4, 11), vec![update]),
            Err(AdapterError::InvalidProtocolHistory)
        );
        assert_eq!(adapter.readback().surface_count, 0);

        let mut wrong_generation = initial_frame();
        wrong_generation.generation = Generation(99);
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(
                projection(CounterState::Count0, 2, 3, 0),
                vec![wrong_generation]
            ),
            Err(AdapterError::InvalidProtocolHistory)
        );

        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        let mut sequence_gap = update_frame();
        sequence_gap.producer_sequence = 5;
        assert_eq!(
            adapter.stage_update(
                projection(CounterState::Count1, 6, 6, 11),
                vec![sequence_gap]
            ),
            Err(AdapterError::InvalidProtocolHistory)
        );

        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        assert_eq!(
            adapter.stage_update(
                projection(CounterState::Count1, 6, 6, 11),
                vec![update_frame()]
            ),
            Err(AdapterError::InvalidProtocolHistory)
        );

        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        assert_eq!(
            adapter.stage_update(
                projection(CounterState::Count1, 5, 6, 11),
                vec![update_frame()]
            ),
            Err(AdapterError::InvalidProtocolHistory)
        );

        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(
                projection(CounterState::Count0, 2, 4, 0),
                vec![initial_frame()]
            ),
            Err(AdapterError::InvalidProtocolHistory)
        );
    }

    #[test]
    fn stale_intent_and_duplicate_dispatch_are_terminal() {
        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        let mut foreign = intent.clone();
        foreign.ordinal += 1;
        assert_eq!(
            adapter.mark_dispatched(&foreign, dispatch(&foreign, 7)),
            Err(AdapterError::StaleActionIntent)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::Poisoned);

        let mut adapter = mounted();
        let intent = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter
            .mark_dispatched(&intent, dispatch(&intent, 11))
            .unwrap();
        assert_eq!(
            adapter.mark_dispatched(&intent, dispatch(&intent, 12)),
            Err(AdapterError::StaleActionIntent)
        );
        assert_eq!(adapter.readback().surface_count, 0);
    }

    #[test]
    fn stale_stage_token_cannot_publish_candidate_state() {
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        let token = adapter
            .stage_initial(
                projection(CounterState::Count0, 2, 3, 0),
                vec![initial_frame()],
            )
            .unwrap();
        let mut stale = token.clone();
        stale.ordinal += 1;
        assert_eq!(adapter.publish(stale), Err(AdapterError::StaleStageToken));
        assert_eq!(adapter.readback().surface_count, 0);
        assert_eq!(adapter.lifecycle(), Lifecycle::Poisoned);
    }

    #[test]
    fn real_counter_style_allowlist_is_emitted_and_drift_fails_closed() {
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        let token = adapter
            .stage_initial(
                projection(CounterState::Count0, 2, 3, 0),
                vec![initial_frame()],
            )
            .unwrap();
        adapter.publish(token).unwrap();
        let scene = adapter.visible_scene().unwrap();
        assert_eq!(
            &scene.layer(COLUMN_LAYER).unwrap().content,
            &Content::Solid(COUNTER_COLUMN_BACKGROUND)
        );
        assert_eq!(
            &scene.layer(TEXT_LAYER).unwrap().content,
            &Content::StyledGlyphBlocks {
                text: "Count: 0".to_owned(),
                color: COUNTER_TEXT_FOREGROUND,
                font_size: COUNTER_TEXT_FONT_SIZE,
                font_weight: COUNTER_TEXT_FONT_WEIGHT,
                role: TextRole::Text,
            }
        );
        assert_eq!(
            scene.layer(TEXT_LAYER).unwrap().rect,
            Rect::new(26.0, 26.0, 96.0, 24.0),
            "glyph placement comes from the raw count leaf"
        );
        assert_eq!(
            &scene.layer(BUTTON_BACKGROUND_LAYER).unwrap().content,
            &Content::RoundedRect {
                fill: COUNTER_BUTTON_BACKGROUND,
                border: Some(COUNTER_BUTTON_BORDER_COLOR),
                border_width: COUNTER_BUTTON_BORDER_WIDTH,
                radius: COUNTER_BUTTON_RADIUS,
            }
        );
        assert_eq!(
            &scene.layer(BUTTON_LABEL_LAYER).unwrap().content,
            &Content::StyledGlyphBlocks {
                text: "Increment".to_owned(),
                color: COUNTER_BUTTON_FOREGROUND,
                font_size: COUNTER_LABEL_FONT_SIZE,
                font_weight: COUNTER_LABEL_FONT_WEIGHT,
                role: TextRole::Text,
            }
        );
        assert_eq!(
            scene.layer(BUTTON_LABEL_LAYER).unwrap().rect,
            Rect::new(36.0, 76.0, 96.0, 16.0)
        );

        let mut with_border_drift = projection(CounterState::Count0, 2, 3, 0);
        with_border_drift.nodes[3].style.border_width = 2.0;
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_border_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_color_drift = projection(CounterState::Count0, 2, 3, 0);
        with_color_drift.nodes[3].style.border_color = Some(Color::rgb(95, 165, 250));
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_color_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_radius_drift = projection(CounterState::Count0, 2, 3, 0);
        with_radius_drift.nodes[3].style.radius = 7.0;
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_radius_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_size = projection(CounterState::Count0, 2, 3, 0);
        with_size.nodes[1].style.font_size = Some(23.0);
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_size, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_weight = projection(CounterState::Count0, 2, 3, 0);
        with_weight.nodes[1].style.font_weight = Some(600);
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_weight, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_mask_drift = projection(CounterState::Count0, 2, 3, 0);
        with_mask_drift.nodes[0].style.style_mask_lo ^= 1 << 14;
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_mask_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_high_mask_drift = projection(CounterState::Count0, 2, 3, 0);
        with_high_mask_drift.nodes[0].style.style_mask_hi ^= 1 << 8;
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_high_mask_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_dimension_drift = projection(CounterState::Count0, 2, 3, 0);
        with_dimension_drift.nodes[0].style.width = Some(NormalizedDimension::Percent(99.0));
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_dimension_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_padding_drift = projection(CounterState::Count0, 2, 3, 0);
        with_padding_drift.nodes[3].style.padding.top = Some(NormalizedDimension::Points(11.0));
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_padding_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_gap_drift = projection(CounterState::Count0, 2, 3, 0);
        with_gap_drift.nodes[0].style.row_gap = Some(15.0);
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_gap_drift, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_label_mask = projection(CounterState::Count0, 2, 3, 0);
        with_label_mask.nodes[4].style.style_mask_lo |= 1 << 59;
        let mut adapter = ExactAdapter::new(OWNER, VIEWPORT).unwrap();
        assert_eq!(
            adapter.stage_initial(with_label_mask, vec![initial_frame()]),
            Err(AdapterError::InvalidStyle)
        );

        let mut with_raw_mask = projection(CounterState::Count0, 2, 3, 0);
        with_raw_mask.nodes[5].style.style_mask_lo = COUNTER_BASE_STYLE_MASK_LO;
        assert_initial_rejected(with_raw_mask, AdapterError::InvalidStyle);
    }

    #[test]
    fn canonical_wrapper_base_style_values_are_explicit_and_strict() {
        let expected = projection(CounterState::Count0, 2, 3, 0);
        for index in [0, 1, 3, 4] {
            let style = expected.nodes[index].style;
            assert_eq!(
                style.style_mask_lo & COUNTER_BASE_STYLE_MASK_LO,
                COUNTER_BASE_STYLE_MASK_LO
            );
            assert_eq!(
                style.style_mask_hi & COUNTER_BASE_STYLE_MASK_HI,
                COUNTER_BASE_STYLE_MASK_HI
            );
            assert_eq!(style.flex_direction, Some(NormalizedFlexDirection::Column));
            assert_eq!(style.flex_shrink, Some(0.0));
            assert_eq!(style.direction, Some(NormalizedDirection::Ltr));
            assert_eq!(
                style.writing_mode,
                Some(NormalizedWritingMode::HorizontalTb)
            );
        }
        for index in [2, 5] {
            assert_eq!(expected.nodes[index].style, NormalizedStyle::raw_text());
        }

        let mut flex_direction = projection(CounterState::Count0, 2, 3, 0);
        flex_direction.nodes[4].style.flex_direction = Some(NormalizedFlexDirection::Row);
        assert_initial_rejected(flex_direction, AdapterError::InvalidStyle);

        let mut flex_shrink = projection(CounterState::Count0, 2, 3, 0);
        flex_shrink.nodes[4].style.flex_shrink = Some(1.0);
        assert_initial_rejected(flex_shrink, AdapterError::InvalidStyle);

        let mut direction = projection(CounterState::Count0, 2, 3, 0);
        direction.nodes[4].style.direction = Some(NormalizedDirection::Rtl);
        assert_initial_rejected(direction, AdapterError::InvalidStyle);

        let mut writing_mode = projection(CounterState::Count0, 2, 3, 0);
        writing_mode.nodes[4].style.writing_mode = Some(NormalizedWritingMode::VerticalRl);
        assert_initial_rejected(writing_mode, AdapterError::InvalidStyle);
    }

    #[test]
    fn explicit_visible_failure_removes_every_owner_scoped_state() {
        let mut adapter = mounted();
        let _ = adapter
            .begin_pointer_activation(pointer_down(30.0, 80.0))
            .unwrap();
        adapter.fail_visible("exact-acceptance-failed");
        assert_eq!(
            adapter.readback(),
            AdapterReadback {
                lifecycle: Lifecycle::Poisoned,
                visible_state: None,
                surface_count: 0,
                semantic_node_count: 0,
                handler_count: 0,
                focused_surface: None,
                focused_semantic_node: None,
                replay: ReplayUsage::default(),
                projection_pending: false,
                action_pending: false,
                poison_reason: Some("exact-acceptance-failed"),
            }
        );
    }
}
