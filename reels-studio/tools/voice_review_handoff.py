#!/usr/bin/env python3
"""Shared idempotent GitHub Actions handoff for approved house-voice review runs.

Owns dispatch/reconciliation/download/verification. Per-project wrappers declare only
which script IDs to process and the desired concurrency; voice generation and approval
remain owned by the workflow and operator respectively.
"""
from __future__ import annotations
import concurrent.futures
import hashlib
import io
import json
import time
import uuid
import zipfile
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
REPO_API = "https://api.github.com/repos/zainkhan122/yt-tts"


def run_one(video_id: str, *, session=None, sleep=time.sleep) -> None:
    from lib.secrets import gh_token
    token = gh_token()
    if not token:
        raise RuntimeError("GH_TOKEN is not configured")
    s = session or requests.Session()
    s.headers.update({"Authorization": "Bearer " + token,
                      "Accept": "application/vnd.github+json"})
    script_path = ROOT / "briefs" / "graphics" / video_id / "script.json"
    lines = json.loads(script_path.read_text(encoding="utf-8"))
    digest = hashlib.sha256(json.dumps(lines, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    out = ROOT / "renders" / video_id
    out.mkdir(parents=True, exist_ok=True)
    state_path = out / "review-run.json"
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        if state.get("script_sha256") != digest:
            raise RuntimeError(f"{video_id}: review state belongs to a different script")
        key, run_id = state["request_key"], state.get("run_id")
    else:
        key, run_id = uuid.uuid4().hex[:16], None
        state_path.write_text(json.dumps({"script_sha256": digest, "request_key": key,
                                          "status": "dispatching"}, indent=2) + "\n")
        r = s.post(REPO_API + "/actions/workflows/review-voice.yml/dispatches",
                   json={"ref": "main", "inputs": {"request_key": key,
                         "script_json": json.dumps(lines, ensure_ascii=False)}}, timeout=45)
        r.raise_for_status()
    if not run_id:
        for _ in range(30):
            r = s.get(REPO_API + "/actions/workflows/review-voice.yml/runs?per_page=100", timeout=45)
            r.raise_for_status()
            matches = [x for x in r.json()["workflow_runs"]
                       if x.get("display_title") == "House voice review " + key]
            if len(matches) == 1:
                run_id = matches[0]["id"]
                break
            if len(matches) > 1:
                raise RuntimeError("ambiguous workflow run; refusing to guess")
            sleep(3)
        if not run_id:
            raise RuntimeError("dispatch uncertain: do not redispatch")
        state_path.write_text(json.dumps({"script_sha256": digest, "request_key": key,
                                          "run_id": run_id, "status": "dispatched"}, indent=2) + "\n")
    print(f"{video_id} voice run {run_id}", flush=True)
    for _ in range(240):
        r = s.get(f"{REPO_API}/actions/runs/{run_id}", timeout=45)
        r.raise_for_status()
        run = r.json()
        if run.get("status") == "completed":
            if run.get("conclusion") != "success":
                raise RuntimeError(f"voice workflow {run.get('conclusion')}")
            break
        sleep(15)
    else:
        raise RuntimeError("voice workflow still pending")
    r = s.get(f"{REPO_API}/actions/runs/{run_id}/artifacts", timeout=45)
    r.raise_for_status()
    matches = [x for x in r.json().get("artifacts", [])
               if x.get("name") == "review-house-voice" and not x.get("expired")]
    if len(matches) != 1:
        raise RuntimeError("missing or ambiguous voice handoff artifact")
    r = s.get(matches[0]["archive_download_url"], timeout=120)
    r.raise_for_status()
    archive = zipfile.ZipFile(io.BytesIO(r.content))
    dest = out / "voice-handoff"
    dest.mkdir(exist_ok=True)
    for name in ("voice.wav", "timings.json"):
        hits = [member for member in archive.namelist() if Path(member).name == name]
        if len(hits) != 1:
            raise RuntimeError(f"missing or duplicate artifact member {name}")
        (dest / name).write_bytes(archive.read(hits[0]))
    timing = json.loads((dest / "timings.json").read_text(encoding="utf-8"))
    if (timing.get("script_sha256") != digest or timing.get("overall_match", 0) < .95
            or timing.get("engine") != "chatterbox"):
        raise RuntimeError("voice handoff failed script/engine/match verification")
    print(f"{video_id} handoff OK ({timing.get('duration')})", flush=True)


def run_many(video_ids, max_workers=1):
    ids = list(video_ids)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("provide one or more distinct video IDs")
    failures = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(run_one, video_id): video_id for video_id in ids}
        for future in concurrent.futures.as_completed(futures):
            video_id = futures[future]
            try:
                future.result()
            except Exception as exc:
                failures.append((video_id, str(exc)))
                print(f"{video_id} ERROR: {exc}", flush=True)
    return failures
