#!/usr/bin/env python3
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from emoji_pipeline import ensure_directories, write_json_file

OPENAI_IMAGES_ENDPOINT = "https://api.openai.com/v1/images/generations"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the exported LLP 0097 style exploration jobs against the OpenAI Image API."
    )
    parser.add_argument(
        "--jobs-jsonl",
        type=Path,
        default=Path("assets/emoji/prompts/generated/round1-style-exploration.jobs.jsonl"),
        help="JSONL file exported by export_generation_jobs.py.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=Path("assets/emoji/candidates/raw"),
        help="Root directory for generated raw candidates.",
    )
    parser.add_argument(
        "--summary-input",
        type=Path,
        default=Path("assets/emoji/prompts/generated/round1-style-exploration.summary.json"),
        help="Optional grouped summary file used for run metadata.",
    )
    parser.add_argument(
        "--direction",
        action="append",
        default=[],
        help="Only run jobs for the given style direction slug. Repeatable.",
    )
    parser.add_argument(
        "--emoji-id",
        action="append",
        default=[],
        help="Only run jobs for the given emoji id. Repeatable.",
    )
    parser.add_argument(
        "--job-id",
        action="append",
        default=[],
        help="Only run the given job id. Repeatable.",
    )
    parser.add_argument(
        "--max-jobs",
        type=int,
        default=None,
        help="Maximum number of jobs to run after filtering.",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="Stable run identifier. Defaults to a UTC timestamp-based id.",
    )
    parser.add_argument(
        "--model",
        default="gpt-image-1.5",
        help="Image model to use. Defaults to gpt-image-1.5.",
    )
    parser.add_argument(
        "--quality",
        choices=["low", "medium", "high"],
        default="medium",
        help="Image quality. Docs indicate transparency works best at medium or high.",
    )
    parser.add_argument(
        "--size",
        default="1024x1024",
        help="Output image size, e.g. 1024x1024.",
    )
    parser.add_argument(
        "--output-format",
        choices=["png", "jpeg", "webp"],
        default="png",
        help="Image output format. PNG is the safest default for transparent backgrounds.",
    )
    parser.add_argument(
        "--background",
        choices=["transparent", "opaque", "auto"],
        default="transparent",
        help="Background handling. Transparent requires png or webp.",
    )
    parser.add_argument(
        "--moderation",
        choices=["auto", "low"],
        default="auto",
        help="Moderation strictness for GPT Image models.",
    )
    parser.add_argument(
        "--sleep-seconds",
        type=float,
        default=1.0,
        help="Delay between live requests. Keeps sequential runs friendlier to lower image-per-minute tiers.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=2,
        help="Retries for transient HTTP failures such as 429 and 5xx responses.",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Actually call the OpenAI API. Without this flag the runner stays in dry-run mode.",
    )
    return parser.parse_args()


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    jobs: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                jobs.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number} of {path}: {exc}") from exc
    return jobs


def filter_jobs(jobs: Iterable[Dict[str, Any]], args: argparse.Namespace) -> List[Dict[str, Any]]:
    filtered: List[Dict[str, Any]] = []
    directions = set(args.direction)
    emoji_ids = set(args.emoji_id)
    job_ids = set(args.job_id)

    for job in jobs:
        if directions and job["style_direction_slug"] not in directions:
            continue
        if emoji_ids and job["emoji_id"] not in emoji_ids:
            continue
        if job_ids and job["job_id"] not in job_ids:
            continue
        filtered.append(job)

    if args.max_jobs is not None:
        filtered = filtered[: args.max_jobs]
    return filtered


def ensure_valid_config(args: argparse.Namespace) -> None:
    if args.background == "transparent" and args.output_format not in {"png", "webp"}:
        raise ValueError("Transparent background requires output format png or webp.")
    if args.execute and not os.environ.get("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY must be set to execute live image generation.")


def build_final_prompt(job: Dict[str, Any]) -> str:
    negative_prompt = job.get("negative_prompt", "").strip()
    if not negative_prompt:
        return job["prompt"]
    return job["prompt"] + "\nAvoid: " + negative_prompt + "."


def build_request_payload(job: Dict[str, Any], args: argparse.Namespace) -> Dict[str, Any]:
    payload = {
        "model": args.model,
        "prompt": build_final_prompt(job),
        "size": args.size,
        "quality": args.quality,
        "background": args.background,
        "output_format": args.output_format,
        "moderation": args.moderation,
        "n": int(job["candidates_requested"]),
    }
    return payload


def build_headers(client_request_id: str) -> Dict[str, str]:
    headers = {
        "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
        "X-Client-Request-Id": client_request_id,
    }
    if os.environ.get("OPENAI_ORG_ID"):
        headers["OpenAI-Organization"] = os.environ["OPENAI_ORG_ID"]
    if os.environ.get("OPENAI_PROJECT_ID"):
        headers["OpenAI-Project"] = os.environ["OPENAI_PROJECT_ID"]
    return headers


def call_openai_images_api(
    payload: Dict[str, Any],
    max_retries: int,
) -> Dict[str, Any]:
    last_error: Optional[Exception] = None

    for attempt in range(max_retries + 1):
        client_request_id = str(uuid.uuid4())
        request = urllib.request.Request(
            OPENAI_IMAGES_ENDPOINT,
            data=json.dumps(payload).encode("utf-8"),
            headers=build_headers(client_request_id),
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=600) as response:
                body = response.read().decode("utf-8")
                response_payload = json.loads(body)
                return {
                    "client_request_id": client_request_id,
                    "request_id": response.headers.get("x-request-id"),
                    "payload": response_payload,
                    "status_code": response.status,
                }
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            transient = exc.code == 429 or 500 <= exc.code < 600
            if transient and attempt < max_retries:
                time.sleep(2 ** attempt)
                last_error = exc
                continue
            raise RuntimeError(
                f"OpenAI image request failed with HTTP {exc.code}: {body}"
            ) from exc
        except urllib.error.URLError as exc:
            if attempt < max_retries:
                time.sleep(2 ** attempt)
                last_error = exc
                continue
            raise RuntimeError(f"OpenAI image request failed: {exc}") from exc

    if last_error is not None:
        raise RuntimeError(f"OpenAI image request failed after retries: {last_error}")
    raise RuntimeError("OpenAI image request failed without a captured exception.")


def job_output_dir(output_root: Path, set_name: str, run_id: str, job: Dict[str, Any]) -> Path:
    return output_root / set_name / run_id / job["style_direction_slug"] / job["emoji_id"]


def save_job_result(
    output_dir: Path,
    job: Dict[str, Any],
    request_payload: Dict[str, Any],
    response_wrapper: Dict[str, Any],
    output_format: str,
) -> Dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    response_payload = response_wrapper["payload"]
    images = response_payload.get("data", [])

    image_files = []
    for index, image_entry in enumerate(images, start=1):
        b64_json = image_entry.get("b64_json")
        if not b64_json:
            raise RuntimeError(f"Image response for {job['job_id']} did not contain b64_json.")
        image_bytes = base64.b64decode(b64_json)
        filename = f"candidate-{index:02d}.{output_format}"
        path = output_dir / filename
        path.write_bytes(image_bytes)
        image_files.append(
            {
                "index": index,
                "path": str(path),
                "bytes": len(image_bytes),
                "revised_prompt": image_entry.get("revised_prompt"),
            }
        )

    sanitized_response = {
        key: value
        for key, value in response_payload.items()
        if key != "data"
    }
    sanitized_response["data"] = [
        {
            key: value
            for key, value in image_entry.items()
            if key != "b64_json"
        }
        for image_entry in images
    ]

    result = {
        "job_id": job["job_id"],
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "request_payload": request_payload,
        "client_request_id": response_wrapper["client_request_id"],
        "request_id": response_wrapper["request_id"],
        "status_code": response_wrapper["status_code"],
        "images": image_files,
        "response": sanitized_response,
    }
    write_json_file(output_dir / "job_result.json", result)
    return result


def print_dry_run(selected_jobs: List[Dict[str, Any]], args: argparse.Namespace, run_id: str) -> None:
    print(f"Dry run only. Pass --execute to call {OPENAI_IMAGES_ENDPOINT}.")
    print(f"Run id: {run_id}")
    print(f"Selected jobs: {len(selected_jobs)}")
    for job in selected_jobs:
        output_dir = job_output_dir(args.output_root, job["set_name"], run_id, job)
        print(
            f"- {job['job_id']} -> {output_dir} "
            f"(n={job['candidates_requested']}, direction={job['style_direction_slug']}, emoji={job['emoji']})"
        )


def write_run_manifest(
    output_root: Path,
    set_name: str,
    run_id: str,
    args: argparse.Namespace,
    selected_jobs: List[Dict[str, Any]],
    summary_input: Optional[Path],
    mode: str,
) -> Path:
    run_dir = output_root / set_name / run_id
    ensure_directories([run_dir])
    run_manifest = {
        "version": 1,
        "mode": mode,
        "run_id": run_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "jobs_jsonl": str(args.jobs_jsonl),
        "summary_input": str(summary_input) if summary_input else None,
        "selected_job_count": len(selected_jobs),
        "filters": {
            "direction": args.direction,
            "emoji_id": args.emoji_id,
            "job_id": args.job_id,
            "max_jobs": args.max_jobs,
        },
        "generation_config": {
            "model": args.model,
            "quality": args.quality,
            "size": args.size,
            "output_format": args.output_format,
            "background": args.background,
            "moderation": args.moderation,
            "sleep_seconds": args.sleep_seconds,
            "max_retries": args.max_retries,
        },
        "jobs": [
            {
                "job_id": job["job_id"],
                "style_direction_slug": job["style_direction_slug"],
                "emoji_id": job["emoji_id"],
                "short_name": job["short_name"],
                "output_dir": str(job_output_dir(args.output_root, job["set_name"], run_id, job)),
            }
            for job in selected_jobs
        ],
    }
    manifest_path = run_dir / "run_manifest.json"
    write_json_file(manifest_path, run_manifest)
    return manifest_path


# @ref LLP 0097#batch-size-and-cadence — Generation should happen in explicit,
# bounded batches so review debt stays small and the operator can stop easily.
def main() -> int:
    try:
        args = parse_args()
        ensure_valid_config(args)

        jobs = read_jsonl(args.jobs_jsonl)
        selected_jobs = filter_jobs(jobs, args)
        if not selected_jobs:
            raise ValueError("No jobs selected after applying filters.")

        run_id = args.run_id or utc_timestamp()
        set_name = selected_jobs[0]["set_name"]

        summary_input = args.summary_input if args.summary_input.exists() else None
        manifest_path = write_run_manifest(
            args.output_root,
            set_name,
            run_id,
            args,
            selected_jobs,
            summary_input,
            "execute" if args.execute else "dry-run",
        )

        if not args.execute:
            print_dry_run(selected_jobs, args, run_id)
            print(f"Run manifest: {manifest_path}")
            return 0

        print(f"Executing {len(selected_jobs)} jobs with model={args.model} run_id={run_id}")
        for index, job in enumerate(selected_jobs, start=1):
            request_payload = build_request_payload(job, args)
            print(f"[{index}/{len(selected_jobs)}] {job['job_id']} -> {job['style_direction_slug']} / {job['short_name']}")
            response_wrapper = call_openai_images_api(request_payload, max_retries=args.max_retries)
            output_dir = job_output_dir(args.output_root, set_name, run_id, job)
            result = save_job_result(output_dir, job, request_payload, response_wrapper, args.output_format)
            print(
                f"  saved {len(result['images'])} image(s) to {output_dir} "
                f"(request_id={result['request_id']}, client_request_id={result['client_request_id']})"
            )
            if index < len(selected_jobs) and args.sleep_seconds > 0:
                time.sleep(args.sleep_seconds)

        print(f"Run manifest: {manifest_path}")
        return 0
    except (ValueError, RuntimeError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    sys.exit(main())
