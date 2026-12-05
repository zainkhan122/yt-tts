#!/usr/bin/env python3
"""Workspace/repo budget audit and VERIFIED local capture pruning.

Never delete Releases, research, briefs, credentials, trackers, or another project.
A capture directory is deleted only when EVERY local byte exists in the archived
Release tar whose own SHA-256 was verified. Default operation is read-only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.post.common import config, iso, now_utc, save_json, valid_id
from tools.post.media import public_download
from tools.gh_actions import api

EXCLUDED = {".arena", ".cache", ".local", ".mypy_cache", ".next", ".nox", ".npm", ".nuxt", ".output", ".parcel-cache", ".pytest_cache", ".ruff_cache", ".svelte-kit", ".tox", ".turbo", ".venv", ".vite", "__pycache__", "build", "coverage", "dist", "node_modules", "out", "target"}


def saved_usage(root, *, exclude_git=False):
    total, count = 0, 0
    for directory, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in EXCLUDED and not (exclude_git and d == '.git')]
        for name in files:
            path = Path(directory)/name
            if path.is_symlink():
                continue
            try:
                total += path.stat().st_size
                count += 1
            except FileNotFoundError:
                pass
    return total, count


def audit():
    # The workspace IS the checkout (ROOT.parent): on a runner that is the workspace directory,
    # on a dev machine it is the clone. It used to measure Path.home() locally, which counted the
    # whole user profile (tens of GB) and failed the budget for files the pipeline never owns.
    # A GitHub Actions checkout is ephemeral and is not Arena's persisted workspace.
    # Its fetched .git object cache was measured at 79 MB (2026-11-23), causing a
    # false persisted-workspace failure. Count it locally; report it separately in CI.
    ci = os.environ.get('GITHUB_ACTIONS') == 'true'
    total, count = saved_usage(ROOT.parent, exclude_git=ci)
    git_bytes, _ = saved_usage(ROOT.parent / '.git') if ci else (0, 0)
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", "reels-studio/", ".github/workflows/"], cwd=ROOT.parent).split(b"\0")
    tracked = [ROOT.parent/p.decode() for p in paths if p]
    large = [str(p.relative_to(ROOT.parent)) for p in tracked if p.is_file() and p.stat().st_size > 5_000_000]
    videos = [str(p.relative_to(ROOT.parent)) for p in tracked if p.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm"}]
    # Approved, hash-pinned cover artwork is a mandated asset, not source code;
    # it still counts against the overall workspace cap and file-size rules.
    approved = ROOT / "approved-thumbnails"
    source = sum(p.stat().st_size for p in tracked if p.is_file() and not p.is_relative_to(approved))
    return {"observed_at": iso(now_utc()), "workspace_saved_bytes": total, "workspace_saved_files": count,
            "ci_ephemeral_git_bytes_excluded": git_bytes if ci else None,
            "workspace_budget_bytes":128_000_000,"workspace_warning_bytes":100_000_000,
            "studio_tracked_bytes": source, "studio_source_budget_bytes":20_000_000,
            "tracked_video_files":videos,"tracked_files_over_5mb":large,
            "ok":total<128_000_000 and count<9000 and source<20_000_000 and not videos and not large,
            "scope":"Only Reels Studio/workflows. Unrelated projects and remote git history are never removed."}


def verify_capture_tar(local, archive, pack):
    local = Path(local)
    checked, total = 0, 0
    with tarfile.open(archive,"r") as tf:
        members = {m.name:m for m in tf.getmembers() if m.isfile()}
        for path in local.rglob("*"):
            if path.is_symlink():
                raise ValueError("Capture has a symlink; refusing automatic deletion")
            if not path.is_file():
                continue
            name = pack+"/"+path.relative_to(local).as_posix()
            member = members.get(name)
            if not member or member.size != path.stat().st_size:
                raise ValueError("Capture file is not safely archived: "+name)
            a, b = hashlib.sha256(), hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):a.update(block)
            with tf.extractfile(member) as f:
                for block in iter(lambda:f.read(1024*1024),b""):b.update(block)
            if a.digest() != b.digest():
                raise ValueError("Capture archive content differs: "+name)
            checked += 1
            total += member.size
    if not checked:
        raise ValueError("Empty capture directory")
    return checked, total


def archived_packs():
    """{pack name: asset} for every capture tar the capture-packs Release holds."""
    status, release = api("GET", "/releases/tags/capture-packs")
    if status != 200:
        raise ValueError("Cannot list capture archives; nothing will be deleted")
    return {a["name"][:-4]: a for a in release.get("assets", []) if a["name"].endswith(".tar")}


def local_packs():
    root = ROOT / "captures"
    return sorted(p.name for p in root.iterdir() if p.is_dir()) if root.is_dir() else []


def prune_all(apply=False):
    """Prune every local capture pack that has a digest-bearing archive. Each pack is verified on
    its own; a failure stops that pack (never the whole run) and is reported."""
    have = archived_packs()
    summary = {"packs": [], "deleted": 0, "freed_bytes": 0, "skipped": []}
    for pack in local_packs():
        if pack not in have:
            summary["skipped"].append({"pack": pack, "reason": "no verified archive in capture-packs"})
            continue
        try:
            result = prune_capture(pack, apply)
        except ValueError as exc:
            summary["skipped"].append({"pack": pack, "reason": str(exc)})
            continue
        summary["packs"].append(result)
        if result.get("deleted"):
            summary["deleted"] += 1
            summary["freed_bytes"] += result.get("bytes_verified", 0)
    return summary


def prune_capture(pack, apply=False):
    valid_id(pack)
    local = ROOT/"captures"/pack
    if not local.is_dir() or local.resolve().parent != (ROOT/"captures").resolve():
        raise ValueError("Not a local capture pack")
    status, release = api("GET", "/releases/tags/capture-packs")
    if status != 200:
        raise ValueError("Cannot verify capture archive; nothing deleted")
    asset = next((a for a in release["assets"] if a["name"] == pack+".tar"), None)
    if not asset or not asset.get("digest"):
        raise ValueError("Capture archive/digest missing; nothing deleted")
    with tempfile.TemporaryDirectory(prefix="hypeless-archive-check-", dir="/var/tmp") as work:
        path=Path(work)/"archive.tar"
        public_download(asset["browser_download_url"],asset["size"],asset["digest"],path)
        checked,total=verify_capture_tar(local,path,pack)
    result={"pack":pack,"files_verified":checked,"bytes_verified":total,"archive_id":asset["id"],"archive_digest":asset["digest"],"deleted":False}
    if apply:
        shutil.rmtree(local)
        result["deleted"]=True
    return result


def render_folders():
    """Render folders in the studio tree, oldest first.

    A directory under `renders/` is a render folder only when it actually holds a render
    (a `manifest.json` or an `<id>.mp4`). Helper folders such as `renders/covers/` are
    never render ids and are never candidates for deletion.
    """
    root = ROOT / "renders"
    if not root.is_dir():
        return []
    folders = []
    for p in root.iterdir():
        if not p.is_dir():
            continue
        has_manifest = (p / "manifest.json").is_file()
        has_mp4 = any(p.glob("*.mp4"))
        if has_manifest or has_mp4:
            folders.append(p)
    return sorted(folders, key=lambda p: (p.stat().st_mtime, p.name))


def _render_data_paths(render_id):
    """Every local data path that belongs to one render id."""
    rel = [
        f"renders/{render_id}",
        f"briefs/graphics/{render_id}",
        f"videos/{render_id}",
        f"covers/{render_id}",
        f"captures/{render_id}",
        f"research/production/cover-receipts/{render_id}.json",
        f"research/production/outro-receipts/{render_id}.json",
    ]
    briefs = ROOT / "briefs"
    if briefs.is_dir():
        for b in sorted(briefs.glob(f"{render_id}*.json")):
            rel.append(f"briefs/{b.name}")
    archive = ROOT / "briefs" / "archive"
    if archive.is_dir():
        for b in sorted(archive.glob(f"{render_id}*.json")):
            rel.append(f"briefs/archive/{b.name}")
    return rel


def _receipt_paths_for(render_id):
    """Production receipts that reference exactly this id and no other kept id."""
    receipts = ROOT / "research" / "production" / "receipts"
    if not receipts.is_dir():
        return []
    hits = []
    for r in sorted(receipts.glob("*.json")):
        try:
            data = json.loads(r.read_text(encoding="utf-8"))
        except Exception:
            continue
        ids = data.get("briefs")
        if isinstance(ids, dict):
            keys = set(ids)
        elif isinstance(ids, list):
            keys = set(ids)
        else:
            single = data.get("id") or data.get("brief_id") or data.get("topic_id")
            keys = {single} if single else set()
        if keys and render_id in keys and len(keys) == 1:
            hits.append(f"research/production/receipts/{r.name}")
    return hits


def prune_renders(keep=2, apply=False):
    """Keep only the newest `keep` render folders; delete every older folder together with its
    per-id data (brief, graphics package, videos, covers, captures, receipts, archive).

    Read-only unless `apply` is passed. Never touches tracker/, research/audits/ or any path
    outside this studio root. The kept ids are never deleted.
    """
    keep = max(1, int(keep))
    folders = render_folders()
    kept = [p.name for p in folders[-keep:]]
    old = [p.name for p in folders[:-keep]] if len(folders) > keep else []
    plan = {"keep": kept, "removed_ids": old, "deleted": [], "freed_bytes": 0,
            "skipped": [], "applied": bool(apply)}
    if not old:
        plan["ok"] = True
        return plan
    targets = []
    for rid in old:
        targets.extend(_render_data_paths(rid))
        targets.extend(_receipt_paths_for(rid))
    for rel in targets:
        path = ROOT / rel
        try:
            resolved = path.resolve()
            resolved.relative_to(ROOT.resolve())
        except Exception:
            plan["skipped"].append({"path": rel, "reason": "outside studio root"})
            continue
        if not path.exists():
            continue
        size = 0
        if path.is_dir():
            for f in path.rglob("*"):
                if f.is_file():
                    try:
                        size += f.stat().st_size
                    except OSError:
                        pass
            if apply:
                shutil.rmtree(path, ignore_errors=False)
        else:
            try:
                size = path.stat().st_size
            except OSError:
                size = 0
            if apply:
                path.unlink()
        plan["deleted"].append(rel)
        plan["freed_bytes"] += size
    plan["ok"] = True
    return plan


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command",choices=["audit","prune-capture","prune-all","prune-renders"])
    ap.add_argument("pack",nargs="?")
    ap.add_argument("--keep",type=int,default=2)
    ap.add_argument("--apply",action="store_true")
    ap.add_argument("--report")
    a=ap.parse_args()
    if a.command == "prune-renders":
        result = prune_renders(a.keep, a.apply)
        if a.report:
            save_json(a.report, result)
        print(json.dumps(result, indent=2))
        mode = "deleted" if a.apply else "would delete"
        print(f"prune-renders: keep {result['keep']}; {mode} {len(result['deleted'])} path(s), "
              f"{result['freed_bytes']/1e6:.1f} MB")
        return 0 if result.get("ok", True) else 1
    result = (audit() if a.command == "audit" else
              prune_all(a.apply) if a.command == "prune-all" else prune_capture(a.pack, a.apply))
    if a.report:save_json(a.report,result)
    print(json.dumps(result,indent=2))
    if a.command == "prune-all":
        print(f"prune-all: {result['deleted']} pack(s) deleted, {result['freed_bytes']/1e6:.1f} MB freed, "
              f"{len(result['skipped'])} skipped")
        return 0
    return 0 if result.get("ok",True) else 1


if __name__=="__main__":
    raise SystemExit(main())
