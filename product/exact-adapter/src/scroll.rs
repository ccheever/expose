//! Exact-produced direct-manipulation scroll projection.
//!
//! This is additive to the pinned counter adapter. Exact supplies the final
//! kernel-layout rectangles and authenticated interaction projections; Expose
//! routes pointer input, validates the closed shape, and publishes pixels.

use std::collections::BTreeSet;

use expose_input::{InputEvent, InputRouter, InputSequence, PointerPhase};
use expose_scene::{Color, Content, LayerId, Op, Rect, Scene, SurfaceId, TextRole, Transaction};
use expose_semantics::{Node as ExposeNode, NodeId, Role as ExposeRole, SemanticsTree};

use super::{
    count_semantic_nodes, validate_identity, validate_rect, validate_viewport, ActionReceipt,
    ActivationSource, AdapterError, HandlerId, Lifecycle, NormalizedActionDispatch,
    NormalizedSemanticNode, Ownership, ProjectionStage, ProtocolFrameKind, ReplayFrame,
    ReplayUsage, SemanticRole, ViewId, Viewport, MAX_REPLAY_BYTES, MAX_SCROLL_REPLAY_FRAMES,
    MAX_TEXT_BYTES, MAX_VIEWPORT_EXTENT,
};

pub const EXACT_SCROLL_ROOT_ID: &str = "exact.native.direct-scroll";
pub const EXACT_SCROLL_ROOT_TEST_ID: &str = "rust-direct-scroll-root";
pub const EXACT_SCROLL_HANDLER_TEST_ID: &str = "rust-direct-scroll-drag";
pub const EXACT_SCROLL_REGION_TEST_ID: &str = EXACT_SCROLL_HANDLER_TEST_ID;
/// Rung 6 needs multi-viewport scroll range for honest coast/bound behavior.
/// 40 items x 44 px (36 row + 8 gap) in the 320x240 logical viewport gives
/// ~8.5 screens of travel. The producer (Exact `direct_scroll.rs`, pin
/// `24c65ab5b6` lineage) owns these constants; this side mirrors them
/// bit-exactly.
/// @ref LLP 0157#6-fling-physics — longer content list.
pub const SCROLL_ITEM_COUNT: usize = 40;
// The offset function is producer-owned: the Exact direct-scroll component
// computes `offset + y - previous_y` in f64 and clamps to [MIN, MAX]. The
// adapter MIRRORS that arithmetic bit-exactly (same type, same operation
// order) so acceptance can require exact equality instead of a tolerance.
// The image-188 attended failure was an f32/f64 evaluation divergence at
// fractional 1/3-pixel coordinates; the drag-parity self-check in the host
// gate enforces this cross-repo agreement from now on.
// @ref LLP 0157#5-direct-manipulation-scroll — one offset source of truth.
// Range anchors the list top at offset 0 (row 0 at padding-top 16) and the
// list bottom at offset MIN: 16 + MIN + 39*44 + 36 = 224 (viewport bottom
// inset), so MIN = 172 - 39*44 = -1544. Offsets move rows DOWN; dragging a
// finger up drives the offset toward MIN and reveals later items.
pub const SCROLL_INITIAL_OFFSET: f64 = 0.0;
pub const SCROLL_MIN_OFFSET: f64 = -1544.0;
pub const SCROLL_MAX_OFFSET: f64 = 0.0;

const SCROLL_CONTENT_X: f32 = 16.0;
const SCROLL_CONTENT_Y: f32 = 16.0;
const SCROLL_ROW_HEIGHT: f32 = 36.0;
const SCROLL_ROW_GAP: f32 = 8.0;
const SCROLL_TEXT_INSET_X: f32 = 8.0;
const SCROLL_TEXT_INSET_Y: f32 = 8.0;
const SCROLL_TEXT_HEIGHT: f32 = 20.0;
const SCROLL_BACKGROUND: Color = Color::rgb(17, 24, 39);
const SCROLL_ROW_BACKGROUND: Color = Color::rgb(31, 41, 55);
const SCROLL_TEXT_COLOR: Color = Color::rgb(249, 250, 251);
const SCROLL_BACKGROUND_LAYER: LayerId = LayerId(10_000);
const WINDOW_NODE_NAMESPACE: u64 = 1 << 63;

#[derive(Clone, Debug, PartialEq)]
pub struct ScrollItemProjection {
    pub row_view: ViewId,
    pub text_view: ViewId,
    pub label: String,
    /// Exact-kernel-produced row geometry in surface-local coordinates.
    pub row_rect: Rect,
    /// Exact-kernel-produced raw-text geometry.
    pub text_rect: Rect,
}

#[derive(Clone, Debug, PartialEq)]
pub struct NormalizedScrollProjection {
    pub ownership: Ownership,
    pub stage: ProjectionStage,
    /// Raw `paddingTop` from the Exact semantics — the wire form of the
    /// producer's `16.0 + offset` in f64, carried unmodified so acceptance
    /// can compare bit-exactly in the domain the producer serialized.
    pub padding_top: f64,
    pub observation_producer_sequence: u64,
    pub terminal_producer_sequence: u64,
    pub acknowledged_host_sequence: u64,
    pub root_view: ViewId,
    pub region_view: ViewId,
    pub region_rect: Rect,
    pub handler: HandlerId,
    pub items: Vec<ScrollItemProjection>,
    pub semantics: Vec<NormalizedSemanticNode>,
}

/// Exact-free pointer payload for one authenticated drag action.
#[derive(Clone, Debug, PartialEq)]
pub struct ScrollActionIntent {
    ownership: Ownership,
    input_sequence: InputSequence,
    handler: HandlerId,
    phase: PointerPhase,
    local_y: f32,
    ordinal: u64,
    correlation_id: String,
}

impl ScrollActionIntent {
    pub const fn ownership(&self) -> Ownership {
        self.ownership
    }

    pub const fn input_sequence(&self) -> InputSequence {
        self.input_sequence
    }

    pub const fn handler(&self) -> HandlerId {
        self.handler
    }

    pub const fn phase(&self) -> PointerPhase {
        self.phase
    }

    pub const fn local_y(&self) -> f32 {
        self.local_y
    }

    pub fn correlation_id(&self) -> &str {
        &self.correlation_id
    }
}

#[derive(Clone, Eq, PartialEq)]
pub struct ScrollStageToken {
    ownership: Ownership,
    ordinal: u64,
    terminal_producer_sequence: u64,
}

impl std::fmt::Debug for ScrollStageToken {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter
            .debug_struct("ScrollStageToken")
            .field("ordinal", &self.ordinal)
            .field(
                "terminal_producer_sequence",
                &self.terminal_producer_sequence,
            )
            .finish_non_exhaustive()
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct ScrollUpdateStage {
    token: ScrollStageToken,
    receipt: ActionReceipt,
}

impl ScrollUpdateStage {
    pub fn token(&self) -> ScrollStageToken {
        self.token.clone()
    }

    pub const fn receipt(&self) -> &ActionReceipt {
        &self.receipt
    }

    pub fn into_token(self) -> ScrollStageToken {
        self.token
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct ScrollAdapterReadback {
    pub lifecycle: Lifecycle,
    pub visible_offset: Option<f64>,
    pub dragging: bool,
    pub surface_count: usize,
    pub semantic_node_count: usize,
    pub focused_surface: Option<SurfaceId>,
    pub replay: ReplayUsage,
    pub projection_pending: bool,
    pub action_pending: bool,
    pub poison_reason: Option<&'static str>,
}

#[derive(Clone, Debug)]
struct VisibleScrollProjection {
    scene: Scene,
    semantics: SemanticsTree,
    offset: f64,
    padding_top: f64,
    observation_producer_sequence: u64,
    terminal_producer_sequence: u64,
    acknowledged_host_sequence: u64,
    region_rect: Rect,
    handler: HandlerId,
}

#[derive(Clone, Copy, Debug)]
struct DragState {
    last_y: f64,
    offset: f64,
}

#[derive(Clone, Debug)]
struct InFlightScrollAction {
    intent: ScrollActionIntent,
    dispatch: Option<NormalizedActionDispatch>,
}

#[derive(Clone, Debug)]
struct PendingScrollPublication {
    token: ScrollStageToken,
    visible: VisibleScrollProjection,
    replay: Vec<ReplayFrame>,
    receipt: Option<ActionReceipt>,
    interaction: Option<(PointerPhase, f64)>,
}

/// Fail-closed adapter for one Exact-produced scroll root.
///
/// @ref LLP 0157#5-direct-manipulation-scroll — every Down/Moved/Up is bound
/// to a routed sequence and an authenticated Exact observation; only Moved is
/// permitted to change the producer-owned offset.
pub struct ScrollAdapter {
    ownership: Ownership,
    viewport: Viewport,
    lifecycle: Lifecycle,
    visible: Option<VisibleScrollProjection>,
    pending: Option<PendingScrollPublication>,
    replay: Vec<ReplayFrame>,
    action: Option<InFlightScrollAction>,
    drag: Option<DragState>,
    next_stage_ordinal: u64,
    next_action_ordinal: u64,
    router: InputRouter,
    poison_reason: Option<&'static str>,
}

impl ScrollAdapter {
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
            drag: None,
            next_stage_ordinal: 1,
            next_action_ordinal: 1,
            router: InputRouter::new(),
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

    /// Inspect the exact staged scene for DRM composition before publication.
    /// The stage token remains required for the later atomic visibility edge.
    pub fn staged_scene(&self, token: &ScrollStageToken) -> Option<&Scene> {
        self.pending
            .as_ref()
            .filter(|pending| pending.token == *token && token.ownership == self.ownership)
            .map(|pending| &pending.visible.scene)
    }

    pub fn visible_semantics(&self) -> Option<&SemanticsTree> {
        self.visible.as_ref().map(|visible| &visible.semantics)
    }

    pub fn visible_offset(&self) -> Option<f64> {
        self.visible.as_ref().map(|visible| visible.offset)
    }

    pub fn is_dragging(&self) -> bool {
        self.drag.is_some()
    }

    pub fn replay_frames(&self) -> &[ReplayFrame] {
        &self.replay
    }

    pub fn stage_initial(
        &mut self,
        projection: NormalizedScrollProjection,
        frames: Vec<ReplayFrame>,
    ) -> Result<ScrollStageToken, AdapterError> {
        if self.lifecycle != Lifecycle::AwaitingInitial {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if self.pending.is_some() {
            return self.reject(AdapterError::ProjectionPending);
        }
        let replay = match validate_scroll_replay(&[], frames, true, false, 0, &projection) {
            Ok(replay) => replay,
            Err(error) => return self.reject(error),
        };
        if projection.stage != ProjectionStage::Ready
            || projection.padding_top != 16.0 + SCROLL_INITIAL_OFFSET
        {
            return self.reject(AdapterError::InvalidProtocolHistory);
        }
        let visible = match validate_and_build(
            self.ownership,
            self.ownership.surface,
            self.viewport,
            projection,
            SCROLL_INITIAL_OFFSET,
        ) {
            Ok(visible) => visible,
            Err(error) => return self.reject(error),
        };
        let token = match self.mint_stage_token(visible.terminal_producer_sequence) {
            Ok(token) => token,
            Err(error) => return self.reject(error),
        };
        self.pending = Some(PendingScrollPublication {
            token: token.clone(),
            visible,
            replay,
            receipt: None,
            interaction: None,
        });
        Ok(token)
    }

    pub fn begin_pointer_event(
        &mut self,
        event: InputEvent,
    ) -> Result<ScrollActionIntent, AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if self.pending.is_some() || self.action.is_some() {
            return self.reject(AdapterError::ActionAlreadyPending);
        }
        let visible = self
            .visible
            .as_ref()
            .expect("active scroll lifecycle has visible state");
        let routed = match self.router.route(&visible.scene, event) {
            Some(routed) => routed,
            None => return Err(AdapterError::NoActionTarget),
        };
        let pointer = match routed.event {
            InputEvent::Pointer(pointer) => pointer,
            _ => return Err(AdapterError::UnsupportedInput),
        };
        if routed.surface != self.ownership.surface {
            return Err(AdapterError::NoActionTarget);
        }
        match pointer.phase {
            PointerPhase::Down => {
                if self.drag.is_some() || !rect_contains(visible.region_rect, pointer.x, pointer.y)
                {
                    return Err(AdapterError::NoActionTarget);
                }
            }
            PointerPhase::Moved | PointerPhase::Up if self.drag.is_none() => {
                return Err(AdapterError::UnsupportedInput)
            }
            PointerPhase::Moved | PointerPhase::Up => {}
        }
        let ordinal = self.next_action_ordinal;
        let correlation_id =
            scroll_correlation_id(self.ownership, routed.sequence, visible.handler, ordinal);
        let intent = ScrollActionIntent {
            ownership: self.ownership,
            input_sequence: routed.sequence,
            handler: visible.handler,
            phase: pointer.phase,
            local_y: pointer.y,
            ordinal,
            correlation_id,
        };
        self.next_action_ordinal = match self.next_action_ordinal.checked_add(1) {
            Some(next) => next,
            None => return self.reject(AdapterError::InvalidIdentity),
        };
        self.action = Some(InFlightScrollAction {
            intent: intent.clone(),
            dispatch: None,
        });
        Ok(intent)
    }

    pub fn mark_dispatched(
        &mut self,
        intent: &ScrollActionIntent,
        dispatch: NormalizedActionDispatch,
    ) -> Result<(), AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        let matches = self
            .action
            .as_ref()
            .is_some_and(|action| action.intent == *intent && action.dispatch.is_none());
        if !matches {
            return self.reject(AdapterError::StaleActionIntent);
        }
        if dispatch.host_sequence == 0 {
            return self.reject(AdapterError::InvalidHostSequence);
        }
        if self
            .visible
            .as_ref()
            .is_some_and(|visible| dispatch.host_sequence <= visible.acknowledged_host_sequence)
        {
            return self.reject(AdapterError::InvalidHostSequence);
        }
        if dispatch.root_id != EXACT_SCROLL_ROOT_ID
            || dispatch.generation != self.ownership.generation.0
            || dispatch.test_id != EXACT_SCROLL_HANDLER_TEST_ID
            || dispatch.handler_id != intent.handler.0
            || dispatch.handler_projection_ordinal == 0
            || dispatch.correlation_id != intent.correlation_id
        {
            return self.reject(AdapterError::DispatchMismatch);
        }
        self.action
            .as_mut()
            .expect("matched scroll action")
            .dispatch = Some(dispatch);
        Ok(())
    }

    pub fn stage_update(
        &mut self,
        projection: NormalizedScrollProjection,
        frames: Vec<ReplayFrame>,
    ) -> Result<ScrollUpdateStage, AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if self.pending.is_some() {
            return self.reject(AdapterError::ProjectionPending);
        }
        let (intent, dispatch) = match self.action.as_ref() {
            Some(action) => match action.dispatch.as_ref() {
                Some(dispatch) => (action.intent.clone(), dispatch.clone()),
                None => return self.reject(AdapterError::UpdateWithoutDispatchedAction),
            },
            None => return self.reject(AdapterError::UpdateWithoutDispatchedAction),
        };
        let accepted = self
            .visible
            .as_ref()
            .expect("active scroll lifecycle has visible state");
        let expected_offset = match intent.phase {
            PointerPhase::Down => {
                if self.drag.is_some() {
                    return self.reject(AdapterError::UnsupportedInput);
                }
                accepted.offset
            }
            PointerPhase::Moved => match self.drag {
                // Textually the producer's `offset + y - previous_y`: f64,
                // left-associative, then clamp. Do not reorder or retype.
                Some(drag) => (drag.offset + f64::from(intent.local_y) - drag.last_y)
                    .clamp(SCROLL_MIN_OFFSET, SCROLL_MAX_OFFSET),
                None => return self.reject(AdapterError::UnsupportedInput),
            },
            PointerPhase::Up => match self.drag {
                Some(_) => accepted.offset,
                None => return self.reject(AdapterError::UnsupportedInput),
            },
        };
        if projection.stage != ProjectionStage::Interactive
            || projection.padding_top != 16.0 + expected_offset
        {
            return self.reject(AdapterError::InvalidProtocolHistory);
        }
        let replay = match validate_scroll_replay(
            &self.replay,
            frames,
            false,
            intent.phase == PointerPhase::Moved && expected_offset != accepted.offset,
            accepted.terminal_producer_sequence,
            &projection,
        ) {
            Ok(replay) => replay,
            Err(error) => return self.reject(error),
        };
        let visible = match validate_and_build(
            self.ownership,
            self.ownership.surface,
            self.viewport,
            projection,
            expected_offset,
        ) {
            Ok(visible) => visible,
            Err(error) => return self.reject(error),
        };
        if visible.terminal_producer_sequence <= accepted.terminal_producer_sequence {
            return self.reject(AdapterError::InvalidProtocolHistory);
        }
        let receipt = match scroll_receipt(
            self.ownership,
            &intent,
            &dispatch,
            accepted.terminal_producer_sequence,
            &visible,
        ) {
            Ok(receipt) => receipt,
            Err(error) => return self.reject(error),
        };
        let token = match self.mint_stage_token(visible.terminal_producer_sequence) {
            Ok(token) => token,
            Err(error) => return self.reject(error),
        };
        self.pending = Some(PendingScrollPublication {
            token: token.clone(),
            visible,
            replay,
            receipt: Some(receipt.clone()),
            interaction: Some((intent.phase, f64::from(intent.local_y))),
        });
        Ok(ScrollUpdateStage { token, receipt })
    }

    pub fn publish(&mut self, token: ScrollStageToken) -> Result<(), AdapterError> {
        let matches = self
            .pending
            .as_ref()
            .is_some_and(|pending| pending.token == token)
            && token.ownership == self.ownership;
        if !matches {
            return self.reject(AdapterError::StaleStageToken);
        }
        let pending = self.pending.take().expect("matched scroll publication");
        if pending.interaction.is_some() && pending.receipt.is_none() {
            self.pending = Some(pending);
            return self.reject(AdapterError::PublicationNotReady);
        }
        let offset = pending.visible.offset;
        match pending.interaction {
            None => {}
            Some((PointerPhase::Down | PointerPhase::Moved, y)) => {
                self.drag = Some(DragState { last_y: y, offset });
            }
            Some((PointerPhase::Up, _)) => self.drag = None,
        }
        self.visible = Some(pending.visible);
        self.replay = pending.replay;
        self.lifecycle = Lifecycle::Active;
        if pending.interaction.is_some() {
            self.action = None;
        }
        Ok(())
    }

    /// Cancel host pointer capture only after the external producer has shut
    /// down. This does not manufacture an Exact Up action.
    pub fn cancel_drag_after_external_shutdown(&mut self) -> Result<(), AdapterError> {
        if self.lifecycle != Lifecycle::Active || self.pending.is_some() || self.action.is_some() {
            return self.reject(AdapterError::TeardownBlocked);
        }
        self.drag = None;
        Ok(())
    }

    pub fn teardown(&mut self) -> Result<(), AdapterError> {
        if self.lifecycle != Lifecycle::Active {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if self.pending.is_some() || self.action.is_some() || self.drag.is_some() {
            return self.reject(AdapterError::TeardownBlocked);
        }
        self.visible = None;
        self.replay.clear();
        self.router.set_focus(None);
        self.lifecycle = Lifecycle::TornDown;
        Ok(())
    }

    pub fn readback(&self) -> ScrollAdapterReadback {
        ScrollAdapterReadback {
            lifecycle: self.lifecycle,
            visible_offset: self.visible_offset(),
            dragging: self.drag.is_some(),
            surface_count: self
                .visible
                .as_ref()
                .map_or(0, |visible| visible.scene.surfaces().len()),
            semantic_node_count: self
                .visible
                .as_ref()
                .map_or(0, |visible| count_semantic_nodes(visible.semantics.root())),
            focused_surface: self.router.focused_surface(),
            replay: replay_usage(&self.replay),
            projection_pending: self.pending.is_some(),
            action_pending: self.action.is_some(),
            poison_reason: self.poison_reason,
        }
    }

    fn mint_stage_token(
        &mut self,
        terminal_producer_sequence: u64,
    ) -> Result<ScrollStageToken, AdapterError> {
        let token = ScrollStageToken {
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
        self.drag = None;
        self.router.set_focus(None);
        self.lifecycle = Lifecycle::Poisoned;
        self.poison_reason = Some(reason);
    }
}

fn validate_and_build(
    ownership: Ownership,
    surface: SurfaceId,
    viewport: Viewport,
    projection: NormalizedScrollProjection,
    state_offset: f64,
) -> Result<VisibleScrollProjection, AdapterError> {
    if projection.ownership != ownership {
        return Err(AdapterError::WrongOwnership);
    }
    if projection.root_view.0 == 0
        || projection.region_view.0 == 0
        || projection.root_view == projection.region_view
        || projection.handler.0 == 0
        || !projection.padding_top.is_finite()
        || !((16.0 + SCROLL_MIN_OFFSET)..=(16.0 + SCROLL_MAX_OFFSET))
            .contains(&projection.padding_top)
    {
        return Err(AdapterError::InvalidIdentity);
    }
    validate_rect(projection.region_rect, viewport)?;
    if projection.region_rect != Rect::new(0.0, 0.0, viewport.width, viewport.height)
        || projection.items.len() != SCROLL_ITEM_COUNT
    {
        return Err(AdapterError::InvalidTopology);
    }

    let mut ids = BTreeSet::from([projection.root_view, projection.region_view]);
    for (index, item) in projection.items.iter().enumerate() {
        if item.row_view.0 == 0
            || item.text_view.0 == 0
            || item.row_view == item.text_view
            || !ids.insert(item.row_view)
            || !ids.insert(item.text_view)
            || item.label != format!("Item {}", index + 1)
            || item.label.len() > MAX_TEXT_BYTES
        {
            return Err(AdapterError::InvalidTopology);
        }
        validate_scroll_content_rect(item.row_rect)?;
        validate_scroll_content_rect(item.text_rect)?;
        // Unrounded absolute layout, exactly as the producer computes it before
        // taffy's pixel rounding. paddingTop IS content_y + offset on the wire.
        let row_abs_x = SCROLL_CONTENT_X;
        let row_abs_y =
            projection.padding_top as f32 + index as f32 * (SCROLL_ROW_HEIGHT + SCROLL_ROW_GAP);
        let row_abs_w = viewport.width - SCROLL_CONTENT_X * 2.0;
        let expected_row = rounded_edge_rect(row_abs_x, row_abs_y, row_abs_w, SCROLL_ROW_HEIGHT);
        // Text is a child of the row at the row's inset; taffy rounds its own
        // absolute edges, so round from the UNROUNDED row origin, not the
        // rounded one.
        let expected_text = rounded_edge_rect(
            row_abs_x + SCROLL_TEXT_INSET_X,
            row_abs_y + SCROLL_TEXT_INSET_Y,
            row_abs_w - SCROLL_TEXT_INSET_X * 2.0,
            SCROLL_TEXT_HEIGHT,
        );
        if item.row_rect != expected_row || item.text_rect != expected_text {
            return Err(AdapterError::InvalidGeometry);
        }
    }
    validate_scroll_semantics(&projection)?;

    let mut transaction = Transaction::new()
        .push(Op::CreateSurface {
            surface,
            rect: Rect::new(0.0, 0.0, viewport.width, viewport.height),
        })
        .push(Op::CreateLayer {
            surface,
            layer: SCROLL_BACKGROUND_LAYER,
            rect: projection.region_rect,
            content: Content::Solid(SCROLL_BACKGROUND),
        });
    for (index, item) in projection.items.iter().enumerate() {
        let row_layer = LayerId(10_001 + index as u64 * 2);
        let text_layer = LayerId(row_layer.0 + 1);
        transaction = transaction
            .push(Op::CreateLayer {
                surface,
                layer: row_layer,
                rect: item.row_rect,
                content: Content::RoundedRect {
                    fill: SCROLL_ROW_BACKGROUND,
                    border: None,
                    border_width: 0.0,
                    radius: 6.0,
                },
            })
            .push(Op::SetClip {
                layer: row_layer,
                clip: Some(projection.region_rect),
            })
            .push(Op::CreateLayer {
                surface,
                layer: text_layer,
                rect: item.text_rect,
                content: Content::StyledGlyphBlocks {
                    text: item.label.clone(),
                    color: SCROLL_TEXT_COLOR,
                    font_size: 16.0,
                    font_weight: 400,
                    role: TextRole::Text,
                },
            })
            .push(Op::SetClip {
                layer: text_layer,
                clip: Some(projection.region_rect),
            });
    }
    let mut scene = Scene::new();
    scene.apply(&transaction)?;

    let mut region = ExposeNode::new(
        NodeId(u64::from(projection.region_view.0)),
        ExposeRole::Group,
    )
    .label("Direct manipulation list");
    for item in &projection.items {
        region = region.child(
            ExposeNode::new(NodeId(u64::from(item.row_view.0)), ExposeRole::Group).child(
                ExposeNode::new(NodeId(u64::from(item.text_view.0)), ExposeRole::Text)
                    .label(&item.label),
            ),
        );
    }
    let semantics = SemanticsTree::new(
        ExposeNode::new(
            NodeId(WINDOW_NODE_NAMESPACE | surface.0),
            ExposeRole::Window,
        )
        .label("Exact Native direct scroll")
        .child(
            ExposeNode::new(NodeId(u64::from(projection.root_view.0)), ExposeRole::Group)
                .child(region),
        ),
    );
    Ok(VisibleScrollProjection {
        scene,
        semantics,
        offset: state_offset,
        padding_top: projection.padding_top,
        observation_producer_sequence: projection.observation_producer_sequence,
        terminal_producer_sequence: projection.terminal_producer_sequence,
        acknowledged_host_sequence: projection.acknowledged_host_sequence,
        region_rect: projection.region_rect,
        handler: projection.handler,
    })
}

/// Scroll children may extend beyond the viewport, but their Exact-produced
/// geometry remains finite and bounded before clipping reaches presentation.
/// Taffy rounds every laid-out box to whole device pixels: each absolute edge
/// is rounded to nearest, and extent is the difference of rounded edges so
/// adjacent boxes never gap. The producer's kernel lays the list out this way,
/// so the adapter MUST reconstruct expected geometry through the same rule —
/// a raw fractional reconstruction only coincided while the offset was an
/// integer, and diverged (invalid-geometry) the first time a finger delta
/// produced a fractional offset. This is the one geometry source of truth both
/// sides share.
/// @ref LLP 0157#5-direct-manipulation-scroll — geometry rounds to pixels.
fn rounded_edge_rect(x: f32, y: f32, w: f32, h: f32) -> Rect {
    let left = x.round();
    let top = y.round();
    Rect::new(left, top, (x + w).round() - left, (y + h).round() - top)
}

fn validate_scroll_content_rect(rect: Rect) -> Result<(), AdapterError> {
    if !rect.x.is_finite()
        || !rect.y.is_finite()
        || !rect.w.is_finite()
        || !rect.h.is_finite()
        || rect.w <= 0.0
        || rect.h <= 0.0
        || rect.x.abs() > MAX_VIEWPORT_EXTENT
        || rect.y.abs() > MAX_VIEWPORT_EXTENT
        || rect.w > MAX_VIEWPORT_EXTENT
        || rect.h > MAX_VIEWPORT_EXTENT
        || !(rect.x + rect.w).is_finite()
        || !(rect.y + rect.h).is_finite()
    {
        return Err(AdapterError::InvalidGeometry);
    }
    Ok(())
}

fn validate_scroll_semantics(projection: &NormalizedScrollProjection) -> Result<(), AdapterError> {
    if projection.semantics.len() != SCROLL_ITEM_COUNT * 2 + 2 {
        return Err(AdapterError::SemanticMismatch);
    }
    let root = projection
        .semantics
        .iter()
        .find(|node| node.view_id == projection.root_view)
        .ok_or(AdapterError::SemanticMismatch)?;
    let region = projection
        .semantics
        .iter()
        .find(|node| node.view_id == projection.region_view)
        .ok_or(AdapterError::SemanticMismatch)?;
    if root.parent.is_some()
        || root.role != SemanticRole::Group
        || root.handler.is_some()
        || region.parent != Some(root.view_id)
        || region.role != SemanticRole::Group
        || region.handler != Some(projection.handler)
    {
        return Err(AdapterError::SemanticMismatch);
    }
    let mut ids = BTreeSet::new();
    for semantic in &projection.semantics {
        if !ids.insert(semantic.view_id) || !semantic.actions.is_empty() {
            return Err(AdapterError::SemanticMismatch);
        }
    }
    for item in &projection.items {
        let row = projection
            .semantics
            .iter()
            .find(|node| node.view_id == item.row_view)
            .ok_or(AdapterError::SemanticMismatch)?;
        let text = projection
            .semantics
            .iter()
            .find(|node| node.view_id == item.text_view)
            .ok_or(AdapterError::SemanticMismatch)?;
        if row.parent != Some(region.view_id)
            || row.role != SemanticRole::Group
            || row.label.is_some()
            || row.handler.is_some()
            || text.parent != Some(row.view_id)
            || text.role != SemanticRole::Text
            || text.label.as_deref() != Some(item.label.as_str())
            || text.handler.is_some()
        {
            return Err(AdapterError::SemanticMismatch);
        }
    }
    Ok(())
}

#[allow(clippy::too_many_arguments)]
fn validate_scroll_replay(
    accepted: &[ReplayFrame],
    candidate: Vec<ReplayFrame>,
    initial: bool,
    requires_protocol_update: bool,
    accepted_terminal_sequence: u64,
    projection: &NormalizedScrollProjection,
) -> Result<Vec<ReplayFrame>, AdapterError> {
    let terminal_sequence_is_valid = if initial {
        projection.terminal_producer_sequence == projection.observation_producer_sequence
            || projection.observation_producer_sequence.checked_add(1)
                == Some(projection.terminal_producer_sequence)
    } else {
        projection.terminal_producer_sequence == projection.observation_producer_sequence
    };
    if initial != accepted.is_empty()
        || projection.observation_producer_sequence == 0
        || !terminal_sequence_is_valid
        || (initial && accepted_terminal_sequence != 0)
        || (!initial && accepted_terminal_sequence == 0)
        || (requires_protocol_update && candidate.is_empty())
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

    let mut previous_sequence = accepted_terminal_sequence;
    let mut previous_ack = accepted
        .last()
        .map_or(0, |frame| frame.acknowledged_host_sequence);
    let mut usage = replay_usage(accepted);
    for frame in &candidate {
        previous_sequence = previous_sequence
            .checked_add(1)
            .ok_or(AdapterError::InvalidProtocolHistory)?;
        if frame.generation != projection.ownership.generation
            || frame.producer_sequence != previous_sequence
            || frame.acknowledged_host_sequence < previous_ack
            || frame.acknowledged_host_sequence > projection.acknowledged_host_sequence
            || frame.payload_schema.is_empty()
            || frame.payload.is_empty()
        {
            return Err(AdapterError::InvalidProtocolHistory);
        }
        previous_ack = frame.acknowledged_host_sequence;
        usage.frames = usage
            .frames
            .checked_add(1)
            .ok_or(AdapterError::ReplayOverflow)?;
        usage.bytes = usage
            .bytes
            .checked_add(frame.payload.len())
            .ok_or(AdapterError::ReplayOverflow)?;
        if usage.frames > MAX_SCROLL_REPLAY_FRAMES || usage.bytes > MAX_REPLAY_BYTES {
            return Err(AdapterError::ReplayOverflow);
        }
    }
    if previous_sequence
        .checked_add(1)
        .is_none_or(|sequence| sequence != projection.observation_producer_sequence)
    {
        return Err(AdapterError::InvalidProtocolHistory);
    }
    let mut replay = Vec::with_capacity(usage.frames);
    replay.extend_from_slice(accepted);
    replay.extend(candidate);
    Ok(replay)
}

fn scroll_receipt(
    ownership: Ownership,
    intent: &ScrollActionIntent,
    dispatch: &NormalizedActionDispatch,
    accepted_terminal_sequence: u64,
    visible: &VisibleScrollProjection,
) -> Result<ActionReceipt, AdapterError> {
    if visible.observation_producer_sequence <= accepted_terminal_sequence
        || visible.terminal_producer_sequence < visible.observation_producer_sequence
        || visible.acknowledged_host_sequence < dispatch.host_sequence
        || dispatch.host_sequence == 0
    {
        return Err(AdapterError::ReceiptMismatch);
    }
    Ok(ActionReceipt {
        ownership,
        input_sequence: intent.input_sequence,
        source: ActivationSource::Pointer,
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

fn scroll_correlation_id(
    ownership: Ownership,
    input_sequence: InputSequence,
    handler: HandlerId,
    ordinal: u64,
) -> String {
    format!(
        "expose-scroll:{:016x}:{:016x}:{:016x}:{:016x}:{:016x}:{:08x}:{:016x}",
        ownership.app.0,
        ownership.root.0,
        ownership.surface.0,
        ownership.generation.0,
        input_sequence.0,
        handler.0,
        ordinal
    )
}

#[cfg(test)]
mod tests {
    use expose_input::PointerEvent;

    use super::*;
    use crate::{AppOwnerId, Generation, RootId, SemanticAction, MAX_SCROLL_REPLAY_FRAMES};

    fn ownership() -> Ownership {
        Ownership {
            app: AppOwnerId(10),
            root: RootId(20),
            surface: SurfaceId(30),
            generation: Generation(40),
        }
    }

    fn projection(
        offset: f64,
        observation: u64,
        terminal: u64,
        acknowledged: u64,
    ) -> NormalizedScrollProjection {
        let root_view = ViewId(1);
        let region_view = ViewId(2);
        let items = (0..SCROLL_ITEM_COUNT)
            .map(|index| {
                // Mirror the producer: unrounded absolute layout, then taffy
                // pixel rounding — so fixtures exercise the same geometry rule
                // the validator enforces.
                let row_abs_y = SCROLL_CONTENT_Y
                    + offset as f32
                    + index as f32 * (SCROLL_ROW_HEIGHT + SCROLL_ROW_GAP);
                let row_rect =
                    rounded_edge_rect(SCROLL_CONTENT_X, row_abs_y, 288.0, SCROLL_ROW_HEIGHT);
                ScrollItemProjection {
                    row_view: ViewId(10 + index as u32 * 2),
                    text_view: ViewId(11 + index as u32 * 2),
                    label: format!("Item {}", index + 1),
                    row_rect,
                    text_rect: rounded_edge_rect(
                        SCROLL_CONTENT_X + SCROLL_TEXT_INSET_X,
                        row_abs_y + SCROLL_TEXT_INSET_Y,
                        288.0 - SCROLL_TEXT_INSET_X * 2.0,
                        SCROLL_TEXT_HEIGHT,
                    ),
                }
            })
            .collect::<Vec<_>>();
        let mut semantics = vec![
            NormalizedSemanticNode {
                view_id: root_view,
                parent: None,
                role: SemanticRole::Group,
                label: None,
                actions: Vec::new(),
                handler: None,
            },
            NormalizedSemanticNode {
                view_id: region_view,
                parent: Some(root_view),
                role: SemanticRole::Group,
                label: Some("Direct manipulation list".into()),
                actions: Vec::new(),
                handler: Some(HandlerId(77)),
            },
        ];
        for item in &items {
            semantics.push(NormalizedSemanticNode {
                view_id: item.row_view,
                parent: Some(region_view),
                role: SemanticRole::Group,
                label: None,
                actions: Vec::new(),
                handler: None,
            });
            semantics.push(NormalizedSemanticNode {
                view_id: item.text_view,
                parent: Some(item.row_view),
                role: SemanticRole::Text,
                label: Some(item.label.clone()),
                actions: Vec::new(),
                handler: None,
            });
        }
        NormalizedScrollProjection {
            ownership: ownership(),
            stage: if acknowledged == 0 {
                ProjectionStage::Ready
            } else {
                ProjectionStage::Interactive
            },
            padding_top: 16.0 + offset,
            observation_producer_sequence: observation,
            terminal_producer_sequence: terminal,
            acknowledged_host_sequence: acknowledged,
            root_view,
            region_view,
            region_rect: Rect::new(0.0, 0.0, 320.0, 240.0),
            handler: HandlerId(77),
            items,
            semantics,
        }
    }

    fn frame(kind: ProtocolFrameKind, sequence: u64, ack: u64) -> ReplayFrame {
        ReplayFrame {
            kind,
            generation: ownership().generation,
            producer_sequence: sequence,
            acknowledged_host_sequence: ack,
            payload_schema: "exact.protocol.v0".into(),
            payload: vec![sequence as u8, 0xaa],
        }
    }

    fn mounted() -> ScrollAdapter {
        let mut adapter = ScrollAdapter::new(ownership(), Viewport::new(320.0, 240.0)).unwrap();
        let token = adapter
            .stage_initial(
                projection(SCROLL_INITIAL_OFFSET, 2, 3, 0),
                vec![frame(ProtocolFrameKind::FullSnapshot, 1, 0)],
            )
            .unwrap();
        adapter.publish(token).unwrap();
        adapter
    }

    fn pointer(y: f32, phase: PointerPhase) -> InputEvent {
        InputEvent::Pointer(PointerEvent { x: 40.0, y, phase })
    }

    fn dispatch(intent: &ScrollActionIntent, host_sequence: u64) -> NormalizedActionDispatch {
        NormalizedActionDispatch {
            root_id: EXACT_SCROLL_ROOT_ID.into(),
            generation: ownership().generation.0,
            test_id: EXACT_SCROLL_HANDLER_TEST_ID.into(),
            handler_id: intent.handler().0,
            handler_projection_ordinal: 1,
            correlation_id: intent.correlation_id().into(),
            host_sequence,
        }
    }

    #[test]
    fn moved_updates_follow_finger_without_jumps_and_keep_receipts_live() {
        let mut adapter = mounted();
        assert_eq!(
            adapter
                .visible_scene()
                .unwrap()
                .layer(LayerId(10_001))
                .unwrap()
                .rect
                .y,
            16.0
        );

        let down = adapter
            .begin_pointer_event(pointer(60.0, PointerPhase::Down))
            .unwrap();
        adapter.mark_dispatched(&down, dispatch(&down, 11)).unwrap();
        let staged = adapter
            .stage_update(projection(0.0, 4, 4, 11), Vec::new())
            .unwrap();
        assert_eq!(
            staged.receipt(),
            &ActionReceipt {
                ownership: ownership(),
                input_sequence: InputSequence(1),
                source: ActivationSource::Pointer,
                root_id: EXACT_SCROLL_ROOT_ID.into(),
                generation: ownership().generation.0,
                test_id: EXACT_SCROLL_HANDLER_TEST_ID.into(),
                handler_id: 77,
                handler_projection_ordinal: 1,
                correlation_id: down.correlation_id().into(),
                host_sequence: 11,
                acknowledged_host_sequence: 11,
                observation_producer_sequence: 4,
                terminal_producer_sequence: 4,
            }
        );
        adapter.publish(staged.into_token()).unwrap();
        assert!(adapter.is_dragging());

        let moved_up = adapter
            .begin_pointer_event(pointer(30.0, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&moved_up, dispatch(&moved_up, 12))
            .unwrap();
        let staged = adapter
            .stage_update(
                projection(-30.0, 6, 6, 12),
                vec![frame(ProtocolFrameKind::Incremental, 5, 12)],
            )
            .unwrap();
        assert_eq!(staged.receipt().input_sequence, InputSequence(2));
        assert_eq!(staged.receipt().host_sequence, 12);
        assert_eq!(staged.receipt().acknowledged_host_sequence, 12);
        assert_eq!(staged.receipt().observation_producer_sequence, 6);
        adapter.publish(staged.into_token()).unwrap();
        assert_eq!(adapter.visible_offset(), Some(-30.0));
        assert_eq!(
            adapter
                .visible_scene()
                .unwrap()
                .layer(LayerId(10_001))
                .unwrap()
                .rect
                .y,
            -14.0
        );

        let moved_down = adapter
            .begin_pointer_event(pointer(50.0, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&moved_down, dispatch(&moved_down, 13))
            .unwrap();
        let staged = adapter
            .stage_update(
                projection(-10.0, 8, 8, 13),
                vec![frame(ProtocolFrameKind::Incremental, 7, 13)],
            )
            .unwrap();
        assert_eq!(staged.receipt().input_sequence, InputSequence(3));
        assert_eq!(staged.receipt().acknowledged_host_sequence, 13);
        assert_eq!(staged.receipt().observation_producer_sequence, 8);
        adapter.publish(staged.into_token()).unwrap();
        assert_eq!(adapter.visible_offset(), Some(-10.0));
        assert_eq!(
            adapter
                .visible_scene()
                .unwrap()
                .layer(LayerId(10_001))
                .unwrap()
                .rect
                .y,
            6.0
        );
        assert_eq!(adapter.replay_frames().len(), 3);
        assert!(adapter.replay_frames().len() < MAX_SCROLL_REPLAY_FRAMES);
    }

    #[test]
    fn unacknowledged_or_replayed_host_update_fails_closed() {
        let mut adapter = mounted();
        let down = adapter
            .begin_pointer_event(pointer(60.0, PointerPhase::Down))
            .unwrap();
        adapter.mark_dispatched(&down, dispatch(&down, 11)).unwrap();
        let staged = adapter
            .stage_update(projection(0.0, 4, 4, 11), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();

        let moved = adapter
            .begin_pointer_event(pointer(30.0, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&moved, dispatch(&moved, 12))
            .unwrap();
        assert_eq!(
            adapter.stage_update(
                projection(-30.0, 6, 6, 11),
                vec![frame(ProtocolFrameKind::Incremental, 5, 11)],
            ),
            Err(AdapterError::ReceiptMismatch)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::Poisoned);
        assert!(adapter.visible_scene().is_none());

        let mut replayed = mounted();
        let down = replayed
            .begin_pointer_event(pointer(60.0, PointerPhase::Down))
            .unwrap();
        replayed
            .mark_dispatched(&down, dispatch(&down, 11))
            .unwrap();
        let staged = replayed
            .stage_update(projection(0.0, 4, 4, 11), Vec::new())
            .unwrap();
        replayed.publish(staged.into_token()).unwrap();
        let moved = replayed
            .begin_pointer_event(pointer(90.0, PointerPhase::Moved))
            .unwrap();
        assert_eq!(
            replayed.mark_dispatched(&moved, dispatch(&moved, 11)),
            Err(AdapterError::InvalidHostSequence)
        );
        assert_eq!(replayed.lifecycle(), Lifecycle::Poisoned);
    }

    #[test]
    fn clamped_move_still_gets_a_receipt_without_inventing_protocol() {
        let mut adapter = mounted();
        let down = adapter
            .begin_pointer_event(pointer(60.0, PointerPhase::Down))
            .unwrap();
        adapter.mark_dispatched(&down, dispatch(&down, 11)).unwrap();
        let staged = adapter
            .stage_update(projection(0.0, 4, 4, 11), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();

        let moved = adapter
            .begin_pointer_event(pointer(200.0, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&moved, dispatch(&moved, 12))
            .unwrap();
        let staged = adapter
            .stage_update(
                projection(SCROLL_MAX_OFFSET, 6, 6, 12),
                vec![frame(ProtocolFrameKind::Incremental, 5, 12)],
            )
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();

        let clamped = adapter
            .begin_pointer_event(pointer(220.0, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&clamped, dispatch(&clamped, 13))
            .unwrap();
        let staged = adapter
            .stage_update(projection(SCROLL_MAX_OFFSET, 7, 7, 13), Vec::new())
            .unwrap();
        assert_eq!(staged.receipt().input_sequence, InputSequence(3));
        assert_eq!(staged.receipt().acknowledged_host_sequence, 13);
        adapter.publish(staged.into_token()).unwrap();
        assert_eq!(adapter.visible_offset(), Some(SCROLL_MAX_OFFSET));
        assert!(adapter.is_dragging());
    }

    #[test]
    fn missed_down_is_retryable_and_release_starts_a_fresh_drag() {
        let mut adapter = mounted();
        assert_eq!(
            adapter.begin_pointer_event(InputEvent::Pointer(PointerEvent {
                x: 500.0,
                y: 500.0,
                phase: PointerPhase::Down,
            })),
            Err(AdapterError::NoActionTarget)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::Active);

        let down = adapter
            .begin_pointer_event(pointer(60.0, PointerPhase::Down))
            .unwrap();
        adapter.mark_dispatched(&down, dispatch(&down, 11)).unwrap();
        let staged = adapter
            .stage_update(projection(0.0, 4, 4, 11), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();

        let up = adapter
            .begin_pointer_event(pointer(100.0, PointerPhase::Up))
            .unwrap();
        adapter.mark_dispatched(&up, dispatch(&up, 12)).unwrap();
        let staged = adapter
            .stage_update(projection(0.0, 5, 5, 12), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();
        assert!(!adapter.is_dragging());

        let fresh = adapter
            .begin_pointer_event(pointer(20.0, PointerPhase::Down))
            .unwrap();
        assert_eq!(fresh.input_sequence(), InputSequence(3));
        adapter
            .mark_dispatched(&fresh, dispatch(&fresh, 13))
            .unwrap();
        let staged = adapter
            .stage_update(projection(0.0, 6, 6, 13), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();
        assert!(adapter.is_dragging());
    }

    #[test]
    fn jump_or_receipt_mismatch_fails_closed() {
        let mut adapter = mounted();
        let down = adapter
            .begin_pointer_event(pointer(60.0, PointerPhase::Down))
            .unwrap();
        adapter.mark_dispatched(&down, dispatch(&down, 11)).unwrap();
        let staged = adapter
            .stage_update(projection(0.0, 4, 4, 11), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();

        let moved = adapter
            .begin_pointer_event(pointer(90.0, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&moved, dispatch(&moved, 12))
            .unwrap();
        assert_eq!(
            adapter.stage_update(
                projection(31.0, 6, 6, 12),
                vec![frame(ProtocolFrameKind::Incremental, 5, 12)],
            ),
            Err(AdapterError::InvalidProtocolHistory)
        );
        assert_eq!(adapter.lifecycle(), Lifecycle::Poisoned);
        assert!(adapter.visible_scene().is_none());
    }

    #[test]
    fn semantic_drift_is_rejected_before_publication() {
        let mut adapter = ScrollAdapter::new(ownership(), Viewport::new(320.0, 240.0)).unwrap();
        let mut candidate = projection(SCROLL_INITIAL_OFFSET, 2, 3, 0);
        candidate.semantics[2]
            .actions
            .push(SemanticAction::Activate);
        assert_eq!(
            adapter.stage_initial(
                candidate,
                vec![frame(ProtocolFrameKind::FullSnapshot, 1, 0)]
            ),
            Err(AdapterError::SemanticMismatch)
        );
    }

    #[test]
    fn fractional_third_coordinates_match_producer_f64_arithmetic() {
        // Regression for the image-188 attended failure: the phone's 3x scale
        // produces 1/3-pixel logical coordinates. The producer computes the
        // next offset in f64; an f32 mirror of that arithmetic differs by
        // more than f32::EPSILON and poisoned the session one Moved deep.
        let mut adapter = mounted();
        let down_y = 280.0_f32 / 3.0; // logical 93.333...
        let moved_y = 277.0_f32 / 3.0; // logical 92.333...

        let down = adapter
            .begin_pointer_event(pointer(down_y, PointerPhase::Down))
            .unwrap();
        adapter.mark_dispatched(&down, dispatch(&down, 11)).unwrap();
        let staged = adapter
            .stage_update(projection(SCROLL_INITIAL_OFFSET, 4, 4, 11), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();

        // Exactly the producer's arithmetic: f64, left-associative, clamped.
        let producer_offset = (SCROLL_INITIAL_OFFSET + f64::from(moved_y) - f64::from(down_y))
            .clamp(SCROLL_MIN_OFFSET, SCROLL_MAX_OFFSET);

        let moved = adapter
            .begin_pointer_event(pointer(moved_y, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&moved, dispatch(&moved, 12))
            .unwrap();
        let staged = adapter
            .stage_update(
                projection(producer_offset, 6, 6, 12),
                vec![frame(ProtocolFrameKind::Incremental, 5, 12)],
            )
            .expect("producer-computed offset must be accepted bit-exactly");
        adapter.publish(staged.into_token()).unwrap();
        assert_eq!(adapter.visible_offset(), Some(producer_offset));
        assert!(adapter.is_dragging());
    }

    #[test]
    fn geometry_reconstruction_matches_taffy_pixel_rounding() {
        // Pins the exact producer values captured off-phone when offset=33.667
        // (paddingTop 49.667): taffy rounded row 0 to y=50 and its text to
        // y=58, while a raw reconstruction produced 49.667 / 57.667 and the
        // adapter rejected the second projection as invalid-geometry. The
        // rounded rule must reproduce the producer's integers.
        let row = rounded_edge_rect(SCROLL_CONTENT_X, 49.666_67, 288.0, SCROLL_ROW_HEIGHT);
        assert_eq!(row, Rect::new(16.0, 50.0, 288.0, 36.0));
        let text = rounded_edge_rect(
            SCROLL_CONTENT_X + SCROLL_TEXT_INSET_X,
            49.666_67 + SCROLL_TEXT_INSET_Y,
            288.0 - SCROLL_TEXT_INSET_X * 2.0,
            SCROLL_TEXT_HEIGHT,
        );
        assert_eq!(text.y, 58.0);

        // A single fractional-offset move (371/3 down, 328/3 move -> 33.667) is
        // accepted end to end. Before the rounding fix this rejected as
        // invalid-geometry; the fixture and validator now share the pixel rule.
        let mut adapter = mounted();
        let down = adapter
            .begin_pointer_event(pointer(371.0 / 3.0, PointerPhase::Down))
            .unwrap();
        adapter.mark_dispatched(&down, dispatch(&down, 11)).unwrap();
        let staged = adapter
            .stage_update(projection(SCROLL_INITIAL_OFFSET, 4, 4, 11), Vec::new())
            .unwrap();
        adapter.publish(staged.into_token()).unwrap();

        let moved = adapter
            .begin_pointer_event(pointer(328.0 / 3.0, PointerPhase::Moved))
            .unwrap();
        adapter
            .mark_dispatched(&moved, dispatch(&moved, 12))
            .unwrap();
        // Narrow through f32 exactly as the adapter does when routing pointer
        // samples, or the f64-vs-f32 gap reappears as a padding mismatch.
        let expected_offset = (SCROLL_INITIAL_OFFSET + f64::from(328.0_f32 / 3.0)
            - f64::from(371.0_f32 / 3.0))
        .clamp(SCROLL_MIN_OFFSET, SCROLL_MAX_OFFSET);
        let staged = adapter
            .stage_update(
                projection(expected_offset, 6, 6, 12),
                vec![frame(ProtocolFrameKind::Incremental, 5, 12)],
            )
            .expect("fractional-offset projection must pass geometry validation");
        adapter.publish(staged.into_token()).unwrap();
        let visible = adapter.visible_offset().unwrap();
        assert!(
            (visible - visible.round()).abs() > 1e-4,
            "offset {visible} was integer; the rounding path was not exercised"
        );
    }
}
