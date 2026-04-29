# Agent Instructions

This project uses **Linked Literate Programming (LLP)** as defined in [LLP 0000](./llp/0000-linked-literate-programming.explainer.md). Read that document before making substantial changes.

## LLP documents

- LLP documents live in `llp/` and follow the numbering convention `NNNN-slug.type.md` (e.g. `0001-foo.guide.md`, `0003-bar.research.md`).
- When creating a new LLP, use the next available number and include the standard metadata header (`Type`, `Status`, `Systems`, `Author`, `Date`; optional `Role`, `Revised`, `Related`).
- Standard types: **RFC**, **Spec**, **Decision**, **Plan**, **Explainer**, **Principle**, **Guide**, **Issue**, **Research**. You may define others if none of these fit.
- RFCs (and optionally Specs/Plans) follow the multi-model review process defined in [LLP 0001](./llp/0001-rfc-process.guide.md). They use the expanded lifecycle: `Draft` -> `Review` -> `Accepted` -> `Active`.
- LLP documents are living documents. Update them when the system evolves. If an LLP is historical but still useful, move it under `llp/tombstones/` and mark it `Tombstoned`. Don't leave stale docs around unmarked.

## @ref annotations

- When writing or modifying code that implements a non-obvious design decision documented in an LLP, add an `@ref` annotation: `// @ref LLP NNNN#section — short gloss`
- When modifying code that already carries a `@ref`, check that the referenced section still applies. Update or remove it if not.
- Don't annotate mechanically. A reference should tell you something you wouldn't know from reading only the code and filename.

## Working on this project

- Read relevant LLP documents before implementing features or fixing bugs in the areas they cover.
- Before work involving physical machines, phones, `adb`, `fastboot`, Windows bench scripts, Tailscale hosts, or Hetzner builders, read [LLP 0126](./llp/0126-machine-and-device-landscape.guide.md). It maps the available Macs, Windows/Linux hosts, cloud builders, attached phones, SSH access paths, and serial-pinning rules.
- If you make a design decision worth documenting, write or update an LLP for it.
- Prefer updating an existing LLP over creating a new one when the topic is already covered.

## Git workflow

- Default to working directly on `main`.
- Do not create a new branch unless the user explicitly asks for one or there is a strong reason to do so.
- Worktrees are acceptable when doing substantial parallel work, but they are not the default workflow.
- By default, keep advancing `main` and push `main` to GitHub regularly rather than staging work on long-lived branches.
