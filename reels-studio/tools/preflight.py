#!/usr/bin/env python3
"""One local preflight for a brief, run before any cloud dispatch or Buffer action.

Replaces the chain of separate checks that used to fail one at a time, late, in the cloud:
  1. brief lint        tools/brief_lint.py   (structure, scenes, captions, SEO, treatment)
  2. studio rules      studio/rules.py       (brief rules B0xx and copy rules C0xx on final text)
  3. queue pin         queue/publish.json    (brief hash matches what was approved)
  4. render artefacts  renders/<id>/         (QA-passed video present when publishing)

Every result is a BLOCK (stop) or a NOTE (advisory). A NOTE never stops the run.
Exit 0 = nothing blocks. Exit 1 = at least one BLOCK. Exit 2 = usage error.

Usage:
  python3 tools/preflight.py repo-edge0-01 repo-deeptutor-01      # by brief id
  python3 tools/preflight.py --all --json                          # every brief, machine-readable
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import brief_lint  # noqa: E402
from studio import rules  # noqa: E402
from tools.post.common import fingerprint  # noqa: E402

QUEUE = ROOT / "queue" / "publish.json"
RENDERS = ROOT / "renders"


def _git_root():
    """Resolve the repository checkout that owns this workspace instead of assuming ROOT.parent.

    Arena may mount the editable project separately from its Git checkout. Prefer an explicit
    override, then the normal parent repo, then the sibling recovery checkout used by bootstrap.
    """
    import subprocess
    candidates = []
    if os.environ.get("REELS_GIT_ROOT"):
        candidates.append(Path(os.environ["REELS_GIT_ROOT"]))
    candidates.append(ROOT.parent)
    candidates.append(Path.home() / "yt-tts-recovery")
    for candidate in candidates:
        if not candidate.exists():
            continue
        try:
            result = subprocess.run(["git", "-C", str(candidate), "rev-parse", "--show-toplevel"],
                                    capture_output=True, text=True, timeout=10)
            head = subprocess.run(["git", "-C", str(candidate), "rev-parse", "--verify", "HEAD"],
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0 and result.stdout.strip() and head.returncode == 0:
                return Path(result.stdout.strip())
        except (OSError, subprocess.TimeoutExpired):
            continue
    return None


def _result(check, status, detail, fix=""):
    return {"check": check, "status": status, "detail": detail, "fix": fix}


def check_lint(brief_id, brief_path):
    out = []
    try:
        bid, errors, warns, _ = brief_lint.check(brief_path)
    except Exception as exc:  # the lint itself must never crash the preflight
        return [_result("brief_lint", "BLOCK", f"lint crashed: {exc}", "fix the brief JSON")]
    for e in errors:
        out.append(_result("brief_lint", "BLOCK", e, "edit the brief"))
    for w in warns:
        out.append(_result("brief_lint", "NOTE", w, "advisory"))
    if not errors:
        out.append(_result("brief_lint", "PASS", f"{len(warns)} advisory note(s)"))
    return out


def check_studio_rules(brief):
    out = []
    try:
        findings = rules.check_brief(brief, today=dt.date.today()) + rules.check_copy(brief)
    except Exception as exc:
        return [_result("studio_rules", "BLOCK", f"rules crashed: {exc}", "fix the brief JSON")]
    blocks = [f for f in findings if f.level == "error"]
    notes = [f for f in findings if f.level != "error"]
    for f in blocks:
        out.append(_result("studio_rules", "BLOCK", f"{f.code} {f.message}", "edit the copy or brief"))
    for f in notes:
        out.append(_result("studio_rules", "NOTE", f"{f.code} {f.message}", "advisory"))
    if not blocks:
        out.append(_result("studio_rules", "PASS", f"{len(notes)} advisory note(s)"))
    return out


def check_queue_pin(brief_id, brief):
    if not QUEUE.exists():
        return [_result("queue_pin", "NOTE", "no queue file", "")]
    items = json.loads(QUEUE.read_text(encoding="utf-8")).get("items", [])
    mine = [i for i in items if i.get("video_id") == brief_id]
    if not mine:
        return [_result("queue_pin", "NOTE", "not queued (fine for review; needed to publish)", "")]
    now = fingerprint(brief)
    stale = [i for i in mine if i.get("brief_sha256") != now]
    if stale:
        return [_result("queue_pin", "BLOCK", "brief changed since queue approval",
                        "copy changed after approval: owner must re-review, then refresh the pin and approve again")]
    return [_result("queue_pin", "PASS", "queue pin matches current brief")]


def check_render(brief_id):
    d = RENDERS / brief_id
    mp4s = sorted(d.glob("*.mp4")) if d.exists() else []
    if not mp4s:
        return [_result("render", "NOTE", "no rendered video yet (fine before render)", "")]
    manifests = sorted(d.glob("manifest.json"))
    if not manifests:
        return [_result("render", "BLOCK", "video present but no QA manifest", "re-run QA on the render")]
    try:
        manifest = json.loads(manifests[-1].read_text(encoding="utf-8"))
        checks = manifest.get("qa", {}).get("checks", {})
        failed = sorted(k for k, v in checks.items() if v is not True)
        if manifest.get("id") != brief_id or not checks:
            raise ValueError("manifest identity or QA checks missing")
        if failed:
            return [_result("render", "BLOCK", "manifest QA failed: " + ", ".join(failed), "fix and rerender")]
    except Exception as exc:
        return [_result("render", "BLOCK", f"cannot validate render manifest: {exc}", "rerun render QA")]
    return [_result("render", "PASS", f"{mp4s[0].name}; manifest identity and {len(checks)} QA checks pass")]


def check_publish_integrity(brief_id):
    """Aggregate every queue-time gate in one local report instead of discovering them serially."""
    try:
        queue = json.loads(QUEUE.read_text(encoding="utf-8")).get("items", [])
        item = next((i for i in queue if i.get("video_id") == brief_id), None)
    except Exception as exc:
        return [_result("publish_integrity", "BLOCK", f"queue unreadable: {exc}", "repair queue/publish.json")]
    if item is None:
        return [_result("publish_integrity", "NOTE", "not queued yet; run again after enqueue and before approval", "")]

    out = []
    try:
        from tools.ship import check as ship_check
        out.extend(_result("ship_guard", "BLOCK", e, "fix the listed pin/review drift")
                   for e in ship_check(brief_id, root=ROOT))
    except Exception as exc:
        out.append(_result("ship_guard", "BLOCK", f"guard failed: {exc}", "repair the ship guard inputs"))

    # These are independent checks: report both even if the ship guard already found drift.
    for name, module_name in (("house_outro", "tools.house_outro_gate"),
                              ("dedicated_cover", "tools.dedicated_cover_gate")):
        try:
            mod = __import__(module_name, fromlist=["errors_for"])
            out.extend(_result(name, "BLOCK", e, "repair the exact-MP4 receipt")
                       for e in mod.errors_for(item, root=ROOT))
        except Exception as exc:
            out.append(_result(name, "BLOCK", f"check failed: {exc}", "repair the receipt inputs"))

    try:
        from tools.post.common import config
        from tools.post.media import read_kit
        manifest = read_kit(config(), item)
        checks = manifest.get("qa", {}).get("checks", {})
        if not checks or not all(v is True for v in checks.values()):
            out.append(_result("release_kit", "BLOCK", "pinned kit has failed or missing QA checks", "repair the pinned release"))
        else:
            out.append(_result("release_kit", "PASS", "pinned release kit, QA, and supported voice policy verified"))
    except Exception as exc:
        out.append(_result("release_kit", "BLOCK", f"pinned kit validation failed: {exc}", "repair the pinned kit/voice audit"))

    if item.get("approval") != "approved":
        out.append(_result("approval", "NOTE", f"queue state is {item.get('approval', 'missing')}; do not dispatch yet", "approve only after all BLOCKs are clear"))
    if not any(x["status"] == "BLOCK" for x in out):
        out.append(_result("publish_integrity", "PASS", "all queue-time checks pass"))
    return out


def check_motion(brief_id, brief_path):
    """Lesson 2026-10-31: focus boxes must not cut labels; no scene may hold still > 4.5 s."""
    import subprocess
    script = ROOT / "tools" / "motion" / "focus_check.py"
    r = subprocess.run([sys.executable, str(script), str(brief_path)], capture_output=True, text=True)
    if r.returncode == 0:
        return [_result("motion", "PASS", "focus boxes keep labels whole; no long holds")]
    detail = (r.stdout.strip().splitlines() or ["focus check failed"])[0]
    return [_result("motion", "BLOCK", detail, "fix focus boxes or scene timing in the brief")]


def check_dispatch_head(brief_id, receipt_rel):
    """Lesson 2026-10-31: cloud renders run from origin main. Brief and receipt must be pushed first."""
    import subprocess
    git_root = _git_root()
    if git_root is None:
        return [_result("dispatch_head", "BLOCK", "Git checkout unavailable in this workspace", "restore the repository checkout before dispatch")]
    git = ["git", "-C", str(git_root)]
    try:
        head = subprocess.run(git + ["ls-remote", "origin", "main"], capture_output=True, text=True, timeout=60)
    except Exception as exc:
        return [_result("dispatch_head", "BLOCK", f"cannot reach origin: {exc}", "fix the origin remote, then dispatch")]
    if head.returncode != 0 or not head.stdout.strip():
        # A cloud run renders origin main. If origin cannot be read we cannot prove it is the code we
        # reviewed, so this is a BLOCK (lesson 6, 1 Nov: origin lost after a restore).
        return [_result("dispatch_head", "BLOCK", "origin main not readable (remote or token)", "re-add origin without credentials; confirm GH token; then dispatch")]
    remote_sha = head.stdout.split()[0]
    local = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if remote_sha != local:
        # The cloud renders origin main, so the local work has to BE THERE. But origin main also
        # moves while a render runs (the render-attempt bookkeeping commits itself), so "the
        # remote is exactly my commit" is the wrong question: the right one is "is my commit in
        # the remote's history". (The publish reconciliation commits had already moved origin
        # main past a perfectly good local HEAD, and the gate called that a dispatch blocker.)
        # The remote has to be in the local object store before "is my commit in the remote's
        # history" can be answered at all.
        subprocess.run(git + ["fetch", "--quiet", "origin", "main"], capture_output=True, timeout=120)
        merged = subprocess.run(git + ["merge-base", "--is-ancestor", local, remote_sha],
                                capture_output=True)
        if merged.returncode != 0:
            return [_result("dispatch_head", "BLOCK",
                            f"local HEAD {local[:7]} is not in origin main {remote_sha[:7]}",
                            "push before dispatch")]
    rel = f"reels-studio/briefs/{brief_id}.json"
    for path in (rel, f"reels-studio/{receipt_rel}"):
        diff = subprocess.run(git + ["diff", "--quiet", "HEAD", "--", path], capture_output=True)
        if diff.returncode != 0:
            return [_result("dispatch_head", "BLOCK", f"{path} has uncommitted changes", "commit and push")]
    return [_result("dispatch_head", "PASS",
                    f"local HEAD {local[:7]} is in origin main {remote_sha[:7]}; brief and receipt committed")]


def check_media_aspect(brief_id, brief):
    """Lesson 14: media for 9:16 cards must be portrait, or the lower frame stays empty."""
    from PIL import Image
    out = []
    if int(brief.get("motion_standard") or 0) < 2:  # earlier briefs were published under the older standard
        return [_result("media_aspect", "PASS", "not applicable (motion_standard < 2)")]
    cap = ROOT / "captures" / brief_id
    seen = set()
    for s in brief.get("scenes") or []:
        if s.get("type") != "image" or not s.get("image") or s["image"] in seen:
            continue
        seen.add(s["image"])
        path = cap / s["image"]
        if not path.exists():
            out.append(_result("media_aspect", "BLOCK", f"{s['image']} missing from capture pack", "rebuild the kit"))
            continue
        w_, h_ = Image.open(path).size
        if w_ > h_ and not brief.get("media_aspect_landscape_ok"):
            out.append(_result("media_aspect", "BLOCK",
                               f"{s['image']} is landscape {w_}x{h_}; the card leaves the lower frame empty",
                               "rebuild at 1080x1440 (portrait) or set media_aspect_landscape_ok with a reason"))
    if not out:
        out.append(_result("media_aspect", "PASS", "image scenes use portrait media"))
    return out


def check_layout(brief_id, brief_path):
    """Lessons 15, 16 (1 Nov): the layout audit runs locally in a real browser before any cloud dispatch.
    No browser or any layout problem (overlap, empty stage, scrim over media) blocks the dispatch."""
    import subprocess
    script = ROOT / "tools" / "layout_audit.py"
    try:
        r = subprocess.run([sys.executable, str(script), str(brief_path)], capture_output=True, text=True,
                           timeout=900, env=_browser_env())
    except subprocess.TimeoutExpired:
        return [_result("layout", "BLOCK", "layout audit timed out", "run tools/layout_audit.py locally and fix the scene")]
    except OSError as exc:
        return [_result("layout", "BLOCK", f"layout audit could not run: {exc}",
                        "run tools/browser_setup.py once (user-space Chromium), then re-run preflight")]
    out = (r.stdout + r.stderr).strip()
    if r.returncode == 0 and "FAIL" not in r.stdout:
        return [_result("layout", "PASS", "local browser layout audit: no overlap, no empty stage, no scrim over media")]
    if "playwright" in out.lower() and ("ModuleNotFoundError" in out or "Executable doesn't exist" in out or "error while loading shared libraries" in out):
        return [_result("layout", "BLOCK", "local browser unavailable for the layout audit",
                        "run tools/browser_setup.py once (user-space Chromium), then re-run preflight")]
    fails = [ln.strip() for ln in r.stdout.splitlines() if ln.strip().startswith("FAIL")]
    return [_result("layout", "BLOCK", fails[0] if fails else (out.splitlines() or ["layout audit failed"])[-1],
                    "fix the scene and re-run tools/layout_audit.py until it prints OK")]


def check_graphics_layout(brief_id, brief_path, brief):
    """The graphics tier's own layout gates, run locally (owner, 2026-11-15).

    The spotlight layout audit measures the spotlight engine's composition; a graphics brief is
    drawn by its own engine, whose gates (caption band reserved, nothing past the frame) live in
    graphics/render.py. Running them here means a bad layout is found in seconds, not in a cloud
    render cycle. Same code as the renderer: graphics/render.py::stage_layout_gates.
    """
    import subprocess
    script = ROOT / "tools" / "graphics_layout_gate.py"
    try:
        r = subprocess.run([sys.executable, str(script), str(brief_path)], capture_output=True, text=True,
                           timeout=900, cwd=str(ROOT))
    except subprocess.TimeoutExpired:
        return [_result("layout", "BLOCK", "graphics layout gate timed out",
                        "run tools/graphics_layout_gate.py locally and fix the scene")]
    except OSError as exc:
        return [_result("layout", "BLOCK", f"graphics layout gate could not run: {exc}",
                        "install playwright + chromium, then re-run preflight")]
    out = (r.stdout + r.stderr).strip()
    if r.returncode == 0 and "PASS" in out:
        detail = next((ln.strip() for ln in out.splitlines() if "PASS" in ln), "graphics layout is clean")
        return [_result("layout", "PASS", detail)]
    fails = [ln.strip() for ln in out.splitlines() if ln.strip().startswith("x ")]
    detail = "; ".join(fails[:3]) if fails else (out.splitlines() or ["graphics layout gate failed"])[-1]
    if "Executable doesn't exist" in out or "ModuleNotFoundError" in out:
        return [_result("layout", "BLOCK", "local browser unavailable for the graphics layout gate",
                        "run tools/browser_setup.py once (user-space Chromium), then re-run preflight")]
    return [_result("layout", "BLOCK", detail,
                    "fix the scene and re-run tools/graphics_layout_gate.py until it prints PASS")]


def _browser_env():
    import os
    env = dict(os.environ)
    libs = Path.home() / ".local" / "share" / "reels-browser" / "root"
    if libs.exists():  # user-space system libraries for headless Chromium (tools/browser_setup.py)
        found = sorted({str(p.parent) for p in libs.rglob("*.so*")})
        env["LD_LIBRARY_PATH"] = ":".join(found + [env.get("LD_LIBRARY_PATH", "")])
    return env


def check_policy(brief_id, brief):
    """Lessons 18, 19: new briefs use the current motion standard; a queued copy with a pending pin is blocked."""
    out = []
    queued = [i for i in (json.loads(QUEUE.read_text(encoding="utf-8")).get("items", []) if QUEUE.exists() else [])
              if i.get("video_id") == brief_id]
    if not queued and int(brief.get("motion_standard") or 0) < 2:
        out.append(_result("policy", "BLOCK", "new brief without motion_standard: 2",
                           "set \"motion_standard\": 2 so the hold, label and media-aspect rules apply"))
    for item in queued:
        if item.get("copy_pin_pending"):
            out.append(_result("policy", "BLOCK", f"copy pin pending: {item['copy_pin_pending']}",
                               "owner decision needed before this video can be dispatched or scheduled"))
    if not out:
        out.append(_result("policy", "PASS", "motion standard and copy pins in order"))
    return out


def check_tracked(brief_id):
    """Lesson 9: gitignored spec/selection files are silently skipped by `git add`.

    Every file a cloud run reads must be tracked (or be a machine-written file that is
    deliberately ignored, which is not listed here). `git ls-files` reports tracked files
    only, so an ignored or untracked spec is caught before dispatch.
    """
    import subprocess
    required = [f"briefs/{brief_id}.json", "queue/publish.json", "config/selection.json"]
    required += [str(p.relative_to(ROOT)) for p in (ROOT / "research" / "production" / "receipts").glob(f"*{brief_id.replace('repo-', '')}*.json")]
    git_root = _git_root()
    if git_root is None:
        return [_result("tracked", "NOTE", "Git checkout unavailable; tracking cannot be verified", "restore checkout before dispatch")]
    missing = []
    for rel in required:
        if not (ROOT / rel).exists():
            continue
        out = subprocess.run(["git", "-C", str(_git_root()), "ls-files", "--error-unmatch", f"reels-studio/{rel}"], cwd=_git_root(),
                             capture_output=True, text=True)
        if out.returncode != 0:
            missing.append(rel)
    if missing:
        return [_result("tracked", "BLOCK", "not tracked by git (ignored or untracked): " + ", ".join(missing),
                        "git add -f the listed files, commit and push before dispatch")]
    return [_result("tracked", "PASS", f"{len(required)} spec files tracked")]


def check_workspace(brief_id):
    """Lesson 12: the workspace snapshot cap (128 MB / 10,000 files) is a hard gate, not a note."""
    sys.path.insert(0, str(ROOT / "tools" / "maintenance"))
    try:
        import storage  # noqa: E402
        report = storage.audit()
    except Exception as exc:  # the audit itself must not pass silently
        return [_result("workspace", "BLOCK", f"storage audit failed to run: {exc}", "fix tools/maintenance/storage.py")]
    if not report.get("ok"):
        return [_result("workspace", "BLOCK",
                        f"workspace {report.get('workspace_saved_bytes')} bytes over budget or limit",
                        "python3 tools/maintenance/storage.py audit; remove local MP4s/frames already in a release")]
    return [_result("workspace", "PASS", f"workspace {report.get('workspace_saved_bytes')} bytes within budget")]


MEDIA_EXT = (".mp4", ".jpg", ".jpeg", ".png", ".webp", ".mp3", ".wav", ".svg", ".gif")


def _asset_refs(node, out):
    """Every local media file a brief references (scene image/src, capture files)."""
    if isinstance(node, dict):
        for v in node.values():
            _asset_refs(v, out)
    elif isinstance(node, list):
        for v in node:
            _asset_refs(v, out)
    elif isinstance(node, str) and node.lower().endswith(MEDIA_EXT) and "/" not in node and "://" not in node:
        out.add(node)
    return out


def _capture_id(brief):
    """Briefs store `capture` as captures/<id> or <id>; the pack id is the last path part."""
    raw = (brief.get("capture") or "").strip().rstrip("/")
    return raw.split("/")[-1] if raw else ""


def _push_record(cap):
    path = ROOT / "tracker" / "capture-pushes.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8")).get(cap)


def check_assets_present(brief_id, brief):
    """Failure 1 Nov (run 41311570435): anim-point4.mp4 was missing from the checkout. The cloud renders from
    the capture-packs release, so a file is safe when the pushed pack records it (tracker/capture-pushes.json).
    A file absent locally but recorded in the pushed pack is pulled by the build stage; a file neither local
    nor recorded in a push is a BLOCK (the render would have nothing to read)."""
    cap = _capture_id(brief)
    if not cap:
        return [_result("assets", "BLOCK", "brief has no capture pack id", "set capture to captures/<id>")]
    refs = sorted(_asset_refs({k: v for k, v in brief.items() if k in ("scenes", "cover", "post", "seo")}, set()))
    base = ROOT / "captures" / cap
    missing = [r for r in refs if not (base / r).exists()]
    if not missing:
        return [_result("assets", "PASS", f"{len(refs)} referenced media file(s) on disk")]
    record = _push_record(cap)
    recorded = set(record["files"]) if record else set()
    unproven = [m for m in missing if m not in recorded]
    if unproven:
        return [_result("assets", "BLOCK",
                        f"missing in captures/{cap} and not in its pushed release pack: " + ", ".join(unproven),
                        f"rebuild the asset, or push the pack after it exists: python3 tools/capture_store.py push {cap}")]
    return [_result("assets", "NOTE", f"{len(missing)} file(s) absent locally, recorded in the pushed pack; "
                                      "the build stage pulls them", "")]


def check_capture_pack_release(brief_id, brief, fetch_release=None):
    """The cloud render pulls captures from the capture-packs release, not from git. Two proofs:
    1. the release asset exists (presence);
    2. the local files match the bytes last pushed (tracker/capture-pushes.json, written by capture_store push).
    Content, not mtime: a workspace restore changes mtimes without changing the files."""
    cap = _capture_id(brief)
    if not cap:
        return []
    # A confidential draft may use an encrypted, byte-verified handoff instead of
    # placing unapproved images in a public GitHub release. Absence/mismatch fails closed.
    if brief_id == "repo-moneyprinterturbo-01" and os.environ.get("DRAFT_HANDOFF_KEY"):
        import subprocess
        p = subprocess.run([sys.executable, str(ROOT / "tools/private_render_handoff.py"), brief_id, "--verify"],
                           capture_output=True, text=True, timeout=60)
        if p.returncode:
            return [_result("capture_release", "BLOCK", "private handoff verification failed", "rebuild encrypted draft handoff")]
        return [_result("capture_release", "PASS", "encrypted draft handoff matches all local asset bytes")]
    try:
        rel = (fetch_release or _capture_release)()
    except Exception as exc:
        return [_result("capture_release", "BLOCK", f"capture-packs release unreadable: {exc}",
                        "check the GitHub token, then re-run preflight")]
    if not any(a.get("name") == f"{cap}.tar" for a in rel.get("assets", [])):
        return [_result("capture_release", "BLOCK", f"{cap}.tar is not in the capture-packs release",
                        f"python3 tools/capture_store.py push {cap}")]
    pushes_path = ROOT / "tracker" / "capture-pushes.json"
    pushes = json.loads(pushes_path.read_text(encoding="utf-8")) if pushes_path.exists() else {}
    record = pushes.get(cap)
    if not record:
        return [_result("capture_release", "NOTE", f"{cap}.tar in release; no push record yet (content not proven)",
                        f"python3 tools/capture_store.py push {cap} once to record the content")]
    import capture_store  # noqa: E402  (digest helper shared with the push)
    local = capture_store.file_digests(ROOT / "captures" / cap) if (ROOT / "captures" / cap).exists() else {}
    changed = sorted(k for k in set(local) | set(record["files"]) if local.get(k) != record["files"].get(k))
    if changed:
        return [_result("capture_release", "BLOCK",
                        f"captures/{cap} differs from the pushed release copy: " + ", ".join(changed[:6]),
                        f"python3 tools/capture_store.py push {cap} (a stale pack would render old media)")]
    return [_result("capture_release", "PASS", f"{cap}.tar in release; local files match the pushed bytes")]


def _capture_release():
    sys.path.insert(0, str(ROOT / "tools"))
    import capture_store
    return capture_store.release()


def check_short_qa_plan(brief_id, brief):
    """FINDINGS 3A + HOOKS 5, plan level: the gates that can be read from the brief before render."""
    sys.path.insert(0, str(ROOT / "tools"))
    import short_qa
    if not short_qa.gates_apply(brief):
        return [_result("qa_plan", "PASS", "legacy brief (no qa_gates flag): Short QA gates not applied")]
    out = []
    for r in short_qa.plan_results(brief):
        if r["status"] == "BLOCK":
            out.append(_result(f"qa:{r['gate']}", "BLOCK", f"{r['detail']} (value {r['value']}, limit {r['limit']})", r["fix"]))
    if not out:
        out.append(_result("qa_plan", "PASS", "all plan-level Short QA gates pass"))
    return out


def check_media_fallback(brief_id, brief):
    """Owner rule: a tool with no media does not fail the Short. The build turns each such scene into a generated
    feature card (tools/feature_card.py). Preflight only confirms the card exists in the pack."""
    sys.path.insert(0, str(ROOT / "tools"))
    import feature_card
    import short_qa
    if not short_qa.gates_apply(brief):
        return [_result("media_fallback", "PASS", "legacy brief (no qa_gates flag): media fallback not applied")]
    cap = _capture_id(brief)
    if not cap:
        return [_result("media_fallback", "BLOCK", "brief has no capture pack id", "set capture to captures/<id>")]
    cap_dir = ROOT / "captures" / cap
    pushed = feature_card.pushed_files(cap)
    missing, orphan = [], []
    for s in brief.get("scenes") or []:
        ref = feature_card.media_missing(s, cap, cap_dir, pushed)
        if ref is None:
            if s.get("generated") and not (cap_dir / s.get("image", "")).exists():
                orphan.append(s.get("id"))
            continue
        missing.append(f"{s.get('id')}:{ref}")
    if orphan:
        return [_result("media_fallback", "BLOCK", "generated card missing from the pack: " + ", ".join(map(str, orphan)),
                        "rerun: python3 tools/feature_card.py " + brief_id)]
    if missing:
        return [_result("media_fallback", "BLOCK", "no media for: " + ", ".join(missing),
                        f"run the build (tools/feature_card.py {brief_id} generates a card for each)")]
    return [_result("media_fallback", "PASS", "every scene has media (tool media or a generated card)")]


def check_cover(brief_id):
    """Failure 1 Nov: the cloud gate requires the brief cover text to equal the selected cover text, and
    the cover file must be the one that was reviewed (sha256). Both are checked before dispatch."""
    import hashlib
    sel_path = ROOT / "covers" / brief_id / "selection.json"
    if not sel_path.exists():
        return [_result("cover", "BLOCK", "no reviewed cover selection", "extract and approve the cover, then re-run")]
    sel = json.loads(sel_path.read_text(encoding="utf-8"))
    cover = ROOT / "covers" / brief_id / sel.get("file", "cover-selected.jpg")
    if not cover.exists():
        return [_result("cover", "BLOCK", f"selected cover file missing: {cover.name}", "re-run the cover system")]
    digest = hashlib.sha256(cover.read_bytes()).hexdigest()
    if digest != sel.get("sha256"):
        return [_result("cover", "BLOCK", "cover file changed since it was reviewed (sha mismatch)",
                        "review the new cover and update selection.json")]
    # COVER-RULES.md at the gate too: the brief's three concepts must pass the same rules as authoring
    import cover_rules
    brief_path = ROOT / "briefs" / f"{brief_id}.json"
    concepts = []
    if brief_path.exists():
        concepts = (json.loads(brief_path.read_text(encoding="utf-8")).get("treatment") or {}).get("cover_concepts") or []
    rule_problems = cover_rules.concepts_problems(concepts, ROOT / "captures" / brief_id, ROOT / "covers" / brief_id)
    if rule_problems:
        return [_result("cover", "BLOCK", "cover rules (COVER-RULES.md): " + "; ".join(rule_problems[:3]),
                        "fix the concepts in the plan and re-run the cover lab")]
    if sel.get("text") not in [c.get("text") for c in concepts]:
        return [_result("cover", "BLOCK", "selected cover text is not one of the brief's concepts",
                        "re-run tools/cover_lab.py and re-approve the cover")]
    plan_path = ROOT / "videos" / brief_id / "plan.json"
    if plan_path.exists():
        plan_text = (json.loads(plan_path.read_text(encoding="utf-8")).get("cover") or {}).get("text")
        if plan_text != sel.get("text"):
            return [_result("cover", "BLOCK", f"plan cover text {plan_text!r} != selected cover {sel.get('text')!r}",
                            "set plan.cover.text to the reviewed cover text and regenerate the brief")]
    return [_result("cover", "PASS", "selected cover matches the reviewed sha and plan text")]


def check_reference_advisories(brief_id, brief):
    """Creative-distance signals when a brief cites an inspiration teardown (owner rule 10 Nov 2026):
    taking LEAD is fine, copying is not. Advisory NOTE only; the completeness BLOCK is ship.check."""
    insp = brief.get("inspiration")
    if not insp:
        return []
    try:
        import reference_teardown as rt
        ref = rt.reference_dir(insp.get("platform"), insp.get("source"), insp.get("post_id"))
        man = rt.load_manifest(ref)
        if man is None:
            return [_result("reference_distance", "NOTE", f"teardown not run yet for {ref.name}",
                            "run tools/reference_teardown.py on the source short, then complete teardown.md")]
        ours = " ".join(str(brief.get(k) or "") for k in ("hook", "heading"))
        seo = brief.get("seo") or {}
        ours += " " + str(((seo.get("youtube") or {}).get("title")) or "")
        shared = rt.shared_ngrams(ours, man.get("transcript") or "")
        detail = (f"reference {ref.name}: {man.get('outlier_multiple')}x outlier; "
                  f"our hook/title vs their transcript: {len(shared)} shared 5-gram(s)")
        if shared:
            detail += " — e.g. '" + shared[0] + "'"
        return [_result("reference_distance", "NOTE" if shared else "PASS", detail,
                        "overlap means we are quoting the reference — rewrite in our own words" if shared
                        else "no phrase overlap; teardown metrics attached to the brief")]
    except Exception as exc:
        return [_result("reference_distance", "NOTE", f"reference check could not run ({exc})",
                        "fix tools/reference_teardown.py wiring")]


def check_package_advisories(brief_id, brief):
    """Advisory-only SHORT packaging signals (owner rule 10 Nov 2026): the pairing score and hook
    panel never block locally; they surface so authoring sees them. Blocking forms live in ship.py."""
    out = []
    try:
        import package_lint
        res = package_lint.pairing(brief, package_lint.cover_text_for(brief_id))
        if res is not None:
            notes = package_lint.advisory_notes(res)
            blocks = package_lint.blocking_errors(res)
            status = "PASS" if not blocks and not notes else "NOTE"
            detail = f"title \u00d7 cover score {res['score']}/100" + (("; " + "; ".join(blocks + notes)) if (blocks or notes) else "")
            fix = "run tools/package_lint.py <id>; the title and the cover must not repeat each other"
            out.append(_result("package_pairing", status, detail, fix))
            if blocks:
                out[-1]["status"] = "NOTE"  # blocks are enforced at approval time by ship.check
            out.append(out[-1].copy())
            out = out[:1]
    except Exception as exc:
        out.append(_result("package_pairing", "NOTE", f"pairing lint unavailable: {exc}", "check tools/package_lint.py imports"))
    try:
        sys.path.insert(0, str(ROOT / "tools" / "external" / "youtube-agent-skill"))
        import hookscore
        s0 = (brief.get("scenes") or [{}])[0]
        hook = f"{s0.get('heading','')} / {str(s0.get('say','')).split('. ')[0]}"
        parts, verdict, name, _hits = hookscore.score(hook)
        out.append(_result("hook_panel", "PASS" if verdict >= 72 else "NOTE",
                   f"hook {verdict}/100 [{name}] weakest {min(parts, key=parts.get)} {parts[min(parts, key=parts.get)]}",
                   "run tools/hook_panel.py formulas and rework the weakest property"))
    except Exception as exc:
        out.append(_result("hook_panel", "NOTE", f"hook panel unavailable: {exc}", ""))
    return out


def legacy_ids():
    path = ROOT / "config" / "legacy-briefs.json"
    return set(json.loads(path.read_text(encoding="utf-8")).get("briefs", {})) if path.exists() else set()


def check_ui_proof(brief_id, brief, phase="pre"):
    """The gate the cloud runs before it renders, run HERE first (owner, 2026-11-15).

    Actions run 43624761733 died in the voice job with "no product-evidence assets referenced" —
    a fact a local command could have answered in seconds, before a cloud cycle was spent on it.
    So the dispatch phase answers the same question locally, on the same assets, with the same
    code (tools/ui_proof_gate.py): does this short actually show the product?
    """
    sys.path.insert(0, str(ROOT / "tools"))
    import ui_proof_gate
    referenced = ui_proof_gate.referenced_assets(brief)
    if not referenced:
        return [_result("ui_proof", "BLOCK",
                        "no product-evidence assets referenced — the short would show no product UI at all",
                        "point a clip/image scene at the tool's own capture (evidence_clip / image in the brief)")]
    cap = _capture_id(brief)
    cap_dir = ROOT / "captures" / cap if cap else None
    if cap_dir is None or not cap_dir.is_dir():
        status = "NOTE" if phase == "pre" else "BLOCK"
        return [_result("ui_proof", status, f"capture pack not present locally: captures/{cap}",
                        f"run: python3 tools/capture_store.py pull-for {brief_id}")]
    tok = os.environ.get("NVIDIA_KEY") or os.environ.get("NVIDIA_API_KEY")
    findings, _report = ui_proof_gate.evaluate(brief, cap_dir, tok)
    if findings:
        return [_result("ui_proof", "BLOCK", "; ".join(findings[:4]),
                        "fix the capture (or the scene that points at it), then re-run")]
    return [_result("ui_proof", "PASS",
                    f"{len(referenced)} product-evidence asset(s) pass the UI proof gate"
                    + ("" if tok else " (VLM half skipped: NVIDIA_KEY not set)"))]


def _cloud_source_checks(brief_id, brief, *, with_release=True, with_cover=True):
    """Assets, capture-pack release and cover. For a LEGACY brief (its video already went out) these are
    NOTE, not BLOCK: it is not re-dispatched from the old brief, and a new render is a new decision."""
    results = check_assets_present(brief_id, brief)
    if with_release:
        results += check_capture_pack_release(brief_id, brief)
    if with_cover:
        results += check_cover(brief_id)
    if brief_id not in legacy_ids():
        return results
    for r in results:
        if r["status"] == "BLOCK":
            r["status"] = "NOTE"
            r["detail"] = "legacy (already published): " + r["detail"]
            r["fix"] = "only needed if this brief is ever re-rendered"
    return results


# Phases. Each later phase adds the checks that only become true after the previous stage:
#   pre       before the source stage: content, layout, assets on disk. Tracked/release/head/cover cannot
#             be true yet (they are produced by commit, push and render), so they are not run here.
#   dispatch  before a cloud render: the brief is committed, the capture pack is in the release, and
#             origin main equals HEAD (lessons 5, 6). The cover is not checked: it is extracted from the
#             render and approved after it.
#   full      before queueing: everything, including the reviewed cover matching the plan text.
PHASES = ("pre", "dispatch", "full")


def preflight(brief_id, phase="full", receipt_rel=None):
    if phase not in PHASES:
        raise ValueError(f"unknown phase {phase!r}")
    path = ROOT / "briefs" / f"{brief_id}.json"
    if not path.exists():
        return {"id": brief_id, "phase": phase, "verdict": "BLOCK", "results": [_result("brief", "BLOCK", "brief file not found", "check the id")]}
    try:
        brief = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"id": brief_id, "phase": phase, "verdict": "BLOCK", "results": [_result("brief", "BLOCK", f"unreadable: {exc}", "fix the JSON")]}
    layout = (check_graphics_layout(brief_id, path, brief) if brief.get("renderer") == "graphics"
              else check_layout(brief_id, path))
    results = (check_lint(brief_id, path) + check_studio_rules(brief)
               + check_queue_pin(brief_id, brief) + check_render(brief_id)
               + check_motion(brief_id, path) + check_media_aspect(brief_id, brief)
               + check_policy(brief_id, brief) + layout
               + check_workspace(brief_id) + check_short_qa_plan(brief_id, brief) + check_media_fallback(brief_id, brief)
               + check_package_advisories(brief_id, brief)
               + check_reference_advisories(brief_id, brief)
               + check_ui_proof(brief_id, brief, phase))
    if phase == "pre":
        results += _cloud_source_checks(brief_id, brief, with_release=False, with_cover=False)
    else:
        results += check_tracked(brief_id)
        results += _cloud_source_checks(brief_id, brief, with_release=True, with_cover=(phase == "full"))
        if phase == "dispatch":
            if not receipt_rel:
                results.append(_result("dispatch_head", "BLOCK", "no production receipt named for this dispatch", "build the receipt first"))
            else:
                results += check_dispatch_head(brief_id, receipt_rel)
    if phase == "full":
        results += check_publish_integrity(brief_id)
    verdict = "BLOCK" if any(r["status"] == "BLOCK" for r in results) else "PASS"
    return {"id": brief_id, "phase": phase, "verdict": verdict, "results": results}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--phase", choices=PHASES, default="full",
                    help="pre (before the source stage), dispatch (before a cloud render), "
                         "full (before queueing)")
    ap.add_argument("--receipt", help="the production receipt this dispatch names (dispatch phase)")
    args = ap.parse_args(argv)
    ids = args.ids
    if args.all:
        ids = sorted(p.stem for p in (ROOT / "briefs").glob("*.json"))
    if not ids:
        ap.print_usage()
        return 2
    reports = [preflight(i, phase=args.phase, receipt_rel=args.receipt) for i in ids]
    if args.json:
        print(json.dumps(reports, indent=2, ensure_ascii=False))
    else:
        for r in reports:
            print(f"{'PASS' if r['verdict'] == 'PASS' else 'BLOCK'}  {r['id']}")
            for x in r["results"]:
                tail = f"  -> {x['fix']}" if x["fix"] and x["status"] == "BLOCK" else ""
                print(f"   {x['status']:5} {x['check']:12} {x['detail']}{tail}")
    return 1 if any(r["verdict"] == "BLOCK" for r in reports) else 0


if __name__ == "__main__":
    sys.exit(main())
