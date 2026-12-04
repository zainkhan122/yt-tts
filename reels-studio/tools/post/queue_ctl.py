#!/usr/bin/env python3
"""Agent-operated queue controls. These edit local config only; commit to activate.

Enqueue defaults to HELD. Approval is separate from rendering/topic approval.
A live pilot must reach 'sent' on its selected platforms before daily activation.
"""
import argparse
import datetime as dt
from pathlib import Path
import sys

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lib.secrets import gh_token
from tools.post.common import config, fingerprint, iso, load_json, now_utc, parse_time, save_json, valid_id
from tools.post.media import read_kit
sys.path.insert(0, str(ROOT / "tools"))
import ship  # noqa: E402  (ship state: release pin, guard)


def panel_passed(video_id):
    """Watchability gate (owner 2026-10-18): a filled viewer panel with a PASS
    verdict must be on file before a video may be approved for queueing. The 8
    automatic QA gates measure technical validity only; this is the 'would a
    viewer stay' check, and it fails closed."""
    prod = ROOT / "research" / "production"
    if not prod.exists():
        return False
    for f in sorted(prod.glob("viewer-panel-*.md")):
        if video_id not in f.name:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        if "Panel result: PASS" in text and "Panel result: FAIL" not in text:
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("enqueue")
    p.add_argument("video_id", type=valid_id)
    p.add_argument("--tag", required=True)
    p.add_argument("--category", required=True, choices=["news", "tool", "repo"])
    p.add_argument("--priority", type=int, default=100)
    p.add_argument("--platforms", nargs="+", choices=["youtube", "instagram", "facebook"],
                   help="publish plan for this Short (default: the enabled Buffer channels). "
                        "Pass 'youtube' alone when Facebook/Instagram are scheduled separately, "
                        "so the Buffer publisher can never duplicate those posts.")
    p = sub.add_parser("approve")
    p.add_argument("video_ids", nargs="+", type=valid_id)
    p.add_argument("--reviewed-until", required=True, help="UTC/offset ISO timestamp, after rechecking facts/copy")
    p.add_argument("--platforms", nargs="+", choices=["youtube", "instagram", "facebook"])
    p = sub.add_parser("hold")
    p.add_argument("video_ids", nargs="+", type=valid_id)
    p = sub.add_parser("set-platforms")
    p.add_argument("video_ids", nargs="+", type=valid_id)
    p.add_argument("--platforms", nargs="+", required=True, choices=["youtube", "instagram", "facebook"])
    p.add_argument("--confirm", required=True, choices=["OWNER_APPROVED_PUBLISH_PLAN_CHANGE"])
    p = sub.add_parser("enable")
    p.add_argument("--confirm", required=True, choices=["OWNER_APPROVED_LIVE_POSTING"])
    sub.add_parser("disable")
    p = sub.add_parser("pilot-passed")
    p.add_argument("video_id", type=valid_id)
    args = ap.parse_args()
    cfg = config()
    path = ROOT / "queue/publish.json"
    data = load_json(path)
    now = now_utc()
    if args.cmd == "enqueue":
        if any(i["video_id"] == args.video_id for i in data["items"]):
            raise SystemExit("Already queued. Keep pinned assets; never overwrite a scheduled video URL.")
        b = load_json(ROOT / "briefs" / (args.video_id + ".json"))
        h = {"Accept": "application/vnd.github+json"}
        if gh_token():
            h["Authorization"] = "Bearer " + gh_token()
        r = requests.get(f"https://api.github.com/repos/{cfg['repository']}/releases/tags/{args.tag}", headers=h, timeout=30)
        r.raise_for_status()
        assets = {a["name"]: a for a in r.json()["assets"]}
        a, kit = assets[args.video_id + ".mp4"], assets[args.video_id + "-kit.zip"]
        item = {"video_id": args.video_id, "category": args.category, "priority": args.priority, "approval": "held",
                "platforms": args.platforms or [p for p, c in cfg["buffer"]["channels"].items() if c["enabled"]],
                "release_tag": args.tag, "asset_id": a["id"], "asset_size": a["size"], "asset_digest": a.get("digest"),
                "kit_asset_id": kit["id"], "kit_digest": kit.get("digest"),
                "media_path": f"media/{a['id']}/{args.video_id}.mp4", "title": b["seo"]["youtube"]["title"],
                "brief_sha256": fingerprint(b), "added_at": iso(now), "reviewed_at": None, "expires_at": None,
                "youtube_ai_generated": bool(b.get("contains_synthetic_media", False))}
        if b.get("contains_synthetic_media"):
            item["facebook_disclosure"] = "AI-generated narration and example imagery."
        # Pin the purpose-made cover for every platform so dedicated-cover review is reproducible.
        cover_receipt = load_json(ROOT / "research" / "production" / "cover-receipts" / (args.video_id + ".json"))
        item["cover_sha256"] = cover_receipt.get("cover_sha256")
        # Automatic review (STATE.md): the release asset digest pins the exact bytes at enqueue.
        item["review"] = ship.release_review(a.get("digest"), a.get("size"))
        read_kit(cfg, item)
        data["items"].append(item)
    elif args.cmd in {"approve", "hold"}:
        have = {i["video_id"] for i in data["items"]}
        if set(args.video_ids) - have:
            raise SystemExit("Not all IDs are queued")
        if args.cmd == "approve":
            expiry = parse_time(args.reviewed_until)
            if not now < expiry <= now + dt.timedelta(days=14):
                raise SystemExit("Review expiry must be in the next 14 days (use shorter windows for news/pricing)")
            # Every new approval, including legacy/custom-rendered items, needs inspection
            # of the exact final MP4. Existing provider schedules are not altered here.
            from tools.house_outro_gate import errors_for as outro_errors
            failures = {i['video_id']: outro_errors(i, root=ROOT) for i in data['items'] if i['video_id'] in args.video_ids}
            failures = {k: v for k, v in failures.items() if v}
            if failures:
                raise SystemExit('House-outro gate refused approval: ' + str(failures))
            from tools.dedicated_cover_gate import errors_for as cover_errors
            failures = {i['video_id']: cover_errors(i, root=ROOT) for i in data['items'] if i['video_id'] in args.video_ids}
            failures = {k: v for k, v in failures.items() if v}
            if failures:
                raise SystemExit('Dedicated-cover gate refused approval: ' + str(failures))
            # Ship guard (owner rule 5 Nov 2026): the scheduled file must be the reviewed file,
            # and brief, receipt, cover and panel must agree. Any drift refuses approval.
            drift = {v: ship.check(v, root=ROOT) for v in args.video_ids}
            drift = {v: e for v, e in drift.items() if e}
            if drift:
                raise SystemExit("Ship guard refused approval:\n" + "\n".join(
                    f"  {v}:\n    - " + "\n    - ".join(e) for v, e in drift.items()))
            missing = [v for v in args.video_ids if not panel_passed(v)]
            # The publish plan is decided at enqueue time. Changing it at approval time
            # used to happen silently (approve --platforms youtube) and could either
            # duplicate an already-scheduled Facebook/Instagram post or drop a platform
            # nobody scheduled. A change must now be declared.
            if args.platforms:
                changed = []
                for i in data["items"]:
                    if i["video_id"] not in args.video_ids:
                        continue
                    if sorted(i.get("platforms") or []) != sorted(args.platforms):
                        changed.append(f"{i['video_id']}: {i.get('platforms')} -> {args.platforms}")
                if changed:
                    raise SystemExit(
                        "Approval would change the publish plan of an already-queued item:\n  "
                        + "\n  ".join(changed)
                        + "\nThe plan is chosen at enqueue time (enqueue --platforms ...). "
                          "To change it, run: queue_ctl set-platforms <id> --platforms ... --confirm OWNER_APPROVED_PUBLISH_PLAN_CHANGE")
            # Lesson 21 (1 Nov): a YouTube Short's cover is reviewed before queueing, not after the send.
            platforms_now = args.platforms or [pl for i in data["items"] if i["video_id"] in args.video_ids for pl in i.get("platforms", [])]
            no_cover = [i["video_id"] for i in data["items"] if i["video_id"] in args.video_ids
                        and "youtube" in (args.platforms or i.get("platforms", [])) and not i.get("cover_sha256")]
            if no_cover:
                raise SystemExit("Shorts cover not approved for: " + ", ".join(no_cover) +
                                 " — run tools/youtube/cover_ctl.py extract <id>, look at the preview, then cover_ctl approve <id>")
            if missing:
                raise SystemExit("Viewer panel has not PASSed for: " + ", ".join(missing) +
                                 " — run tools/viewer_panel.py on the render, fill it honestly, "
                                 "and file it under research/production/ before queueing")
        for i in data["items"]:
            if i["video_id"] not in args.video_ids:
                continue
            i["approval"] = "approved" if args.cmd == "approve" else "held"
            if args.cmd == "approve":
                i["approved_panel_sha"] = ship.panel_sha(i["video_id"], ROOT)  # pin the panel that justified approval
                i["approved_cover_sha"] = i.get("cover_sha256")  # pin the cover that was approved
            if args.cmd == "approve":
                if i["category"] == "news" and expiry > now + dt.timedelta(hours=72):
                    raise SystemExit("News needs a fresh review within 72 hours")
                read_kit(cfg, i)
                i.update(reviewed_at=iso(now), expires_at=iso(expiry))
                if args.platforms:
                    i["platforms"] = args.platforms
    elif args.cmd == "set-platforms":
        have = {i["video_id"] for i in data["items"]}
        if set(args.video_ids) - have:
            raise SystemExit("Not all IDs are queued")
        for i in data["items"]:
            if i["video_id"] not in args.video_ids:
                continue
            before = list(i.get("platforms") or [])
            if sorted(before) == sorted(args.platforms):
                continue
            i["platforms"] = list(args.platforms)
            # Approval pins depend on the plan (a YouTube Short needs an approved cover),
            # so a plan change re-opens the item instead of keeping a stale approval.
            if i.get("approval") == "approved":
                i["approval"] = "held"
                i.pop("approved_panel_sha", None)
                i.pop("approved_cover_sha", None)
                i.pop("reviewed_at", None)
                i.pop("expires_at", None)
            print(f"{i['video_id']}: platforms {before} -> {i['platforms']}; approval reset to held")
    elif args.cmd in {"enable", "disable"}:
        cfg["enabled"] = args.cmd == "enable"
        save_json(ROOT / "config/publishing.json", cfg)
        print("Local publishing switch:", cfg["enabled"], "(commit required; daily mode still needs a verified live pilot)")
        return
    elif args.cmd == "pilot-passed":
        item = next(i for i in data["items"] if i["video_id"] == args.video_id)
        records = load_json(ROOT / "tracker/publications.json")["records"]
        for platform in item["platforms"]:
            rec = records.get(args.video_id + ":" + platform, {})
            if rec.get("state") != "sent" or not rec.get("external_url"):
                raise SystemExit("Pilot must be confirmed sent, with an external URL, on every selected platform")
        cfg["live_pilot_passed"] = True
        cfg["live_pilot_video"] = args.video_id
        save_json(ROOT / "config/publishing.json", cfg)
        print("Verified live pilot recorded; commit to allow daily queue runs")
        return
    save_json(path, data)
    print("Queue saved. No Buffer posts created. Commit changes to use them in the cloud.")


if __name__ == "__main__":
    main()
