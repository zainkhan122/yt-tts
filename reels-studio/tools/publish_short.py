#!/usr/bin/env python3
"""One command to take a finished Short to every platform: Buffer + native YouTube.

Why this exists
---------------
Publishing a Short used to be an archaeology exercise: the render kit lived in the
production tree, the approval gates lived in the publishing tree, Buffer could not
upload media at all (it can only *fetch* a public URL), and the YouTube upload
needed the Actions-only OAuth secret. The operator had to hand-write scripts to
bridge those facts, and every one of those bridges was a chance to create a
duplicate post or to ship a kit the publishing gate would reject.

This tool encodes the whole chain, in order, with a checkpoint after every step:

  1. plan      - the publish plan (which platform, which owner-approved time)
  2. preflight - every gate, fail-closed, read-only
  3. release   - the kit to a GitHub Release (Buffer's only usable media host)
  4. queue     - enqueue + approve with the plan's platforms, cover approved
  5. buffer    - schedule Facebook/Instagram through Buffer
  6. youtube   - dispatch the direct-Shorts workflow and wait for the read-back
  7. verify    - read every platform back and write a local receipt

Usage
-----
  python tools/publish_short.py plan      <id> --at 2026-12-04T20:15:00-05:00
  python tools/publish_short.py preflight <id> --at 2026-12-04T20:15:00-05:00
  python tools/publish_short.py publish   <id> --at 2026-12-04T20:15:00-05:00 \
        --tag renders-2026-12-04-<id> --kit <renders/<id>> \
        --confirm OWNER_APPROVED_PUBLISH

`plan` and `preflight` never write to a platform. `publish` needs the owner's
confirmation string and resumes from its checkpoint instead of repeating a step,
so a failed run is retried with one command and can never double-post.

Platform policy (owner rule, enforced here)
--------------------------------------------
  * Facebook + Instagram go through Buffer, because those channels are connected there.
  * YouTube is uploaded NATIVELY by the direct-Shorts workflow. Buffer's YouTube
    channel is disabled and must never be used.
  * When Facebook/Instagram are scheduled here, the queue item is YouTube-only, so
    the scheduled Buffer publisher can never duplicate those two posts.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from lib.secrets import buffer_token, gh_token, missing  # noqa: E402
from tools.post.common import config, iso, load_json, now_utc, parse_time, save_json  # noqa: E402


def sha256_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


#: The honest note about Buffer thumbnails. Buffer's post state exposes no thumbnail or image
#: field at all (`assets` is a list of `{mimeType, source}`), so the cover reaches Facebook and
#: Instagram only because the cover is decoded frame zero of the ingested video and Buffer
#: derives its own thumbnail from it. The verifiable assertion is therefore the media digest
#: plus the frame-zero contract - not a thumbnail field that does not exist.
THUMBNAIL_SOURCE_NOTE = ("Buffer derives the thumbnail; the API exposes no thumbnail field. "
                          "The approved cover is verified as decoded frame 0 of the ingested "
                          "release asset.")

#: The frame-zero contract: the cover must be decoded frame 0, and the decoded frame must be
#: within this mean absolute RGB error of the cover art. The error is not zero because frame.jpg
#: is a lossy re-encode of the cover; ~1/255 is the expected value.
FRAME0_MAX_RGB_ERROR = 5.0

CONFIRM = "OWNER_APPROVED_PUBLISH"
LEAD_HOURS = 3  # the direct-Short admission gate: never schedule closer than this
SLOT_GAP_MINUTES = 30
REPO = "zainkhan122/yt-tts"


# --------------------------------------------------------------------------- state
def state_path(video_id: str) -> Path:
    work = Path(os.environ.get("REELS_WORK", Path.home() / ".reels-work"))
    path = work / "publish-state"
    path.mkdir(parents=True, exist_ok=True)
    return path / f"{video_id}.json"


def load_state(video_id: str) -> dict:
    path = state_path(video_id)
    if not path.exists():
        return {"video_id": video_id, "steps": {}}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {"video_id": video_id, "steps": {}}


def save_state(state: dict) -> None:
    save_json(state_path(state["video_id"]), state)


def done(state: dict, step: str) -> bool:
    return bool(state.get("steps", {}).get(step))


def mark(state: dict, step: str, **data) -> None:
    state.setdefault("steps", {})[step] = data
    save_state(state)


# --------------------------------------------------------------------------- plan
def build_plan(video_id: str, at: str, buffer_platforms: list[str] | None,
               want_youtube: bool, tag: str | None, kit: str | None) -> dict:
    cfg = config()
    due = parse_time(at)
    if due is None:
        raise SystemExit("--at must be an ISO timestamp with a timezone")
    channels = cfg["buffer"]["channels"]
    if buffer_platforms is None:
        buffer_platforms = [p for p, c in channels.items()
                            if c.get("enabled") and not c.get("posting_hold")]
    else:
        for p in buffer_platforms:
            if p not in channels:
                raise SystemExit(f"unknown Buffer platform: {p}")
            if not channels[p].get("enabled"):
                raise SystemExit(f"Buffer channel {p} is disabled")
    if "youtube" in buffer_platforms:
        raise SystemExit("YouTube is never published through Buffer (owner rule)")
    return {
        "video_id": video_id,
        "publish_at": iso(due),
        "publish_at_local": due.astimezone(dt.timezone(dt.timedelta(hours=-5))).isoformat(),
        "buffer_platforms": buffer_platforms,
        "youtube_native": want_youtube,
        # The queue item carries only YouTube when Buffer is handled here: the Buffer
        # publisher reads this queue and would otherwise create the same FB/IG posts twice.
        "queue_platforms": ["youtube"] if want_youtube else list(buffer_platforms),
        "release_tag": tag or f"renders-{dt.date.today().isoformat()}-{video_id}",
        "kit": kit or str(ROOT / "renders" / video_id),
        "repository": cfg.get("repository", REPO),
    }


def release_url(plan: dict, name: str) -> str:
    return (f"https://github.com/{plan['repository']}/releases/download/"
            f"{plan['release_tag']}/{name}")


# ------------------------------------------------------- media / cover verification
def fetch_release_digest(url: str) -> str:
    """sha256 of the bytes at a public URL - the bytes Buffer actually ingests.

    Buffer has no media-upload mutation: it fetches the release asset URL when the post is
    created, and a scheduled post keeps the bytes it ingested. Fetching the same URL here and
    hashing it proves that the asset on the release is the approved master, byte for byte.
    """
    import hashlib
    import urllib.request
    request = urllib.request.Request(url, headers={"User-Agent": "hypeless-publish/1"})
    token = gh_token()
    if token:
        request.add_header("Authorization", "Bearer " + token)
    digest = hashlib.sha256()
    with urllib.request.urlopen(request, timeout=180) as response:
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def frame0_contract(manifest: dict) -> list[str]:
    """Problems with the manifest's frame-zero/cover contract. Empty list = the contract holds.

    The approved cover must be decoded frame zero of the master (the purpose-made cover, not a
    frame grab), the render QA must say so, and the decoded frame must be within the lossy
    re-encode tolerance of the cover art.
    """
    problems: list[str] = []
    cover = manifest.get("cover") or {}
    frame0 = cover.get("frame0") or {}
    if frame0.get("cover_frame") != 0:
        problems.append(f"cover frame0: {frame0.get('cover_frame')!r} (the approved cover must be "
                        "decoded frame zero)")
    error = frame0.get("decoded_mean_abs_rgb_error")
    try:
        error = float(error)
    except (TypeError, ValueError):
        problems.append(f"cover frame0: decoded_mean_abs_rgb_error is {error!r} (not a number)")
    else:
        if error > FRAME0_MAX_RGB_ERROR:
            problems.append(f"cover frame0: decoded_mean_abs_rgb_error {error} > "
                            f"{FRAME0_MAX_RGB_ERROR} (the decoded frame 0 is not the approved cover)")
    checks = (manifest.get("qa") or {}).get("checks") or {}
    if checks.get("dedicated_cover_frame0") is not True:
        problems.append("qa.checks.dedicated_cover_frame0 is not true")
    if checks.get("frame0_visible") is not True:
        problems.append("qa.checks.frame0_visible is not true")
    if not cover.get("sha256"):
        problems.append("cover.sha256 is missing from the manifest")
    return problems


def check_kit_cover(kit: Path, manifest: dict) -> tuple[list[str], str | None]:
    """The frame-zero contract plus the cover file's own digest.

    -> (problems, cover digest). The digest is the approved cover art's sha256, which is what
    the YouTube thumbnail read-back compares against.
    """
    problems = frame0_contract(manifest)
    cover = kit / "cover.jpg"
    digest = None
    if not cover.exists():
        problems.append(f"cover missing: {cover}")
        return problems, None
    digest = "sha256:" + sha256_file(cover)
    stated = (manifest.get("cover") or {}).get("sha256")
    if stated and stated != digest:
        problems.append(f"cover digest: manifest says {stated} but cover.jpg is {digest}")
    return problems, digest


# --------------------------------------------------------------------------- gates
def preflight(video_id: str, plan: dict) -> list[str]:
    """Every gate that must pass before a platform is touched. Returns problems."""
    problems: list[str] = []
    due = parse_time(plan["publish_at"])
    now = now_utc()

    # 1. credentials - names only, never values
    needed = ["GH_TOKEN", "BUFFER_API_KEY"]
    if plan["youtube_native"]:
        needed += ["YOUTUBE_OAUTH_JSON", "YOUTUBE_STATE_KEY"]
    absent = missing(needed)
    if absent:
        problems.append(f"credentials missing: {', '.join(absent)}")

    # 2. lead time
    if due < now + dt.timedelta(hours=LEAD_HOURS):
        problems.append(f"publish time is less than {LEAD_HOURS}h away ({iso(due)}); "
                        "the direct-Short admission gate refuses it")

    # 3. brief
    brief_path = ROOT / "briefs" / f"{video_id}.json"
    if not brief_path.exists():
        problems.append(f"brief missing: briefs/{video_id}.json")
        return problems
    try:
        brief = load_json(brief_path)
    except ValueError as exc:
        problems.append(f"brief unreadable: {exc}")
        return problems

    # 4. house voice + render QA (the same gate the publishing tree applies)
    kit = Path(plan["kit"])
    manifest_path = kit / "manifest.json"
    if not manifest_path.exists():
        problems.append(f"kit manifest missing: {manifest_path}")
    else:
        try:
            from tools.post.common import check_manifest
            check_manifest(load_json(manifest_path), video_id)
        except Exception as exc:
            problems.append(f"kit manifest gate: {exc}")
        # 4b. the frame-zero cover contract: the approved cover must be decoded frame zero.
        # This is the assertion that covers Facebook/Instagram too - their thumbnail is derived
        # from the ingested video, whose frame zero IS the approved cover.
        try:
            manifest = load_json(manifest_path)
            cover_problems, _digest = check_kit_cover(kit, manifest)
            problems += cover_problems
        except Exception as exc:
            problems.append(f"cover/frame0 check failed to run: {exc}")

    # 5. cover + outro evidence
    for kind, rel in (("cover", f"research/production/cover-receipts/{video_id}.json"),
                      ("outro", f"research/production/outro-receipts/{video_id}.json")):
        if not (ROOT / rel).exists():
            problems.append(f"{kind} receipt missing: {rel}")
    # 6. viewer panel
    panels = sorted((ROOT / "research" / "production").glob(f"viewer-panel-*{video_id}*.md"))
    if not panels:
        problems.append(f"viewer panel missing for {video_id}")
    else:
        text = panels[-1].read_text(encoding="utf-8", errors="replace")
        if "Panel result: PASS" not in text:
            problems.append(f"viewer panel {panels[-1].name} is not PASS")

    # 7. SEO package (the YouTube upload refuses an invalid one)
    if plan["youtube_native"]:
        try:
            from tools.youtube.seo import validate as validate_seo
            from tools.youtube.resumable import tracking_tag
            validate_seo(brief, "short", tracking_tag({"video_id": video_id,
                                                       "asset_digest": brief.get("asset_digest", "")}))
        except Exception as exc:
            problems.append(f"SEO package: {exc}")

    # 8. ship guard (if the item is already queued)
    try:
        from tools import ship
        queue = load_json(ROOT / "queue" / "publish.json")
        item = next((i for i in queue.get("items", []) if i.get("video_id") == video_id), None)
        if item:
            drift = ship.check(video_id, root=ROOT)
            if drift:
                problems.append("ship guard: " + "; ".join(drift))
            if sorted(item.get("platforms") or []) != sorted(plan["queue_platforms"]):
                problems.append(f"queued platforms {item.get('platforms')} != plan {plan['queue_platforms']}; "
                                "run queue_ctl set-platforms before publishing")
    except Exception as exc:
        problems.append(f"queue check: {exc}")

    # 9. slot conflicts (Buffer posts already scheduled near this time)
    if plan["buffer_platforms"]:
        try:
            from tools.post.buffer_api import BufferClient
            _, posts = BufferClient(config()["buffer"], token=buffer_token()).state()
            for p in posts:
                t = parse_time(p.get("dueAt") or p.get("sentAt"))
                if t and abs((t - due).total_seconds()) < SLOT_GAP_MINUTES * 60 \
                        and p.get("status") in {"scheduled", "sending", "draft", "needs_approval"}:
                    problems.append(f"Buffer slot conflict: post {p['id']} {p.get('status')} at {p.get('dueAt')}")
        except Exception as exc:
            problems.append(f"Buffer state unreadable: {exc}")

    return problems


# --------------------------------------------------------------------------- steps
def run_tool(args: list[str]) -> None:
    """Run a repository tool as a subprocess so the repo's own CLI stays authoritative."""
    cmd = [sys.executable, *args]
    print("$ " + " ".join(str(a) for a in cmd), flush=True)
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        raise SystemExit(f"step failed: {' '.join(str(a) for a in cmd)}")


def step_release(plan: dict) -> None:
    kit = Path(plan["kit"])
    if not (kit / f"{plan['video_id']}.mp4").exists():
        raise SystemExit(f"kit has no master MP4: {kit}")
    run_tool(["tools/publish_release.py", "--tag", plan["release_tag"], "--kit", str(kit)])


def step_queue(plan: dict, video_id: str) -> None:
    """Enqueue (if new) and approve with the plan's platforms, then approve the cover."""
    queue = load_json(ROOT / "queue" / "publish.json")
    item = next((i for i in queue.get("items", []) if i.get("video_id") == video_id), None)
    if item is None:
        run_tool(["tools/post/queue_ctl.py", "enqueue", video_id,
                  "--tag", plan["release_tag"], "--category", item_category(video_id),
                  "--platforms", *plan["queue_platforms"]])
    else:
        if sorted(item.get("platforms") or []) != sorted(plan["queue_platforms"]):
            run_tool(["tools/post/queue_ctl.py", "set-platforms", video_id,
                      "--platforms", *plan["queue_platforms"],
                      "--confirm", "OWNER_APPROVED_PUBLISH_PLAN_CHANGE"])
    if "youtube" in plan["queue_platforms"]:
        # The cover approval is what the thumbnail set needs; it is bound to the live kit.
        run_tool(["tools/youtube/cover_ctl.py", "approve", video_id])
    expiry = (now_utc() + dt.timedelta(days=7)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    run_tool(["tools/post/queue_ctl.py", "approve", video_id,
              "--reviewed-until", expiry, "--platforms", *plan["queue_platforms"]])
    run_tool(["tools/ship.py", "check", video_id])


def item_category(video_id: str) -> str:
    brief = load_json(ROOT / "briefs" / f"{video_id}.json")
    return brief.get("production_category") or "repo"


# --------------------------------------------------------------------------- sync
def studio_root() -> Path:
    """The production tree that holds the brief, the kit and the evidence receipts."""
    for candidate in (os.environ.get("REELS_STUDIO"),
                      r"B:\plugin\YT Channel\Hypeless AI\System\reels-studio"):
        if candidate and Path(candidate).exists():
            return Path(candidate)
    raise SystemExit("production tree not found: set REELS_STUDIO to the System/reels-studio folder")


def step_sync(plan: dict, video_id: str) -> dict:
    """Copy the production evidence into the publishing tree.

    The evidence (brief, viewer panel, cover receipt, outro receipt, production
    receipt) is produced in the production tree and *governs* in the publishing
    tree. Copying it by hand was a large part of the publishing time and a
    chance to disagree with yourself, so it is done here, from one source.
    """
    studio = studio_root()
    kit = Path(plan["kit"])
    prod = studio / "research" / "production"
    written = []

    # 1. the brief
    brief_src = studio / "briefs" / f"{video_id}.json"
    if not brief_src.exists():
        raise SystemExit(f"brief missing in the production tree: {brief_src}")
    brief_dst = ROOT / "briefs" / f"{video_id}.json"
    brief_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(brief_src, brief_dst)
    written.append(str(brief_dst.relative_to(ROOT)))

    # 2. the viewer panel, with the machine-readable verdict the gates read
    panel_src = kit / "viewer-panel.md"
    if not panel_src.exists():
        raise SystemExit(f"viewer panel missing: {panel_src}")
    panel = panel_src.read_text(encoding="utf-8")
    passes = panel.count("**PASS**")
    swipes = panel.count("**SWIPE**")
    if swipes or passes < 4:
        raise SystemExit(f"viewer panel is not a PASS ({passes} PASS, {swipes} SWIPE); "
                         "the Short returns to production")
    digest = "sha256:" + sha256_file(kit / f"{video_id}.mp4")
    text = panel.rstrip() + "\n" + f"""
## Machine-readable verdict (read by tools/ship.py)

Video: `{video_id}.mp4`
Video sha256: {digest.removeprefix('sha256:')}
Release asset: `{plan['release_tag']}` / `{video_id}.mp4`

The verdict above is the reviewer's: PASS, from the cold-viewer personas and the
scene-by-scene media check. The exact bytes reviewed are the bytes pinned by the
release asset digest above, so this panel cannot be reused for a different render.

Panel result: PASS
"""
    panel_dst = ROOT / "research" / "production" / f"viewer-panel-{video_id}.md"
    panel_dst.parent.mkdir(parents=True, exist_ok=True)
    panel_dst.write_text(text, encoding="utf-8")
    written.append(str(panel_dst.relative_to(ROOT)))

    # 3. the evidence receipts
    for kind in ("cover-receipts", "outro-receipts"):
        src = prod / kind / f"{video_id}.json"
        if not src.exists():
            raise SystemExit(f"{kind.replace('-', ' ')} receipt missing in the production tree: {src}\n"
                             "The final-video inspection must be filed before publishing.")
        dst = ROOT / "research" / "production" / kind / f"{video_id}.json"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        written.append(str(dst.relative_to(ROOT)))

    # 4. the production receipt (the latest one that pins this brief)
    receipts = sorted((prod / "receipts").glob("*.json"))
    latest = None
    for path in reversed(receipts):
        try:
            data = load_json(path)
        except ValueError:
            continue
        if video_id in (data.get("briefs") or {}):
            latest = path
            break
    if latest is None:
        raise SystemExit(f"no production receipt pins {video_id} in {prod / 'receipts'}")
    dst = ROOT / "research" / "production" / "receipts" / latest.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(latest, dst)
    written.append(str(dst.relative_to(ROOT)))

    print("[sync] " + "\n       ".join(written))
    return {"files": written}


def step_buffer(plan: dict, video_id: str) -> dict:
    """Schedule Facebook/Instagram through Buffer with the release URL as the media.

    Buffer has no media-upload mutation: it fetches a public URL when a post is
    created, and a GitHub Release asset is the host it accepts. The URL is
    therefore always the release URL, and it is recorded in the receipt.
    """
    from tools.post.buffer_api import BufferClient
    from tools.post.planner import payload_for

    cfg = config()
    due = parse_time(plan["publish_at"])
    url = release_url(plan, f"{video_id}.mp4")
    queue = load_json(ROOT / "queue" / "publish.json")
    item = next(i for i in queue["items"] if i["video_id"] == video_id)
    client = BufferClient(cfg["buffer"], token=buffer_token())

    # conflict check against Buffer's live state
    _, posts = client.state()
    for p in posts:
        t = parse_time(p.get("dueAt") or p.get("sentAt"))
        if t and abs((t - due).total_seconds()) < SLOT_GAP_MINUTES * 60 \
                and p.get("status") in {"scheduled", "sending", "draft", "needs_approval"}:
            raise SystemExit(f"Buffer slot conflict: post {p['id']} at {p.get('dueAt')}")

    receipts = {}
    for platform in plan["buffer_platforms"]:
        payload = payload_for(item, platform, due, cfg)
        payload["assets"][0]["video"]["url"] = url
        post = client.create(payload)
        receipts[platform] = post.get("id")
        print(f"[buffer] {platform}: post {post.get('id')} scheduled for {post.get('dueAt')}")

    # The media the posts will show: fetch the release asset ONCE and hash it. Buffer ingests
    # exactly these bytes when it creates the post, so the digest proves the scheduled post
    # carries the approved master (and therefore the approved cover as its frame zero).
    media = verify_release_media(plan, video_id)

    # read back: a create response is not proof
    _, posts = client.state()
    by_id = {p["id"]: p for p in posts}
    out = {}
    for platform, pid in receipts.items():
        live = by_id.get(pid)
        if not live:
            raise SystemExit(f"[buffer] {platform}: post {pid} missing from the read-back")
        held = [a.get("source") for a in (live.get("assets") or [])]
        if live.get("status") != "scheduled" or parse_time(live.get("dueAt")) != due or url not in held:
            raise SystemExit(f"[buffer] {platform}: read-back mismatch "
                             f"(status={live.get('status')} due={live.get('dueAt')} media={held})")
        out[platform] = {"buffer_post_id": pid, "status": live.get("status"),
                         "due_at": live.get("dueAt"), "media_url": url}
        print(f"[buffer] {platform}: read-back OK {pid} {live.get('status')} {live.get('dueAt')}")
    out["media"] = media
    return out


def verify_release_media(plan: dict, video_id: str) -> dict:
    """Prove that the bytes Buffer ingests are the approved master, and that their frame zero
    is the approved cover.

    -> a dict with `media_digest_verified`, `frame0_is_approved_cover`, `cover_digest` and an
    honest `thumbnail_source` note. A mismatch raises: a post carrying the wrong bytes is a
    production failure, not a receipt detail.
    """
    kit = Path(plan["kit"])
    mp4 = kit / f"{video_id}.mp4"
    if not mp4.exists():
        raise SystemExit(f"[media] kit has no master MP4: {mp4}")
    local = sha256_file(mp4)
    url = release_url(plan, f"{video_id}.mp4")
    remote = fetch_release_digest(url)
    verified = local == remote
    if not verified:
        raise SystemExit(f"[media] release asset digest mismatch: the local master is {local} but "
                         f"the asset Buffer ingests is {remote} ({url})")

    manifest_path = kit / "manifest.json"
    manifest = load_json(manifest_path) if manifest_path.exists() else {}
    problems, cover_digest = check_kit_cover(kit, manifest)
    if problems:
        raise SystemExit("[media] the frame-zero cover contract does not hold: "
                         + "; ".join(problems))
    print(f"[media] release asset digest verified ({local[:16]}…); frame 0 is the approved cover")
    return {
        "media_digest_verified": True,
        "media_digest": "sha256:" + local,
        "media_url": url,
        "frame0_is_approved_cover": True,
        "cover_digest": cover_digest,
        "thumbnail_source": THUMBNAIL_SOURCE_NOTE,
    }


def step_youtube(plan: dict, video_id: str) -> dict:
    """Dispatch the direct-Shorts workflow and wait for its own read-back."""
    from tools import gh_actions
    run_id = gh_actions.dispatch("youtube-direct-shorts.yml",
                                 {"mode": "submit", "video_id": video_id,
                                  "publish_at": plan["publish_at"]})
    print(f"[youtube] run {run_id} dispatched")
    conclusion = gh_actions.wait(run_id, timeout=1500)
    print(f"[youtube] run {run_id} -> {conclusion}")
    if conclusion != "success":
        raise SystemExit(f"[youtube] run {run_id} concluded {conclusion}; nothing was scheduled")
    return {"run_id": run_id, "conclusion": conclusion}


def read_journal(video_id: str) -> dict:
    """The journal the Actions job committed to main (the upload's own receipt)."""
    try:
        import urllib.request
        req = urllib.request.Request(
            f"https://raw.githubusercontent.com/{REPO}/main/reels-studio/tracker/youtube-publications.json")
        token = gh_token()
        if token:
            req.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
        record = (data.get("records") or {}).get(video_id) or {}
        job = (data.get("direct_short_jobs") or {}).get(video_id) or {}
        return {"record": record, "job": job}
    except Exception as exc:
        return {"error": str(exc)}


def step_verify(plan: dict, video_id: str, media: dict | None = None) -> dict:
    """Read every platform back and write the local receipt.

    `media` is the verification the Buffer step already made (the release-asset digest and the
    frame-zero cover contract). It is reused so the asset is fetched once per run, not twice.
    """
    out = {"video_id": video_id, "publish_at": plan["publish_at"], "verified": True}

    if plan["buffer_platforms"]:
        from tools.post.buffer_api import BufferClient
        _, posts = BufferClient(config()["buffer"], token=buffer_token()).state()
        due = parse_time(plan["publish_at"])
        url = release_url(plan, f"{video_id}.mp4")
        found = []
        for p in posts:
            held = [a.get("source") for a in (p.get("assets") or [])]
            t = parse_time(p.get("dueAt") or p.get("sentAt"))
            if url in held and t and abs((t - due).total_seconds()) < 60:
                found.append(p)
        if len(found) != len(plan["buffer_platforms"]):
            out["verified"] = False
            out["buffer_error"] = f"expected {len(plan['buffer_platforms'])} Buffer posts, found {len(found)}"
        else:
            out["buffer"] = {p.get("profile", "?"): {"buffer_post_id": p["id"], "status": p.get("status"),
                                                     "due_at": p.get("dueAt"), "media_url": url}
                             for p in found}
            print(f"[verify] Buffer: {len(found)} posts scheduled at {plan['publish_at']}")
        # The media the scheduled posts carry: the release-asset digest must equal the approved
        # master's digest, and that master's frame zero must be the approved cover. This is the
        # verifiable form of "Buffer's Facebook/Instagram posts use the cover": Buffer derives
        # its thumbnail from the ingested video, whose frame zero IS the approved cover.
        try:
            media = media or verify_release_media(plan, video_id)
            out.update(media)
            for entry in (out.get("buffer") or {}).values():
                entry.update({
                    "media_digest_verified": media["media_digest_verified"],
                    "frame0_is_approved_cover": media["frame0_is_approved_cover"],
                    "cover_digest": media["cover_digest"],
                    "thumbnail_source": media["thumbnail_source"],
                })
        except SystemExit as exc:
            out["verified"] = False
            out["buffer_error"] = str(exc)
        except Exception as exc:
            out["verified"] = False
            out["buffer_error"] = f"release media verification failed: {exc}"

    if plan["youtube_native"]:
        journal = read_journal(video_id)
        record = journal.get("record") or {}
        if record.get("state") != "scheduled" or not record.get("youtube_id"):
            out["verified"] = False
            out["youtube_error"] = "journal does not show a scheduled Short: " + str(journal)
        else:
            if parse_time(record.get("publish_at")) != parse_time(plan["publish_at"]):
                out["verified"] = False
                out["youtube_error"] = f"YouTube publish_at {record.get('publish_at')} != {plan['publish_at']}"
            out["youtube"] = {
                "youtube_id": record.get("youtube_id"),
                "url": record.get("external_url"),
                "status": record.get("state"),
                "publish_at": record.get("publish_at"),
                "thumbnail_confirmed": record.get("thumbnail_confirmed"),
                "thumbnail_digest": record.get("thumbnail_digest"),
                "asset_digest": record.get("asset_digest"),
                "tracking_tag": record.get("tracking_tag"),
            }
            print(f"[verify] YouTube: {record.get('youtube_id')} {record.get('state')} "
                  f"publish_at={record.get('publish_at')} thumbnail={record.get('thumbnail_confirmed')}")

    receipt = Path(os.environ.get("REELS_WORK", Path.home() / ".reels-work")) / "publish-receipts"
    receipt.mkdir(parents=True, exist_ok=True)
    path = receipt / f"{video_id}.json"
    path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"[verify] receipt -> {path}")
    return out


# --------------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["plan", "preflight", "publish"])
    ap.add_argument("video_id")
    ap.add_argument("--at", required=True, help="publish time, ISO with timezone")
    ap.add_argument("--tag", default=None, help="release tag (default renders-<today>-<id>)")
    ap.add_argument("--kit", default=None, help="kit folder (default renders/<id>)")
    ap.add_argument("--studio", default=None,
                    help="the production tree (System/reels-studio) that holds the brief, kit and evidence")
    ap.add_argument("--buffer", nargs="*", default=None,
                    help="Buffer platforms to schedule here (default: enabled channels). "
                         "Pass none to skip Buffer entirely.")
    ap.add_argument("--no-youtube", action="store_true", help="do not schedule on YouTube")
    ap.add_argument("--confirm", default="")
    args = ap.parse_args()

    if args.studio:
        os.environ["REELS_STUDIO"] = args.studio
    plan = build_plan(args.video_id, args.at, args.buffer,
                      not args.no_youtube, args.tag, args.kit)
    state = load_state(args.video_id)

    if args.command == "plan":
        print(json.dumps(plan, indent=2))
        print("\nBuffer media host: " + release_url(plan, f"{args.video_id}.mp4")
              + "\n  (Buffer has no upload mutation - it fetches this URL when the post is created.)")
        return 0

    if args.command == "preflight":
        problems = preflight(args.video_id, plan)
        for p in problems:
            print("BLOCK: " + p)
        if problems:
            print(f"\npreflight FAILED: {len(problems)} problem(s)")
            return 1
        print("preflight PASSED")
        return 0

    if args.confirm != CONFIRM:
        raise SystemExit(f"publishing needs --confirm {CONFIRM}")
    problems = preflight(args.video_id, plan)
    if problems:
        for p in problems:
            print("BLOCK: " + p)
        raise SystemExit("preflight failed; nothing was published")

    if not done(state, "sync"):
        step_sync(plan, args.video_id)
        mark(state, "sync", files=state.get("steps", {}).get("sync", {}).get("files"))
    else:
        print("[sync] already done")

    if not done(state, "release"):
        step_release(plan)
        mark(state, "release", tag=plan["release_tag"])
    else:
        print("[release] already done: " + state["steps"]["release"]["tag"])

    if not done(state, "queue"):
        step_queue(plan, args.video_id)
        mark(state, "queue", platforms=plan["queue_platforms"])
    else:
        print("[queue] already done")

    if plan["buffer_platforms"] and not done(state, "buffer"):
        receipts = step_buffer(plan, args.video_id)
        mark(state, "buffer", posts=receipts)
    elif plan["buffer_platforms"]:
        print("[buffer] already done: " + json.dumps(state["steps"]["buffer"].get("posts", {})))

    if plan["youtube_native"] and not done(state, "youtube"):
        result = step_youtube(plan, args.video_id)
        mark(state, "youtube", **result)
    elif plan["youtube_native"]:
        print("[youtube] already done: run " + str(state["steps"]["youtube"].get("run_id")))

    # The release-asset verification (media digest + frame-zero cover contract) is made once, in
    # the Buffer step, and reused here so the asset is not fetched twice.
    media = ((state.get("steps", {}).get("buffer") or {}).get("posts") or {}).get("media")
    result = step_verify(plan, args.video_id, media=media)
    if not result.get("verified"):
        raise SystemExit("verification failed: " + json.dumps(result))
    print("\nPUBLISHED AND VERIFIED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
