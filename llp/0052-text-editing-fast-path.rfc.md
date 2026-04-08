# LLP 0052: Text Editing Fast Path

**Type:** RFC
**Status:** Draft
**Systems:** Input, Runtime, SDK, Performance
**Author:** Charlie Cheever / Codex
**Date:** 2026-04-08
**Related:** LLP 0006, LLP 0010, LLP 0014, LLP 0030, LLP 0031, LLP 0037

## Summary

This RFC proposes a dedicated fast path for text editing in Expose. The core idea is that editable text should not pay the full general-purpose UI update pipeline for every keystroke, caret move, or selection change.

The fast path should provide:

- stable native editor identities
- incremental shaping and relayout around the caret
- tight integration with the keyboard protocol from LLP 0014
- compositor-aware handling for caret, selection handles, and magnification surfaces

Typing quality is one of the quickest ways users judge whether a phone feels premium. Expose should treat it accordingly.

## Motivation

General UI runtimes are often good enough for ordinary display updates but too expensive for text editing's hot loop:

- key down
- editor mutation
- text shaping
- layout
- caret and selection update
- visible echo

If too much of that work runs through generic reconciliation, the keyboard can feel late even when the rendering stack is otherwise solid.

## Design

### Product goals

1. Text echo should feel immediate and stable.
2. Caret movement and selection dragging should not hitch under moderate app load.
3. Composition-heavy languages must remain correct, not merely fast.

### Editor node model

Editable fields should map to stable editor nodes with long-lived identities. Those nodes maintain hot-path session state for:

- text storage
- selection state
- composition state
- shaped-run cache
- incremental layout metadata

This prevents full teardown and rebuild on every edit.

### State authority and precedence

This RFC must fit the authority model already defined in LLP 0014 rather than creating a second editor architecture.

Rules:

1. **The app's editor model remains the canonical semantic and durable source of truth.**
2. **The Input Method Manager remains the authoritative sequencer for focused-session edit ordering, rebasing, and conflict handling.**
3. **The fast-path editor node is a derived, sequence-numbered working mirror used for immediate visible editing behavior.** It may lead app commits briefly for latency reasons, but it does not supersede app semantics.
4. **Keyboards and input sources propose operations; they never own canonical text state.**
5. **If the fast-path mirror diverges irreconcilably from the app's committed state, the app's state wins and the editor node resets to it.**

In other words: immediate echo may be fast-path, but semantic authority still flows app -> Input Method Manager sequencing -> fast-path mirror, with the keyboard as an operation source rather than a document owner.

### Incremental layout

Most edits only affect a small region around the caret. The system should:

- reshape only affected runs
- relayout only the necessary span and line neighborhood
- preserve global editor state where possible

This is especially important for long documents, chat composers, and notes.

### UI surfaces

The following elements should be treated as hot-path surfaces:

- caret blink and motion
- selection handles
- text loupe or magnifier if Expose ships one
- marked text and composition highlights

These do not all need to be compositor-owned, but they should all avoid waiting on unrelated app updates.

### IME and composition handling

Composition-heavy input methods (CJK, Indic scripts, voice dictation, autocorrect) are an architectural concern, not just a measurement target. The fast path must handle:

- **Marked text regions** that may span multiple characters and change unpredictably as the user continues typing. These regions need incremental reshaping without triggering full-field relayout.
- **Composition commit and cancel.** When a composition commits, the editor node should replace the marked region atomically and reshape only the affected runs. Cancel should restore the pre-composition state without a visible flash.
- **Candidate window coordination.** The candidate or suggestion UI must track caret position through the fast path's layout data, not through a separate slow-path query.
- **Multi-stage composition** (e.g., pinyin to character to phrase) where intermediate states are tentative and should not trigger app-side validation or formatting hooks until commit.

The fast path should never assume single-character insertion. Its incremental layout model must treat variable-length composition regions as first-class edit operations.

### Integration with the keyboard

The editor fast path should sit directly behind LLP 0014's text input protocol so that:

- keystrokes become editor transactions quickly
- selection and cursor state round-trip cheaply
- app-side validation and formatting can still exist without constantly redoing full editor state
- composition, autocorrect undo, and programmatic edits keep using LLP 0014's sequence-numbered conflict model rather than a parallel edit protocol

### Public SDK shape

Expose should offer a high-quality default text editor primitive. Apps that use it should get the fast path automatically. Custom editors can exist, but they should not be the only way to get good typing feel.

### Measurement

Expose should add benchmarks for:

- key down to visible character
- selection drag latency
- large-document editing under load
- IME composition stability and latency

## Alternatives considered

### Rely on the general React or scene-graph pipeline

Rejected. It may be acceptable for static text, but editable text is a hot path that deserves special treatment.

### Native fast path only for first-party apps

Rejected. That would violate the public-platform discipline from LLP 0004.

### IME-driven rendering where the keyboard process owns text echo

Rejected. Having the keyboard own visible text echo would break app ownership of editor state and complicate rich text, validation, custom formatting, and accessibility. The keyboard is an operation source (LLP 0014); the app and its editor node own canonical state and rendering.

## Implementation plan

### Phase 1

- Define stable editor nodes and editor transaction plumbing.
- Prototype incremental shaping and relayout around the caret.

### Phase 2

- Integrate with selection handles and composition UI.
- Benchmark against chat and notes fixtures.

### Phase 3

- Expose the polished editor primitive through the public SDK.
- Investigate richer document-editing scenarios beyond single-field entry.

## Open questions

1. How much of the editor state should live in the app runtime versus a native editor service?
2. Which APIs are necessary for rich text without ruining the fast path?
3. How should custom editors participate when they diverge from the standard primitive?
