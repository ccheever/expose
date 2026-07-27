# LLP 0151 Ubuntu Exact presenter correction — Codex implementation review

- **Family:** Codex / GPT
- **Provider/runtime:** fresh read-only Codex subagent in the shared Expose
  workspace
- **Date:** 2026-07-26
- **Scope:** the retained LLP 0150 presenter-install and failure-finalizer root
  causes; no authority/namespace successor binding in this review
- **Runner candidate:** Git blob
  `7c8d13fe0d41e1bf9cdb2ae153d4be50eaf96c5c`, SHA-256
  `66d5339ec260542480bf9dd485b5da3e965f464f6ea629a3be93b73923c34658`,
  430,011 bytes
- **Test candidate:** Git blob
  `6f8072cc68dc45600f34398f24d741856d368a05`, SHA-256
  `bddad434b4da339ada1c05f9cedac832c9e945b029cf50852bcab153f8604923`,
  261,722 bytes
- **Verdict:** **READY**

## Findings

No blocking, material, or minor finding.

The reviewer verified that:

- `APT::Sandbox::User=root` appears exactly once in both the fixed simulation
  and installation argv while the private-network, AF_UNIX, empty-source,
  no-download, and `NoNewPrivileges` boundaries remain;
- the closed failure-artifact role map covers all 16 admitted v1
  process-artifact names;
- every role binds both its exact unit suffix and its intended `root` or
  `ccheever` user;
- unknown artifacts, wrong users, and wrong suffixes fail closed;
- existing v1 evidence fields, artifact names, formats, receipt shape, and
  non-credit fields are unchanged; and
- the positive retained root-package failure and the adversarial fixtures are
  adequate.

The reviewer independently ran Python compilation, scoped diff checking, and
the complete runner suite: 188 tests passed. It made no edit, commit, remote
call, package change, or device action.

This READY covers the narrow root-cause correction only. A fresh execution
must additionally bind LLP 0151's distinct routine-successor authority and
namespace; it must not reuse LLP 0150's consumed execution identity.
