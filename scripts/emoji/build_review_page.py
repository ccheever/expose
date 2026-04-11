#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from emoji_pipeline import write_json_file


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a self-contained HTML review page for an emoji generation run."
    )
    parser.add_argument(
        "--run-manifest",
        type=Path,
        default=None,
        help="Path to a run_manifest.json. If omitted, the latest run manifest under candidates/raw is used.",
    )
    parser.add_argument(
        "--candidates-root",
        type=Path,
        default=Path("assets/emoji/candidates/raw"),
        help="Root directory that contains generated candidate runs.",
    )
    parser.add_argument(
        "--output-html",
        type=Path,
        default=None,
        help="Where to write the HTML review page. Defaults to previews/contact-sheets/<set>/<run_id>/review.html.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=None,
        help="Where to write the JSON data used by the review page.",
    )
    return parser.parse_args()


def latest_run_manifest(candidates_root: Path) -> Path:
    manifests = sorted(candidates_root.rglob("run_manifest.json"))
    if not manifests:
        raise ValueError(f"No run_manifest.json found under {candidates_root}")
    return manifests[-1]


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def derive_outputs(run_manifest_path: Path, output_html: Optional[Path], output_json: Optional[Path]) -> Dict[str, Path]:
    run_manifest = load_json(run_manifest_path)
    set_name = run_manifest["jobs"][0]["job_id"].split("__", 1)[0] if run_manifest["jobs"] else "unknown-set"
    run_id = run_manifest["run_id"]

    default_dir = Path("assets/emoji/previews/contact-sheets") / set_name / run_id
    return {
        "html": output_html or (default_dir / "review.html"),
        "json": output_json or (default_dir / "review_data.json"),
    }


def relative_path(from_path: Path, to_path: Path) -> str:
    return os.path.relpath(to_path.resolve(), start=from_path.resolve().parent)


def load_jobs_lookup(run_manifest: Dict[str, Any], run_manifest_path: Path) -> Dict[str, Dict[str, Any]]:
    jobs_jsonl_path = Path(run_manifest["jobs_jsonl"])
    if not jobs_jsonl_path.is_absolute():
        jobs_jsonl_path = (repo_root() / jobs_jsonl_path).resolve()

    lookup: Dict[str, Dict[str, Any]] = {}
    with jobs_jsonl_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            job = json.loads(line)
            lookup[job["job_id"]] = job
    return lookup


def collect_candidate_images(job_output_dir: Path, html_output_path: Path) -> List[Dict[str, Any]]:
    result_json_path = job_output_dir / "job_result.json"
    images: List[Dict[str, Any]] = []

    if result_json_path.exists():
        result_payload = load_json(result_json_path)
        for image in result_payload.get("images", []):
            image_path = Path(image["path"])
            if not image_path.is_absolute():
                image_path = (job_output_dir / image_path.name).resolve()
            images.append(
                {
                    "index": image["index"],
                    "path": relative_path(html_output_path, image_path),
                    "bytes": image.get("bytes"),
                    "revised_prompt": image.get("revised_prompt"),
                    "filename": image_path.name,
                }
            )
        return images

    for index, image_path in enumerate(sorted(job_output_dir.glob("candidate-*.*")), start=1):
        images.append(
            {
                "index": index,
                "path": relative_path(html_output_path, image_path),
                "bytes": image_path.stat().st_size,
                "revised_prompt": None,
                "filename": image_path.name,
            }
        )
    return images


def build_review_data(run_manifest_path: Path, html_output_path: Path) -> Dict[str, Any]:
    run_manifest = load_json(run_manifest_path)
    jobs_lookup = load_jobs_lookup(run_manifest, run_manifest_path)
    project_root = repo_root()

    jobs: List[Dict[str, Any]] = []
    directions = set()
    buckets = set()

    for job_stub in run_manifest.get("jobs", []):
        full_job = jobs_lookup.get(job_stub["job_id"])
        if full_job is None:
            continue

        output_dir = Path(job_stub["output_dir"])
        if not output_dir.is_absolute():
            output_dir = (project_root / output_dir).resolve()
        images = collect_candidate_images(output_dir, html_output_path)
        directions.add(full_job["style_direction_slug"])
        buckets.add(full_job["bucket"])

        jobs.append(
            {
                "job_id": full_job["job_id"],
                "style_direction_slug": full_job["style_direction_slug"],
                "style_direction_name": full_job["style_direction_name"],
                "style_direction_thesis": full_job["style_direction_thesis"],
                "emoji_id": full_job["emoji_id"],
                "unicode_sequence": full_job["unicode_sequence"],
                "emoji": full_job["emoji"],
                "short_name": full_job["short_name"],
                "bucket": full_job["bucket"],
                "role": full_job["role"],
                "why_included": full_job["why_included"],
                "must_pass": full_job["must_pass"],
                "priority_tier": full_job["priority_tier"],
                "priority_rank": full_job["priority_rank"],
                "semantic_brief": full_job.get("semantic_brief", ""),
                "prompt": full_job["prompt"],
                "negative_prompt": full_job["negative_prompt"],
                "review_sizes_px": full_job["review_sizes_px"],
                "candidate_count": len(images),
                "images": images,
                "output_dir": str(output_dir),
            }
        )

    return {
        "version": 1,
        "run": {
            "run_id": run_manifest["run_id"],
            "mode": run_manifest["mode"],
            "created_at_utc": run_manifest["created_at_utc"],
            "selected_job_count": run_manifest["selected_job_count"],
            "generation_config": run_manifest["generation_config"],
            "filters": run_manifest["filters"],
        },
        "summary": {
            "job_count": len(jobs),
            "jobs_with_images": len([job for job in jobs if job["images"]]),
            "jobs_without_images": len([job for job in jobs if not job["images"]]),
            "direction_count": len(directions),
            "bucket_count": len(buckets),
            "directions": sorted(directions),
            "buckets": sorted(buckets),
        },
        "jobs": jobs,
    }


def build_html(review_data: Dict[str, Any]) -> str:
    title = f"Exposure Emoji Review {review_data['run']['run_id']}"
    escaped_title = html.escape(title)
    embedded_json = json.dumps(review_data, ensure_ascii=False)

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escaped_title}</title>
  <style>
    :root {{
      --bg: #f4eee8;
      --panel: #fffaf6;
      --ink: #241d18;
      --muted: #6e6258;
      --line: #dbcfc4;
      --accent: #d4693f;
      --accent-soft: #f7d7c8;
      --ok: #2d7c52;
      --warn: #9a6a16;
      --bad: #97463d;
      --shadow: 0 8px 30px rgba(61, 43, 27, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background:
        radial-gradient(circle at top left, rgba(212, 105, 63, 0.12), transparent 28rem),
        linear-gradient(180deg, #fbf6f1 0%, var(--bg) 100%);
      color: var(--ink);
    }}
    header {{
      padding: 28px 28px 18px;
      border-bottom: 1px solid var(--line);
      position: sticky;
      top: 0;
      backdrop-filter: blur(10px);
      background: rgba(251, 246, 241, 0.92);
      z-index: 10;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: 26px;
      line-height: 1.15;
    }}
    .subhead {{
      color: var(--muted);
      font-size: 14px;
      margin-bottom: 16px;
    }}
    .toolbar {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
      align-items: end;
    }}
    .control label {{
      display: block;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 6px;
    }}
    .control select,
    .control input,
    .control textarea,
    .button {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 12px;
      background: white;
      color: var(--ink);
      padding: 10px 12px;
      font: inherit;
    }}
    .button {{
      cursor: pointer;
      background: var(--panel);
      text-align: center;
    }}
    .button:hover {{
      border-color: var(--accent);
    }}
    .summary-grid {{
      margin-top: 14px;
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .summary-chip {{
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 7px 10px;
      background: rgba(255, 255, 255, 0.72);
      font-size: 12px;
      color: var(--muted);
    }}
    main {{
      padding: 24px 20px 40px;
      max-width: 1600px;
      margin: 0 auto;
    }}
    .jobs {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
      gap: 18px;
    }}
    .job-card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 20px;
      box-shadow: var(--shadow);
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }}
    .job-head {{
      padding: 18px 18px 12px;
      border-bottom: 1px solid rgba(219, 207, 196, 0.7);
    }}
    .job-title {{
      margin: 0 0 8px;
      font-size: 22px;
      display: flex;
      gap: 10px;
      align-items: baseline;
      flex-wrap: wrap;
    }}
    .job-title .emoji {{
      font-size: 30px;
    }}
    .chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 10px;
    }}
    .chip {{
      border-radius: 999px;
      padding: 5px 9px;
      font-size: 11px;
      border: 1px solid var(--line);
      color: var(--muted);
      background: white;
    }}
    .job-meta {{
      display: grid;
      gap: 8px;
      font-size: 13px;
      color: var(--muted);
    }}
    .job-meta strong {{
      color: var(--ink);
      font-weight: 600;
    }}
    .candidate-grid {{
      display: grid;
      gap: 14px;
      padding: 16px 18px;
    }}
    .candidate-card {{
      border: 1px solid var(--line);
      border-radius: 16px;
      background: white;
      padding: 12px;
    }}
    .candidate-card.selected {{
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(212, 105, 63, 0.14);
    }}
    .candidate-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
    }}
    .candidate-head label {{
      font-size: 13px;
      font-weight: 600;
      display: flex;
      gap: 8px;
      align-items: center;
    }}
    .candidate-large {{
      background:
        linear-gradient(45deg, rgba(219, 207, 196, 0.5) 25%, transparent 25%, transparent 75%, rgba(219, 207, 196, 0.5) 75%),
        linear-gradient(45deg, rgba(219, 207, 196, 0.5) 25%, transparent 25%, transparent 75%, rgba(219, 207, 196, 0.5) 75%);
      background-position: 0 0, 8px 8px;
      background-size: 16px 16px;
      border-radius: 14px;
      min-height: 196px;
      display: grid;
      place-items: center;
      overflow: hidden;
    }}
    .candidate-large img {{
      max-width: 100%;
      max-height: 220px;
      object-fit: contain;
    }}
    .preview-strip {{
      display: flex;
      gap: 10px;
      margin-top: 12px;
      flex-wrap: wrap;
    }}
    .preview-pill {{
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 8px;
      min-width: 64px;
      text-align: center;
      background: #fffaf7;
      font-size: 11px;
      color: var(--muted);
    }}
    .preview-pill img {{
      display: block;
      margin: 0 auto 6px;
      object-fit: contain;
    }}
    .job-controls {{
      padding: 0 18px 18px;
      display: grid;
      gap: 10px;
    }}
    .decision-row {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }}
    .notes {{
      min-height: 78px;
      resize: vertical;
    }}
    .empty {{
      padding: 14px;
      border: 1px dashed var(--line);
      border-radius: 14px;
      color: var(--muted);
      background: rgba(255,255,255,0.55);
      font-size: 13px;
    }}
    .footer-note {{
      margin-top: 18px;
      color: var(--muted);
      font-size: 12px;
    }}
    @media (max-width: 700px) {{
      header {{
        padding: 20px 16px 16px;
      }}
      main {{
        padding: 16px 12px 32px;
      }}
      .decision-row {{
        grid-template-columns: 1fr;
      }}
    }}
  </style>
</head>
<body>
  <script id="review-data" type="application/json">{embedded_json}</script>
  <header>
    <h1>{escaped_title}</h1>
    <div class="subhead" id="subhead"></div>
    <div class="toolbar">
      <div class="control">
        <label for="direction-filter">Direction</label>
        <select id="direction-filter"></select>
      </div>
      <div class="control">
        <label for="bucket-filter">Bucket</label>
        <select id="bucket-filter"></select>
      </div>
      <div class="control">
        <label for="decision-filter">Decision</label>
        <select id="decision-filter">
          <option value="all">All</option>
          <option value="unreviewed">Unreviewed</option>
          <option value="accept">Accept</option>
          <option value="reject">Reject</option>
          <option value="regenerate">Regenerate</option>
          <option value="needs-edit">Needs edit</option>
        </select>
      </div>
      <div class="control">
        <label for="search-filter">Search</label>
        <input id="search-filter" type="search" placeholder="emoji, name, role, job id">
      </div>
      <button class="button" id="export-review" type="button">Export Review JSON</button>
      <label class="button" for="import-review">Import Review JSON</label>
      <input id="import-review" type="file" accept="application/json" style="display:none">
      <button class="button" id="clear-review" type="button">Clear Local Decisions</button>
    </div>
    <div class="summary-grid" id="summary-grid"></div>
  </header>
  <main>
    <div class="jobs" id="jobs"></div>
    <div class="footer-note">
      Decisions are stored locally in your browser for this run. Export the review JSON if you want a portable record.
    </div>
  </main>
  <script>
    const reviewData = JSON.parse(document.getElementById('review-data').textContent);
    const storageKey = `expose-emoji-review::${{reviewData.run.run_id}}`;
    let reviewState = loadState();

    const jobsEl = document.getElementById('jobs');
    const summaryGridEl = document.getElementById('summary-grid');
    const subheadEl = document.getElementById('subhead');
    const directionFilterEl = document.getElementById('direction-filter');
    const bucketFilterEl = document.getElementById('bucket-filter');
    const decisionFilterEl = document.getElementById('decision-filter');
    const searchFilterEl = document.getElementById('search-filter');
    const exportButtonEl = document.getElementById('export-review');
    const importInputEl = document.getElementById('import-review');
    const clearButtonEl = document.getElementById('clear-review');

    subheadEl.textContent = [
      `mode=${{reviewData.run.mode}}`,
      `jobs=${{reviewData.summary.job_count}}`,
      `with-images=${{reviewData.summary.jobs_with_images}}`,
      `created=${{reviewData.run.created_at_utc}}`
    ].join('  ·  ');

    populateSelect(directionFilterEl, 'All directions', reviewData.summary.directions);
    populateSelect(bucketFilterEl, 'All buckets', reviewData.summary.buckets);

    directionFilterEl.addEventListener('change', render);
    bucketFilterEl.addEventListener('change', render);
    decisionFilterEl.addEventListener('change', render);
    searchFilterEl.addEventListener('input', render);
    exportButtonEl.addEventListener('click', exportReview);
    clearButtonEl.addEventListener('click', clearReview);
    importInputEl.addEventListener('change', importReview);

    render();

    function populateSelect(el, defaultLabel, values) {{
      el.innerHTML = '';
      const all = document.createElement('option');
      all.value = 'all';
      all.textContent = defaultLabel;
      el.appendChild(all);
      for (const value of values) {{
        const option = document.createElement('option');
        option.value = value;
        option.textContent = value;
        el.appendChild(option);
      }}
    }}

    function loadState() {{
      try {{
        return JSON.parse(localStorage.getItem(storageKey)) || {{}};
      }} catch (error) {{
        return {{}};
      }}
    }}

    function persistState() {{
      localStorage.setItem(storageKey, JSON.stringify(reviewState));
    }}

    function getJobState(jobId) {{
      return reviewState[jobId] || {{ decision: '', selected_candidate: '', notes: '' }};
    }}

    function setJobState(jobId, nextState) {{
      reviewState[jobId] = {{
        ...getJobState(jobId),
        ...nextState,
        updated_at: new Date().toISOString()
      }};
      persistState();
      renderSummary();
    }}

    function activeJobs() {{
      const direction = directionFilterEl.value;
      const bucket = bucketFilterEl.value;
      const decision = decisionFilterEl.value;
      const query = searchFilterEl.value.trim().toLowerCase();

      return reviewData.jobs.filter((job) => {{
        const state = getJobState(job.job_id);
        const decisionValue = state.decision || 'unreviewed';
        if (direction !== 'all' && job.style_direction_slug !== direction) return false;
        if (bucket !== 'all' && job.bucket !== bucket) return false;
        if (decision !== 'all' && decisionValue !== decision) return false;
        if (!query) return true;
        const haystack = [
          job.emoji,
          job.short_name,
          job.role,
          job.bucket,
          job.style_direction_slug,
          job.job_id
        ].join(' ').toLowerCase();
        return haystack.includes(query);
      }});
    }}

    function renderSummary() {{
      const decisions = {{ unreviewed: 0, accept: 0, reject: 0, regenerate: 0, 'needs-edit': 0 }};
      for (const job of reviewData.jobs) {{
        const state = getJobState(job.job_id);
        decisions[state.decision || 'unreviewed'] += 1;
      }}

      summaryGridEl.innerHTML = '';
      const chips = [
        `total jobs: ${{reviewData.summary.job_count}}`,
        `visible jobs: ${{activeJobs().length}}`,
        `jobs with images: ${{reviewData.summary.jobs_with_images}}`,
        `accept: ${{decisions.accept}}`,
        `reject: ${{decisions.reject}}`,
        `regenerate: ${{decisions.regenerate}}`,
        `needs edit: ${{decisions['needs-edit']}}`,
        `unreviewed: ${{decisions.unreviewed}}`
      ];
      for (const label of chips) {{
        const chip = document.createElement('div');
        chip.className = 'summary-chip';
        chip.textContent = label;
        summaryGridEl.appendChild(chip);
      }}
    }}

    function render() {{
      renderSummary();
      jobsEl.innerHTML = '';

      for (const job of activeJobs()) {{
        jobsEl.appendChild(renderJob(job));
      }}
    }}

    function renderJob(job) {{
      const state = getJobState(job.job_id);
      const card = document.createElement('article');
      card.className = 'job-card';

      const mustPass = job.must_pass.map((item) => `<span class="chip">${{escapeHtml(item)}}</span>`).join('');
      const imagesMarkup = job.images.length
        ? job.images.map((image) => renderCandidate(job, image, state)).join('')
        : `<div class="empty">No candidate images found yet for this job. Run live generation, then rebuild the review page.</div>`;

      card.innerHTML = `
        <div class="job-head">
          <h2 class="job-title"><span class="emoji">${{escapeHtml(job.emoji)}}</span><span>${{escapeHtml(job.short_name)}}</span></h2>
          <div class="chips">
            <span class="chip">${{escapeHtml(job.style_direction_name)}}</span>
            <span class="chip">${{escapeHtml(job.bucket)}}</span>
            <span class="chip">${{escapeHtml(job.priority_tier || 'no-tier')}}</span>
            <span class="chip">candidates: ${{job.candidate_count}}</span>
          </div>
          <div class="job-meta">
            <div><strong>Role:</strong> ${{escapeHtml(job.role)}}. ${{escapeHtml(job.why_included)}}</div>
            <div><strong>Must pass:</strong> <span class="chips">${{mustPass}}</span></div>
            <div><strong>Brief:</strong> ${{escapeHtml(job.semantic_brief || '')}}</div>
            <div><strong>Direction thesis:</strong> ${{escapeHtml(job.style_direction_thesis)}}</div>
            <div><strong>Job ID:</strong> <code>${{escapeHtml(job.job_id)}}</code></div>
          </div>
        </div>
        <div class="candidate-grid">${{imagesMarkup}}</div>
        <div class="job-controls">
          <div class="decision-row">
            <div class="control">
              <label>Decision</label>
              <select data-job-id="${{escapeHtml(job.job_id)}}" data-field="decision">
                <option value="">Unreviewed</option>
                <option value="accept" ${{state.decision === 'accept' ? 'selected' : ''}}>Accept</option>
                <option value="reject" ${{state.decision === 'reject' ? 'selected' : ''}}>Reject</option>
                <option value="regenerate" ${{state.decision === 'regenerate' ? 'selected' : ''}}>Regenerate</option>
                <option value="needs-edit" ${{state.decision === 'needs-edit' ? 'selected' : ''}}>Needs edit</option>
              </select>
            </div>
            <div class="control">
              <label>Selected candidate</label>
              <select data-job-id="${{escapeHtml(job.job_id)}}" data-field="selected_candidate">
                <option value="">None</option>
                ${{job.images.map((image) => `<option value="${{image.index}}" ${{String(state.selected_candidate) === String(image.index) ? 'selected' : ''}}>candidate-${{String(image.index).padStart(2, '0')}}</option>`).join('')}}
              </select>
            </div>
          </div>
          <div class="control">
            <label>Notes</label>
            <textarea class="notes" data-job-id="${{escapeHtml(job.job_id)}}" data-field="notes" placeholder="What works? What failed? Should this regenerate or needs-edit?">${{escapeHtml(state.notes || '')}}</textarea>
          </div>
        </div>
      `;

      for (const input of card.querySelectorAll('[data-field]')) {{
        input.addEventListener('change', onStateInput);
        input.addEventListener('input', onStateInput);
      }}

      return card;
    }}

    function renderCandidate(job, image, state) {{
      const selected = String(state.selected_candidate) === String(image.index);
      const revisedPrompt = image.revised_prompt ? `<div class="job-meta" style="margin-top:10px"><div><strong>Revised prompt:</strong> ${{escapeHtml(image.revised_prompt)}}</div></div>` : '';
      return `
        <div class="candidate-card ${{selected ? 'selected' : ''}}">
          <div class="candidate-head">
            <label>
              <input type="radio" name="candidate-${{escapeHtml(job.job_id)}}" value="${{image.index}}" data-job-id="${{escapeHtml(job.job_id)}}" data-field="selected_candidate" ${{selected ? 'checked' : ''}}>
              candidate-${{String(image.index).padStart(2, '0')}}
            </label>
            <span class="chip">${{escapeHtml(image.filename)}}</span>
          </div>
          <div class="candidate-large">
            <img src="${{escapeHtml(image.path)}}" alt="${{escapeHtml(job.short_name)}} candidate ${{image.index}}">
          </div>
          <div class="preview-strip">
            ${{job.review_sizes_px.map((size) => `
              <div class="preview-pill">
                <img src="${{escapeHtml(image.path)}}" alt="" width="${{size}}" height="${{size}}">
                <div>${{size}}px</div>
              </div>
            `).join('')}}
          </div>
          ${{revisedPrompt}}
        </div>
      `;
    }}

    function onStateInput(event) {{
      const target = event.target;
      const jobId = target.dataset.jobId;
      const field = target.dataset.field;
      if (!jobId || !field) return;
      setJobState(jobId, {{ [field]: target.value }});
      if (field === 'selected_candidate') render();
    }}

    function exportReview() {{
      const payload = {{
        version: 1,
        run_id: reviewData.run.run_id,
        exported_at_utc: new Date().toISOString(),
        state: reviewState
      }};
      const blob = new Blob([JSON.stringify(payload, null, 2)], {{ type: 'application/json' }});
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `emoji-review-${{reviewData.run.run_id}}.json`;
      link.click();
      URL.revokeObjectURL(url);
    }}

    function importReview(event) {{
      const file = event.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {{
        try {{
          const payload = JSON.parse(reader.result);
          reviewState = payload.state || {{}};
          persistState();
          render();
        }} catch (error) {{
          alert('Could not parse review JSON.');
        }}
      }};
      reader.readAsText(file);
      event.target.value = '';
    }}

    function clearReview() {{
      if (!confirm('Clear all local review state for this run?')) return;
      reviewState = {{}};
      persistState();
      render();
    }}

    function escapeHtml(value) {{
      return String(value)
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');
    }}
  </script>
</body>
</html>
"""


# @ref LLP 0097#review-protocol — Review should happen in short bursts against
# pre-filtered candidate sets, with accept/reject/regenerate/needs-edit decisions.
def main() -> int:
    args = parse_args()
    run_manifest_path = args.run_manifest or latest_run_manifest(args.candidates_root)
    outputs = derive_outputs(run_manifest_path, args.output_html, args.output_json)
    outputs["html"].parent.mkdir(parents=True, exist_ok=True)
    outputs["json"].parent.mkdir(parents=True, exist_ok=True)

    review_data = build_review_data(run_manifest_path, outputs["html"])
    write_json_file(outputs["json"], review_data)
    outputs["html"].write_text(build_html(review_data), encoding="utf-8")

    print(f"Run manifest: {run_manifest_path}")
    print(f"Review JSON: {outputs['json']}")
    print(f"Review HTML: {outputs['html']}")
    print(
        f"Jobs: {review_data['summary']['job_count']} "
        f"(with images: {review_data['summary']['jobs_with_images']}, "
        f"without images: {review_data['summary']['jobs_without_images']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
