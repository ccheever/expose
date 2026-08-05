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
- Agents may use the machine fleet documented in
  `~/Dropbox/APIKeys/MACHINE_FLEET.md` to speed up development. Read that file
  for current availability, capabilities, and SSH commands. Prefer an
  appropriate remote machine when builds or tests are resource-intensive, or
  when controlled browsers, simulators, or macOS apps would steal focus and
  make the primary computer difficult to use. Account for repository state and
  platform requirements before dispatching work, and do not copy credentials
  or other secrets into the repository or logs.
- Before work involving physical machines, phones, `adb`, `fastboot`, Windows bench scripts, Tailscale hosts, or Hetzner builders, read [LLP 0126](./llp/0126-machine-and-device-landscape.guide.md). It maps the available Macs, Windows/Linux hosts, cloud builders, attached phones, SSH access paths, and serial-pinning rules.
- Prefer filesystem tickets under `issues/` over Linear for repository-scoped
  bugs, follow-ups, papercuts, and maintenance work. Use
  `issues/YYYYMMDD-slug.md` for open tickets; when resolved, record the
  resolution and move the file to `issues/closed/`. Linear is a good tracker,
  but reserve it for work that benefits from human project-management state,
  assignment, cycles, or cross-repository coordination. When a filesystem
  ticket grows into that kind of work, graduate it to Linear, record the Linear
  pointer in the file, and close the filesystem ticket rather than tracking the
  same live state in both places.
- If you make a design decision worth documenting, write or update an LLP for it.
- Prefer updating an existing LLP over creating a new one when the topic is already covered.

## Git workflow

- Default to working directly on `main`.
- Do not create a new branch unless the user explicitly asks for one or there is a strong reason to do so.
- Worktrees are acceptable when doing substantial parallel work, but they are not the default workflow.
- By default, keep advancing `main` and push `main` to GitHub regularly rather than staging work on long-lived branches.
