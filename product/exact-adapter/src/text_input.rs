//! Exact-controlled text input with an Expose-owned system keyboard surface.
//!
//! Exact supplies the retained value, focus state, layout, and authenticated
//! focus/change handlers. Expose presents the caret and touch keyboard, routes
//! one key intent at a time, and publishes only acknowledged projections.
//!
//! @ref LLP 0014#keyboard-and-text-input — keyboard UI is a privileged host
//! surface while field state remains owned by the Exact producer.
//! @ref LLP 0157#12-text-input-ime — this is the bounded Latin rung, not a
//! production IME, prediction, selection, or internationalization claim.

use expose_input::{InputEvent, InputRouter, InputSequence, PointerPhase};
use expose_scene::{Color, Content, LayerId, Op, Rect, Scene, SurfaceId, TextRole, Transaction};
use expose_semantics::{Action as ExposeAction, Node as ExposeNode, NodeId, Role, SemanticsTree};

use super::{
    count_semantic_nodes, replay_usage, validate_identity, validate_rect, validate_viewport,
    ActionReceipt, ActivationSource, AdapterError, HandlerId, Lifecycle, NormalizedActionDispatch,
    NormalizedSemanticNode, Ownership, ProjectionStage, ProtocolFrameKind, ReplayFrame,
    ReplayUsage, SemanticAction, SemanticRole, ViewId, Viewport, MAX_REPLAY_BYTES,
    MAX_REPLAY_FRAMES,
};

pub const EXACT_TEXT_INPUT_ROOT_ID: &str = "exact.native.text-input";
pub const EXACT_TEXT_INPUT_ROOT_TEST_ID: &str = "rust-text-input-root";
pub const EXACT_TEXT_INPUT_FIELD_TEST_ID: &str = "rust-text-input-field";
pub const EXACT_TEXT_INPUT_FOCUS_HANDLER_KEY: &str = "rust-text-input-field::focus";
pub const EXACT_TEXT_INPUT_CHANGE_HANDLER_KEY: &str = "rust-text-input-field::change";
pub const TEXT_INPUT_MAX_CHARACTERS: usize = 16;

pub const KEYBOARD_SURFACE_Y: f32 = 128.0;
pub const KEYBOARD_SURFACE_HEIGHT: f32 = 96.0;

const APP_BACKGROUND: Color = Color::rgb(15, 23, 42);
const FIELD_BACKGROUND: Color = Color::rgb(30, 41, 59);
const FIELD_IDLE_BORDER: Color = Color::rgb(100, 116, 139);
const ACCENT: Color = Color::rgb(245, 158, 11);
const PRIMARY_TEXT: Color = Color::rgb(248, 250, 252);
const PLACEHOLDER_TEXT: Color = Color::rgb(148, 163, 184);
const KEYBOARD_BACKGROUND: Color = Color::rgb(15, 23, 42);
const KEY_BACKGROUND: Color = Color::rgb(51, 65, 85);
const KEY_BORDER: Color = Color::rgb(100, 116, 139);

const APP_BACKGROUND_LAYER: LayerId = LayerId(30_000);
const TITLE_LAYER: LayerId = LayerId(30_001);
const FIELD_LAYER: LayerId = LayerId(30_002);
const VALUE_LAYER: LayerId = LayerId(30_003);
const CARET_LAYER: LayerId = LayerId(30_004);
const STATUS_LAYER: LayerId = LayerId(30_005);
const KEYBOARD_BACKGROUND_LAYER: LayerId = LayerId(31_000);
const KEY_LAYER_BASE: u64 = 31_100;

#[derive(Clone, Debug, PartialEq)]
pub struct NormalizedTextInputProjection {
    pub ownership: Ownership,
    pub stage: ProjectionStage,
    pub value: String,
    pub focused: bool,
    pub observation_producer_sequence: u64,
    pub terminal_producer_sequence: u64,
    pub acknowledged_host_sequence: u64,
    pub root_view: ViewId,
    pub title_view: ViewId,
    pub field_view: ViewId,
    pub status_view: ViewId,
    pub title_rect: Rect,
    pub field_rect: Rect,
    pub status_rect: Rect,
    pub placeholder: String,
    pub status: String,
    pub focus_handler: HandlerId,
    pub change_handler: HandlerId,
    pub semantics: Vec<NormalizedSemanticNode>,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum TextInputEdit {
    Focus,
    Insert(char),
    Delete,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TextInputActionIntent {
    ownership: Ownership,
    input_sequence: InputSequence,
    handler: HandlerId,
    edit: TextInputEdit,
    next_value: String,
    ordinal: u64,
    correlation_id: String,
}

impl TextInputActionIntent {
    pub const fn ownership(&self) -> Ownership {
        self.ownership
    }

    pub const fn input_sequence(&self) -> InputSequence {
        self.input_sequence
    }

    pub const fn handler(&self) -> HandlerId {
        self.handler
    }

    pub const fn edit(&self) -> TextInputEdit {
        self.edit
    }

    pub fn next_value(&self) -> &str {
        &self.next_value
    }

    pub fn correlation_id(&self) -> &str {
        &self.correlation_id
    }
}

#[derive(Clone, Eq, PartialEq)]
pub struct TextInputStageToken {
    ownership: Ownership,
    ordinal: u64,
    terminal_producer_sequence: u64,
}

impl std::fmt::Debug for TextInputStageToken {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter
            .debug_struct("TextInputStageToken")
            .field("ordinal", &self.ordinal)
            .field(
                "terminal_producer_sequence",
                &self.terminal_producer_sequence,
            )
            .finish_non_exhaustive()
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct TextInputUpdateStage {
    token: TextInputStageToken,
    receipt: ActionReceipt,
}

impl TextInputUpdateStage {
    pub fn token(&self) -> TextInputStageToken {
        self.token.clone()
    }

    pub const fn receipt(&self) -> &ActionReceipt {
        &self.receipt
    }

    pub fn into_token(self) -> TextInputStageToken {
        self.token
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct TextInputAdapterReadback {
    pub lifecycle: Lifecycle,
    pub value: Option<String>,
    pub focused: bool,
    pub keyboard_visible: bool,
    pub surface_count: usize,
    pub semantic_node_count: usize,
    pub replay: ReplayUsage,
    pub projection_pending: bool,
    pub action_pending: bool,
    pub poison_reason: Option<&'static str>,
}

#[derive(Clone, Debug)]
struct VisibleTextInputProjection {
    scene: Scene,
    semantics: SemanticsTree,
    value: String,
    focused: bool,
    observation_producer_sequence: u64,
    terminal_producer_sequence: u64,
    acknowledged_host_sequence: u64,
    field_rect: Rect,
    focus_handler: HandlerId,
    change_handler: HandlerId,
}

#[derive(Clone, Debug)]
struct InFlightTextInputAction {
    intent: TextInputActionIntent,
    dispatch: Option<NormalizedActionDispatch>,
}

#[derive(Clone, Debug)]
struct PendingTextInputPublication {
    token: TextInputStageToken,
    visible: VisibleTextInputProjection,
    replay: Vec<ReplayFrame>,
    receipt: Option<ActionReceipt>,
}

pub struct TextInputAdapter {
    ownership: Ownership,
    keyboard_surface: SurfaceId,
    viewport: Viewport,
    lifecycle: Lifecycle,
    visible: Option<VisibleTextInputProjection>,
    pending: Option<PendingTextInputPublication>,
    replay: Vec<ReplayFrame>,
    action: Option<InFlightTextInputAction>,
    next_stage_ordinal: u64,
    next_action_ordinal: u64,
    router: InputRouter,
    poison_reason: Option<&'static str>,
}

impl TextInputAdapter {
    pub fn new(ownership: Ownership, viewport: Viewport) -> Result<Self, AdapterError> {
        validate_identity(ownership)?;
        validate_viewport(viewport)?;
        if viewport.width != 320.0 || viewport.height != 240.0 {
            return Err(AdapterError::InvalidViewport);
        }
        let keyboard_surface = SurfaceId(
            ownership
                .surface
                .0
                .checked_add(1)
                .filter(|value| *value != 0)
                .ok_or(AdapterError::InvalidIdentity)?,
        );
        Ok(Self {
            ownership,
            keyboard_surface,
            viewport,
            lifecycle: Lifecycle::AwaitingInitial,
            visible: None,
            pending: None,
            replay: Vec::new(),
            action: None,
            next_stage_ordinal: 1,
            next_action_ordinal: 1,
            router: InputRouter::new(),
            poison_reason: None,
        })
    }

    pub fn visible_scene(&self) -> Option<&Scene> {
        self.visible.as_ref().map(|visible| &visible.scene)
    }

    pub fn staged_scene(&self, token: &TextInputStageToken) -> Option<&Scene> {
        self.pending
            .as_ref()
            .filter(|pending| pending.token == *token && token.ownership == self.ownership)
            .map(|pending| &pending.visible.scene)
    }

    pub fn replay_frames(&self) -> &[ReplayFrame] {
        &self.replay
    }

    pub fn value(&self) -> Option<&str> {
        self.visible.as_ref().map(|visible| visible.value.as_str())
    }

    pub fn focused(&self) -> bool {
        self.visible.as_ref().is_some_and(|visible| visible.focused)
    }

    pub fn stage_initial(
        &mut self,
        projection: NormalizedTextInputProjection,
        frames: Vec<ReplayFrame>,
    ) -> Result<TextInputStageToken, AdapterError> {
        if self.lifecycle != Lifecycle::AwaitingInitial || self.pending.is_some() {
            return self.reject(AdapterError::WrongLifecycle);
        }
        if projection.stage != ProjectionStage::Ready
            || projection.focused
            || !projection.value.is_empty()
        {
            return self.reject(AdapterError::InvalidProtocolHistory);
        }
        let replay = match validate_replay(&[], frames, true, 0, &projection) {
            Ok(replay) => replay,
            Err(error) => return self.reject(error),
        };
        let visible = match validate_and_build(
            self.ownership,
            self.keyboard_surface,
            self.viewport,
            projection,
        ) {
            Ok(visible) => visible,
            Err(error) => return self.reject(error),
        };
        let token = match self.mint_stage_token(visible.terminal_producer_sequence) {
            Ok(token) => token,
            Err(error) => return self.reject(error),
        };
        self.pending = Some(PendingTextInputPublication {
            token: token.clone(),
            visible,
            replay,
            receipt: None,
        });
        Ok(token)
    }

    pub fn begin_pointer_event(
        &mut self,
        event: InputEvent,
    ) -> Result<TextInputActionIntent, AdapterError> {
        if self.lifecycle != Lifecycle::Active || self.pending.is_some() || self.action.is_some() {
            return self.reject(AdapterError::WrongLifecycle);
        }
        let visible = self
            .visible
            .as_ref()
            .expect("active input has visible state");
        let routed = match self.router.route(&visible.scene, event) {
            Some(routed) => routed,
            None => return Err(AdapterError::NoActionTarget),
        };
        let pointer = match routed.event {
            InputEvent::Pointer(pointer) => pointer,
            _ => return Err(AdapterError::UnsupportedInput),
        };
        if pointer.phase != PointerPhase::Up {
            return Err(AdapterError::NoActionTarget);
        }
        let (handler, edit, next_value) = if routed.surface == self.ownership.surface
            && visible.field_rect.contains(pointer.x, pointer.y)
            && !visible.focused
        {
            (
                visible.focus_handler,
                TextInputEdit::Focus,
                visible.value.clone(),
            )
        } else if routed.surface == self.keyboard_surface && visible.focused {
            let key = keyboard_key_at(pointer.x, pointer.y).ok_or(AdapterError::NoActionTarget)?;
            let mut next = visible.value.clone();
            match key {
                TextInputEdit::Insert(character) => {
                    if next.len() >= TEXT_INPUT_MAX_CHARACTERS {
                        return Err(AdapterError::UnsupportedInput);
                    }
                    next.push(character);
                }
                TextInputEdit::Delete => {
                    if next.pop().is_none() {
                        return Err(AdapterError::UnsupportedInput);
                    }
                }
                TextInputEdit::Focus => return Err(AdapterError::UnsupportedInput),
            }
            (visible.change_handler, key, next)
        } else {
            return Err(AdapterError::NoActionTarget);
        };
        let ordinal = self.next_action_ordinal;
        self.next_action_ordinal = self
            .next_action_ordinal
            .checked_add(1)
            .ok_or(AdapterError::InvalidIdentity)?;
        let correlation_id = format!(
            "expose-text-input-{}-{}-{}-{}",
            self.ownership.generation.0, routed.sequence.0, handler.0, ordinal
        );
        let intent = TextInputActionIntent {
            ownership: self.ownership,
            input_sequence: routed.sequence,
            handler,
            edit,
            next_value,
            ordinal,
            correlation_id,
        };
        self.action = Some(InFlightTextInputAction {
            intent: intent.clone(),
            dispatch: None,
        });
        Ok(intent)
    }

    pub fn mark_dispatched(
        &mut self,
        intent: &TextInputActionIntent,
        dispatch: NormalizedActionDispatch,
    ) -> Result<(), AdapterError> {
        let matches = self
            .action
            .as_ref()
            .is_some_and(|action| action.intent == *intent && action.dispatch.is_none());
        let expected_test_id = match intent.edit {
            TextInputEdit::Focus => EXACT_TEXT_INPUT_FOCUS_HANDLER_KEY,
            TextInputEdit::Insert(_) | TextInputEdit::Delete => EXACT_TEXT_INPUT_CHANGE_HANDLER_KEY,
        };
        if !matches
            || dispatch.root_id != EXACT_TEXT_INPUT_ROOT_ID
            || dispatch.generation != self.ownership.generation.0
            || dispatch.test_id != expected_test_id
            || dispatch.handler_id != intent.handler.0
            || dispatch.handler_projection_ordinal == 0
            || dispatch.correlation_id != intent.correlation_id
            || dispatch.host_sequence == 0
        {
            return self.reject(AdapterError::DispatchMismatch);
        }
        self.action.as_mut().expect("matched input action").dispatch = Some(dispatch);
        Ok(())
    }

    pub fn stage_update(
        &mut self,
        projection: NormalizedTextInputProjection,
        frames: Vec<ReplayFrame>,
    ) -> Result<TextInputUpdateStage, AdapterError> {
        if self.lifecycle != Lifecycle::Active || self.pending.is_some() {
            return self.reject(AdapterError::WrongLifecycle);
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
            .expect("active input has visible state");
        if projection.stage != ProjectionStage::Interactive
            || !projection.focused
            || projection.value != intent.next_value
            || projection.acknowledged_host_sequence < dispatch.host_sequence
            || projection.observation_producer_sequence <= accepted.terminal_producer_sequence
            || projection.terminal_producer_sequence <= accepted.terminal_producer_sequence
        {
            return self.reject(AdapterError::ReceiptMismatch);
        }
        let replay = match validate_replay(
            &self.replay,
            frames,
            false,
            accepted.terminal_producer_sequence,
            &projection,
        ) {
            Ok(replay) => replay,
            Err(error) => return self.reject(error),
        };
        let visible = match validate_and_build(
            self.ownership,
            self.keyboard_surface,
            self.viewport,
            projection,
        ) {
            Ok(visible) => visible,
            Err(error) => return self.reject(error),
        };
        let receipt = ActionReceipt {
            ownership: self.ownership,
            input_sequence: intent.input_sequence,
            source: ActivationSource::Pointer,
            root_id: dispatch.root_id,
            generation: dispatch.generation,
            test_id: dispatch.test_id,
            handler_id: dispatch.handler_id,
            handler_projection_ordinal: dispatch.handler_projection_ordinal,
            correlation_id: dispatch.correlation_id,
            host_sequence: dispatch.host_sequence,
            acknowledged_host_sequence: visible.acknowledged_host_sequence,
            observation_producer_sequence: visible.observation_producer_sequence,
            terminal_producer_sequence: visible.terminal_producer_sequence,
        };
        let token = match self.mint_stage_token(visible.terminal_producer_sequence) {
            Ok(token) => token,
            Err(error) => return self.reject(error),
        };
        self.pending = Some(PendingTextInputPublication {
            token: token.clone(),
            visible,
            replay,
            receipt: Some(receipt.clone()),
        });
        Ok(TextInputUpdateStage { token, receipt })
    }

    pub fn publish(&mut self, token: TextInputStageToken) -> Result<(), AdapterError> {
        if !self
            .pending
            .as_ref()
            .is_some_and(|pending| pending.token == token && token.ownership == self.ownership)
        {
            return self.reject(AdapterError::StaleStageToken);
        }
        let pending = self.pending.take().expect("matched text-input publication");
        let is_update = pending.receipt.is_some();
        self.visible = Some(pending.visible);
        self.replay = pending.replay;
        self.lifecycle = Lifecycle::Active;
        if is_update {
            self.action = None;
        }
        Ok(())
    }

    pub fn teardown(&mut self) -> Result<(), AdapterError> {
        if self.lifecycle != Lifecycle::Active || self.pending.is_some() || self.action.is_some() {
            return self.reject(AdapterError::TeardownBlocked);
        }
        self.visible = None;
        self.replay.clear();
        self.router.set_focus(None);
        self.lifecycle = Lifecycle::TornDown;
        Ok(())
    }

    pub fn readback(&self) -> TextInputAdapterReadback {
        TextInputAdapterReadback {
            lifecycle: self.lifecycle,
            value: self.visible.as_ref().map(|visible| visible.value.clone()),
            focused: self.focused(),
            keyboard_visible: self.focused(),
            surface_count: self
                .visible
                .as_ref()
                .map_or(0, |visible| visible.scene.surfaces().len()),
            semantic_node_count: self
                .visible
                .as_ref()
                .map_or(0, |visible| count_semantic_nodes(visible.semantics.root())),
            replay: replay_usage(&self.replay),
            projection_pending: self.pending.is_some(),
            action_pending: self.action.is_some(),
            poison_reason: self.poison_reason,
        }
    }

    fn mint_stage_token(
        &mut self,
        terminal_producer_sequence: u64,
    ) -> Result<TextInputStageToken, AdapterError> {
        let token = TextInputStageToken {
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
        if matches!(
            error,
            AdapterError::NoActionTarget | AdapterError::UnsupportedInput
        ) {
            return Err(error);
        }
        self.visible = None;
        self.pending = None;
        self.replay.clear();
        self.action = None;
        self.lifecycle = Lifecycle::Poisoned;
        self.poison_reason = Some(error.code());
        Err(error)
    }
}

fn validate_and_build(
    ownership: Ownership,
    keyboard_surface: SurfaceId,
    viewport: Viewport,
    projection: NormalizedTextInputProjection,
) -> Result<VisibleTextInputProjection, AdapterError> {
    if projection.ownership != ownership
        || projection.root_view.0 == 0
        || projection.title_view.0 == 0
        || projection.field_view.0 == 0
        || projection.status_view.0 == 0
        || projection.focus_handler.0 == 0
        || projection.change_handler.0 == 0
        || projection.focus_handler == projection.change_handler
        || projection.value.len() > TEXT_INPUT_MAX_CHARACTERS
        || !projection
            .value
            .bytes()
            .all(|byte| byte.is_ascii_alphabetic())
        || projection.placeholder != "Type a name"
        || projection.status
            != if projection.focused {
                "Editing: keyboard ready"
            } else {
                "Tap the field to edit"
            }
    {
        return Err(AdapterError::InvalidTopology);
    }
    for rect in [
        projection.title_rect,
        projection.field_rect,
        projection.status_rect,
    ] {
        validate_rect(rect, viewport)?;
    }
    if projection.field_rect != Rect::new(16.0, 48.0, 288.0, 48.0)
        || projection.title_rect != Rect::new(16.0, 16.0, 288.0, 24.0)
        || projection.status_rect != Rect::new(16.0, 104.0, 288.0, 20.0)
    {
        return Err(AdapterError::InvalidGeometry);
    }
    validate_semantics(&projection)?;

    let mut transaction = Transaction::new()
        .push(Op::CreateSurface {
            surface: ownership.surface,
            rect: Rect::new(0.0, 0.0, viewport.width, viewport.height),
        })
        .push(Op::CreateLayer {
            surface: ownership.surface,
            layer: APP_BACKGROUND_LAYER,
            rect: Rect::new(0.0, 0.0, viewport.width, viewport.height),
            content: Content::Solid(APP_BACKGROUND),
        })
        .push(Op::CreateLayer {
            surface: ownership.surface,
            layer: TITLE_LAYER,
            rect: projection.title_rect,
            content: Content::StyledGlyphBlocks {
                text: "Name".into(),
                color: PRIMARY_TEXT,
                font_size: 20.0,
                font_weight: 700,
                role: TextRole::Text,
            },
        })
        .push(Op::CreateLayer {
            surface: ownership.surface,
            layer: FIELD_LAYER,
            rect: projection.field_rect,
            content: Content::RoundedRect {
                fill: FIELD_BACKGROUND,
                border: Some(if projection.focused {
                    ACCENT
                } else {
                    FIELD_IDLE_BORDER
                }),
                border_width: 2.0,
                radius: 8.0,
            },
        });
    let shown_value = if projection.value.is_empty() {
        projection.placeholder.clone()
    } else {
        projection.value.clone()
    };
    transaction = transaction
        .push(Op::CreateLayer {
            surface: ownership.surface,
            layer: VALUE_LAYER,
            rect: Rect::new(
                projection.field_rect.x + 10.0,
                projection.field_rect.y + 10.0,
                projection.field_rect.w - 20.0,
                28.0,
            ),
            content: Content::StyledGlyphBlocks {
                text: shown_value,
                color: if projection.value.is_empty() {
                    PLACEHOLDER_TEXT
                } else {
                    PRIMARY_TEXT
                },
                font_size: 20.0,
                font_weight: 400,
                role: TextRole::Text,
            },
        })
        .push(Op::CreateLayer {
            surface: ownership.surface,
            layer: STATUS_LAYER,
            rect: projection.status_rect,
            content: Content::StyledGlyphBlocks {
                text: projection.status.clone(),
                color: if projection.focused {
                    ACCENT
                } else {
                    FIELD_IDLE_BORDER
                },
                font_size: 14.0,
                font_weight: 400,
                role: TextRole::Text,
            },
        });
    if projection.focused {
        let caret_x = (projection.field_rect.x + 10.0 + projection.value.len() as f32 * 12.0)
            .min(projection.field_rect.x + projection.field_rect.w - 12.0);
        transaction = transaction
            .push(Op::CreateLayer {
                surface: ownership.surface,
                layer: CARET_LAYER,
                rect: Rect::new(caret_x, projection.field_rect.y + 11.0, 2.0, 26.0),
                content: Content::Solid(ACCENT),
            })
            .push(Op::CreateSurface {
                surface: keyboard_surface,
                rect: Rect::new(
                    0.0,
                    KEYBOARD_SURFACE_Y,
                    viewport.width,
                    KEYBOARD_SURFACE_HEIGHT,
                ),
            })
            .push(Op::CreateLayer {
                surface: keyboard_surface,
                layer: KEYBOARD_BACKGROUND_LAYER,
                rect: Rect::new(0.0, 0.0, viewport.width, KEYBOARD_SURFACE_HEIGHT),
                content: Content::Solid(KEYBOARD_BACKGROUND),
            });
        for (index, key) in keyboard_keys().into_iter().enumerate() {
            let layer = KEY_LAYER_BASE
                + u64::try_from(index).map_err(|_| AdapterError::InvalidIdentity)? * 2;
            transaction = transaction
                .push(Op::CreateLayer {
                    surface: keyboard_surface,
                    layer: LayerId(layer),
                    rect: key.rect,
                    content: Content::RoundedRect {
                        fill: KEY_BACKGROUND,
                        border: Some(KEY_BORDER),
                        border_width: 1.0,
                        radius: 4.0,
                    },
                })
                .push(Op::CreateLayer {
                    surface: keyboard_surface,
                    layer: LayerId(layer + 1),
                    rect: Rect::new(key.rect.x + 8.0, key.rect.y + 5.0, key.rect.w - 10.0, 18.0),
                    content: Content::StyledGlyphBlocks {
                        text: key.label.into(),
                        color: PRIMARY_TEXT,
                        font_size: 15.0,
                        font_weight: 700,
                        role: TextRole::Text,
                    },
                });
        }
    }
    let mut scene = Scene::new();
    scene.apply(&transaction)?;

    let mut field = ExposeNode::new(NodeId(u64::from(projection.field_view.0)), Role::Group)
        .label("Short Latin name")
        .action(ExposeAction::Focus);
    field.state.focused = projection.focused;
    let semantics = SemanticsTree::new(
        ExposeNode::new(NodeId(ownership.surface.0), Role::Window).child(
            ExposeNode::new(NodeId(u64::from(projection.root_view.0)), Role::Group)
                .child(
                    ExposeNode::new(NodeId(u64::from(projection.title_view.0)), Role::Text)
                        .label("Name"),
                )
                .child(field)
                .child(
                    ExposeNode::new(NodeId(u64::from(projection.status_view.0)), Role::Text)
                        .label(&projection.status),
                ),
        ),
    );
    Ok(VisibleTextInputProjection {
        scene,
        semantics,
        value: projection.value,
        focused: projection.focused,
        observation_producer_sequence: projection.observation_producer_sequence,
        terminal_producer_sequence: projection.terminal_producer_sequence,
        acknowledged_host_sequence: projection.acknowledged_host_sequence,
        field_rect: projection.field_rect,
        focus_handler: projection.focus_handler,
        change_handler: projection.change_handler,
    })
}

fn validate_semantics(projection: &NormalizedTextInputProjection) -> Result<(), AdapterError> {
    if projection.semantics.len() != 4 {
        return Err(AdapterError::SemanticMismatch);
    }
    let [root, title, field, status] = projection.semantics.as_slice() else {
        return Err(AdapterError::SemanticMismatch);
    };
    if root.view_id != projection.root_view
        || root.parent.is_some()
        || root.role != SemanticRole::Group
        || title.view_id != projection.title_view
        || title.parent != Some(projection.root_view)
        || title.role != SemanticRole::Text
        || title.label.as_deref() != Some("Name")
        || field.view_id != projection.field_view
        || field.parent != Some(projection.root_view)
        || field.role != SemanticRole::Group
        || field.label.as_deref() != Some("Short Latin name")
        || field.actions != [SemanticAction::Focus]
        || field.handler != Some(projection.focus_handler)
        || status.view_id != projection.status_view
        || status.parent != Some(projection.root_view)
        || status.role != SemanticRole::Text
        || status.label.as_deref() != Some(projection.status.as_str())
    {
        return Err(AdapterError::SemanticMismatch);
    }
    Ok(())
}

fn validate_replay(
    accepted: &[ReplayFrame],
    frames: Vec<ReplayFrame>,
    initial: bool,
    accepted_terminal_sequence: u64,
    projection: &NormalizedTextInputProjection,
) -> Result<Vec<ReplayFrame>, AdapterError> {
    if frames.is_empty()
        || (initial
            && (frames[0].kind != ProtocolFrameKind::FullSnapshot
                || frames[1..]
                    .iter()
                    .any(|frame| frame.kind != ProtocolFrameKind::Incremental)))
        || (!initial
            && frames
                .iter()
                .any(|frame| frame.kind != ProtocolFrameKind::Incremental))
        || frames.iter().any(|frame| {
            frame.generation != projection.ownership.generation
                || frame.producer_sequence <= accepted_terminal_sequence
        })
    {
        return Err(AdapterError::InvalidProtocolHistory);
    }
    let mut replay = accepted.to_vec();
    replay.extend(frames);
    let bytes = replay
        .iter()
        .try_fold(0usize, |sum, frame| sum.checked_add(frame.payload.len()))
        .ok_or(AdapterError::ReplayOverflow)?;
    if replay.len() > MAX_REPLAY_FRAMES || bytes > MAX_REPLAY_BYTES {
        return Err(AdapterError::ReplayOverflow);
    }
    Ok(replay)
}

#[derive(Clone, Copy)]
struct KeyboardKey {
    label: &'static str,
    edit: TextInputEdit,
    rect: Rect,
}

fn keyboard_keys() -> Vec<KeyboardKey> {
    let mut keys = Vec::with_capacity(27);
    for (row, labels, start_x, width) in [
        (0, "qwertyuiop", 6.0, 29.0),
        (1, "asdfghjkl", 17.0, 30.0),
        (2, "zxcvbnm", 16.0, 30.0),
    ] {
        for (index, character) in labels.chars().enumerate() {
            keys.push(KeyboardKey {
                label: match character {
                    'q' => "Q",
                    'w' => "W",
                    'e' => "E",
                    'r' => "R",
                    't' => "T",
                    'y' => "Y",
                    'u' => "U",
                    'i' => "I",
                    'o' => "O",
                    'p' => "P",
                    'a' => "A",
                    's' => "S",
                    'd' => "D",
                    'f' => "F",
                    'g' => "G",
                    'h' => "H",
                    'j' => "J",
                    'k' => "K",
                    'l' => "L",
                    'z' => "Z",
                    'x' => "X",
                    'c' => "C",
                    'v' => "V",
                    'b' => "B",
                    'n' => "N",
                    'm' => "M",
                    _ => "?",
                },
                edit: TextInputEdit::Insert(character),
                rect: Rect::new(
                    start_x + index as f32 * (width + 2.0),
                    3.0 + row as f32 * 30.0,
                    width,
                    26.0,
                ),
            });
        }
    }
    keys.push(KeyboardKey {
        label: "DEL",
        edit: TextInputEdit::Delete,
        rect: Rect::new(242.0, 63.0, 62.0, 26.0),
    });
    keys
}

fn keyboard_key_at(x: f32, y: f32) -> Option<TextInputEdit> {
    keyboard_keys()
        .into_iter()
        .rev()
        .find(|key| key.rect.contains(x, y))
        .map(|key| key.edit)
}

#[cfg(test)]
mod tests {
    use expose_input::{InputEvent, PointerEvent};

    use super::*;

    fn ownership() -> Ownership {
        Ownership {
            app: super::super::AppOwnerId(1),
            root: super::super::RootId(2),
            surface: SurfaceId(10),
            generation: super::super::Generation(3),
        }
    }

    fn projection(focused: bool, value: &str, sequence: u64) -> NormalizedTextInputProjection {
        let root = ViewId(1);
        let title = ViewId(2);
        let field = ViewId(4);
        let status = ViewId(5);
        let focus = HandlerId(10 + sequence as u32 * 2);
        let change = HandlerId(11 + sequence as u32 * 2);
        let status_text = if focused {
            "Editing: keyboard ready"
        } else {
            "Tap the field to edit"
        };
        NormalizedTextInputProjection {
            ownership: ownership(),
            stage: if sequence == 1 {
                ProjectionStage::Ready
            } else {
                ProjectionStage::Interactive
            },
            value: value.into(),
            focused,
            observation_producer_sequence: sequence,
            terminal_producer_sequence: sequence + 1,
            acknowledged_host_sequence: sequence.saturating_sub(1),
            root_view: root,
            title_view: title,
            field_view: field,
            status_view: status,
            title_rect: Rect::new(16.0, 16.0, 288.0, 24.0),
            field_rect: Rect::new(16.0, 48.0, 288.0, 48.0),
            status_rect: Rect::new(16.0, 104.0, 288.0, 20.0),
            placeholder: "Type a name".into(),
            status: status_text.into(),
            focus_handler: focus,
            change_handler: change,
            semantics: vec![
                NormalizedSemanticNode {
                    view_id: root,
                    parent: None,
                    role: SemanticRole::Group,
                    label: None,
                    actions: vec![],
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: title,
                    parent: Some(root),
                    role: SemanticRole::Text,
                    label: Some("Name".into()),
                    actions: vec![],
                    handler: None,
                },
                NormalizedSemanticNode {
                    view_id: field,
                    parent: Some(root),
                    role: SemanticRole::Group,
                    label: Some("Short Latin name".into()),
                    actions: vec![SemanticAction::Focus],
                    handler: Some(focus),
                },
                NormalizedSemanticNode {
                    view_id: status,
                    parent: Some(root),
                    role: SemanticRole::Text,
                    label: Some(status_text.into()),
                    actions: vec![],
                    handler: None,
                },
            ],
        }
    }

    fn frame(kind: ProtocolFrameKind, sequence: u64, ack: u64) -> ReplayFrame {
        ReplayFrame {
            kind,
            generation: ownership().generation,
            producer_sequence: sequence,
            acknowledged_host_sequence: ack,
            payload_schema: "exact-native-protocol-v0".into(),
            payload: vec![sequence as u8],
        }
    }

    #[test]
    fn focus_shows_keyboard_and_key_intents_edit_the_controlled_value() {
        let mut adapter = TextInputAdapter::new(ownership(), Viewport::new(320.0, 240.0)).unwrap();
        let token = adapter
            .stage_initial(
                projection(false, "", 1),
                vec![frame(ProtocolFrameKind::FullSnapshot, 1, 0)],
            )
            .unwrap();
        adapter.publish(token).unwrap();
        assert_eq!(adapter.readback().surface_count, 1);

        let _ = adapter.begin_pointer_event(InputEvent::Pointer(PointerEvent {
            x: 32.0,
            y: 60.0,
            phase: PointerPhase::Down,
        }));
        let focus = adapter
            .begin_pointer_event(InputEvent::Pointer(PointerEvent {
                x: 32.0,
                y: 60.0,
                phase: PointerPhase::Up,
            }))
            .unwrap();
        assert_eq!(focus.edit(), TextInputEdit::Focus);
        adapter
            .mark_dispatched(
                &focus,
                NormalizedActionDispatch {
                    root_id: EXACT_TEXT_INPUT_ROOT_ID.into(),
                    generation: 3,
                    test_id: EXACT_TEXT_INPUT_FOCUS_HANDLER_KEY.into(),
                    handler_id: focus.handler().0,
                    handler_projection_ordinal: 1,
                    correlation_id: focus.correlation_id().into(),
                    host_sequence: 1,
                },
            )
            .unwrap();
        let update = adapter
            .stage_update(
                projection(true, "", 3),
                vec![frame(ProtocolFrameKind::Incremental, 3, 1)],
            )
            .unwrap();
        adapter.publish(update.into_token()).unwrap();
        assert_eq!(adapter.readback().surface_count, 2);

        let _ = adapter.begin_pointer_event(InputEvent::Pointer(PointerEvent {
            x: 25.0,
            y: KEYBOARD_SURFACE_Y + 36.0,
            phase: PointerPhase::Down,
        }));
        let insert_a = adapter
            .begin_pointer_event(InputEvent::Pointer(PointerEvent {
                x: 25.0,
                y: KEYBOARD_SURFACE_Y + 36.0,
                phase: PointerPhase::Up,
            }))
            .unwrap();
        assert_eq!(insert_a.edit(), TextInputEdit::Insert('a'));
        assert_eq!(insert_a.next_value(), "a");
    }
}
