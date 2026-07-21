#!/usr/bin/env python3
"""LLP reference integrity checker.

@ref LLP 0138#workstream-e-restore-a-trustworthy-source-of-project-state —
mechanical gate: unresolvable `@ref LLP NNNN[#anchor]` targets in tracked
code/scripts fail the gate; LLP-to-LLP mentions and metadata-header
violations are report-only for now.

Checks:
  (a) every `@ref LLP NNNN[#anchor]` in tracked non-llp files resolves to an
      existing llp/NNNN-*.md (or llp/tombstones/NNNN-*.md), and the anchor,
      if present, matches a GitHub-slugified heading in that document.
      FAILING unless the (path, ref) pair is in allowlist.txt.
  (b) every `LLP NNNN` mention inside llp/**.md resolves to a document.
      Report-only.
  (c) llp/*.md metadata headers carry Type/Status/Date and Status is a known
      lifecycle value. Report-only.

Allowlist format (tools/llp-check/allowlist.txt): comment lines start with
'#'; entry lines are `<path> <ref>` e.g.
`scripts/foo.sh @ref LLP 0099#old-anchor`.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ALLOWLIST_PATH = Path(__file__).resolve().parent / "allowlist.txt"

VALID_STATUSES = {"Draft", "Review", "Accepted", "Active", "Superseded", "Tombstoned"}

REF_RE = re.compile(r"@ref LLP (\d{4})(?:#([A-Za-z0-9._\-]+))?")
MENTION_RE = re.compile(r"\bLLP (\d{4})\b")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
LINK_TEXT_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def github_slug(text: str, seen: dict[str, int]) -> str:
    """Approximate GitHub's heading-anchor slugification."""
    text = LINK_TEXT_RE.sub(r"\1", text)  # [text](url) -> text
    text = re.sub(r"<[^>]+>", "", text)  # strip html tags
    text = text.strip().lower()
    # keep word chars (incl. underscore), spaces, hyphens; drop the rest
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    slug = text.replace(" ", "-")
    n = seen.get(slug, 0)
    seen[slug] = n + 1
    return slug if n == 0 else f"{slug}-{n}"


def doc_headings(path: Path) -> set[str]:
    """Slugs for every heading, plus hyphen-run-collapsed variants.

    Strict GitHub slugs keep `--` where punctuation was removed between
    spaces (e.g. "Early Userspace / init_boot Gate" ->
    "early-userspace--init_boot-gate"), but hand-written @ref anchors in
    this repo collapse the runs. Accept both spellings.
    """
    slugs: set[str] = set()
    seen: dict[str, int] = {}
    in_fence = False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            slug = github_slug(m.group(2), seen)
            slugs.add(slug)
            slugs.add(re.sub(r"-{2,}", "-", slug))
    return slugs


def build_doc_index() -> dict[str, Path]:
    index: dict[str, Path] = {}
    # tombstones first so a main-dir doc with the same number wins
    for d in (REPO_ROOT / "llp" / "tombstones", REPO_ROOT / "llp"):
        if not d.is_dir():
            continue
        for p in sorted(d.glob("[0-9][0-9][0-9][0-9]-*.md")):
            index[p.name[:4]] = p
    return index


def tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    ).stdout
    return out.splitlines()


def load_allowlist() -> set[tuple[str, str]]:
    entries: set[tuple[str, str]] = set()
    if not ALLOWLIST_PATH.is_file():
        return entries
    for raw in ALLOWLIST_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            entries.add((parts[0], parts[1]))
    return entries


def is_probably_text(path: Path) -> bool:
    try:
        with open(path, "rb") as f:
            return b"\0" not in f.read(8192)
    except OSError:
        return False


def main(argv: list[str]) -> int:
    verbose = "--verbose" in argv
    index = build_doc_index()
    headings_cache: dict[str, set[str]] = {}
    allow = load_allowlist()
    allow_used: set[tuple[str, str]] = set()

    failures: list[str] = []  # gate-failing
    allowlisted: list[str] = []
    mention_violations: list[str] = []  # report-only (b)
    metadata_violations: list[str] = []  # report-only (c)
    ref_count = 0

    files = tracked_files()

    # (a) @ref integrity in tracked non-llp files
    for rel in files:
        if rel.startswith("llp/"):
            continue
        # The checker's own directory holds @ref-shaped text as data (the
        # allowlist, this scanner's docstring). Scanning it would flag those
        # data refs against the wrong path and never match an allow entry.
        if rel.startswith("tools/llp-check/"):
            continue
        p = REPO_ROOT / rel
        if not p.is_file() or not is_probably_text(p):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for m in REF_RE.finditer(line):
                ref_count += 1
                num, anchor = m.group(1), m.group(2)
                ref_str = f"@ref LLP {num}" + (f"#{anchor}" if anchor else "")
                problem = None
                doc = index.get(num)
                if doc is None:
                    problem = f"no llp/{num}-*.md exists"
                elif anchor:
                    key = doc.name
                    if key not in headings_cache:
                        headings_cache[key] = doc_headings(doc)
                    if anchor not in headings_cache[key]:
                        problem = f"no heading #{anchor} in llp/{doc.name}"
                if problem:
                    msg = f"{rel}:{lineno}: {ref_str} — {problem}"
                    if (rel, ref_str) in allow:
                        allow_used.add((rel, ref_str))
                        allowlisted.append(msg)
                    else:
                        failures.append(msg)

    # (b) LLP NNNN mentions inside llp/**.md (report-only)
    for rel in files:
        if not (rel.startswith("llp/") and rel.endswith(".md")):
            continue
        p = REPO_ROOT / rel
        for lineno, line in enumerate(
            p.read_text(encoding="utf-8", errors="replace").splitlines(), 1
        ):
            for m in MENTION_RE.finditer(line):
                if m.group(1) not in index:
                    mention_violations.append(
                        f"{rel}:{lineno}: LLP {m.group(1)} — no such document"
                    )

    # (c) metadata headers (report-only)
    for num, doc in sorted(index.items()):
        head = doc.read_text(encoding="utf-8", errors="replace")[:2000]
        fields = dict(
            re.findall(r"^[-*]?\s*\**(Type|Status|Date)\**\s*[:*]\s*\**([^*\n]+?)\**\s*$",
                       head, re.MULTILINE | re.IGNORECASE)
        )
        fields = {k.title(): v.strip() for k, v in fields.items()}
        missing = [k for k in ("Type", "Status", "Date") if k not in fields]
        rel = doc.relative_to(REPO_ROOT)
        if missing:
            metadata_violations.append(f"{rel}: missing {', '.join(missing)}")
        elif fields["Status"] not in VALID_STATUSES:
            metadata_violations.append(
                f"{rel}: nonstandard Status '{fields['Status']}'"
            )

    stale_allow = allow - allow_used

    print(f"llp-check: {len(index)} LLP documents indexed, {ref_count} @ref targets scanned")
    if failures:
        print(f"\nFAIL: {len(failures)} unresolvable @ref target(s) in code/scripts:")
        for msg in failures:
            print(f"  {msg}")
        print("  fix the ref or add an entry (with a reason comment) to "
              "tools/llp-check/allowlist.txt")
    if allowlisted:
        print(f"\nallowlisted known-broken @refs: {len(allowlisted)} "
              "(debt — see tools/llp-check/allowlist.txt)")
        if verbose:
            for msg in allowlisted:
                print(f"  {msg}")
    if stale_allow:
        print(f"\nwarning: {len(stale_allow)} stale allowlist entr(ies) no longer match anything:")
        for rel, ref in sorted(stale_allow):
            print(f"  {rel} {ref}")
    if mention_violations:
        print(f"\nreport-only: {len(mention_violations)} unresolved LLP mention(s) in llp/**.md:")
        for msg in mention_violations if verbose else mention_violations[:10]:
            print(f"  {msg}")
        if not verbose and len(mention_violations) > 10:
            print(f"  ... {len(mention_violations) - 10} more (--verbose for all)")
    if metadata_violations:
        print(f"\nreport-only: {len(metadata_violations)} metadata-header violation(s) in llp/:")
        for msg in metadata_violations if verbose else metadata_violations[:10]:
            print(f"  {msg}")
        if not verbose and len(metadata_violations) > 10:
            print(f"  ... {len(metadata_violations) - 10} more (--verbose for all)")

    if failures:
        return 1
    print("\nllp-check: OK (no unresolvable @ref targets outside the allowlist)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
