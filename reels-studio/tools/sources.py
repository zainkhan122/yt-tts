#!/usr/bin/env python3
"""
Source registry: every place content ideas come from (TikTok, YouTube Shorts/long-form, web feeds), in ONE file
(research/sources.csv), plus a git-tracked history of everything they post (research/sources/posts.csv).
Built to grow: add sources any time; each scan upserts posts (first_seen/last_seen + latest stats).

  python3 tools/sources.py add https://www.youtube.com/@danmartell --tabs shorts,videos --focus "business storytelling" --why "hooks"
  python3 tools/sources.py add https://www.tiktok.com/@someone --focus "AI tools"
  python3 tools/sources.py add https://www.producthunt.com/feed --name producthunt --focus "new launches"
  python3 tools/sources.py list
  python3 tools/sources.py scan --latest 15            # all active sources -> research/sources/posts.csv
Types: tiktok | youtube (tabs: shorts, videos or both) | rss (RSS/Atom feed) | instagram (a public profile
read through Open RSS with the repo-secret token (OPENRSS), RSS-Bridge as fallback; see ig_feed_urls).
Instagram has no native feed and its own endpoints need a login, so the feed is discovery-only
(caption, link, date — no views/likes) and can lag or fail upstream; a failed fetch never blocks other sources.
Verification runs before a source is saved.
"""
import argparse
import csv
import datetime as dt
import email.utils
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def _bootstrap_ytdlp():
    dst = Path.home() / ".config/reels-studio/bin/yt-dlp"
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-sL", "-o", str(dst),
                    "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp"], check=True)
    return _exec_ok(dst)

def _exec_ok(path):
    try:
        os.chmod(path, 0o755)
    except OSError:
        pass
    return path
def _ytdlp():
    c = os.environ.get("YT_DLP") or shutil.which("yt-dlp")
    if c:
        return c
    p = Path.home() / ".config/reels-studio/bin/yt-dlp"
    return _exec_ok(p) if p.exists() else _bootstrap_ytdlp()


YT_DLP = _ytdlp()
REG = ROOT / "research/sources.csv"
POSTS = ROOT / "research/sources/posts.csv"
FIELDS = ["type", "handle", "url", "tabs", "focus", "why_follow", "priority", "language", "added", "status"]
PFIELDS = ["platform", "source", "source_type", "post_id", "url", "published", "title", "views", "likes", "comments", "shares", "saves",
           "duration", "first_seen", "last_seen"]
ATOM = "{http://www.w3.org/2005/Atom}"


def detect(url):
    if "tiktok.com/@" in url:
        return "tiktok", re.search(r"@([\w.]+)", url).group(1)
    if "youtube.com/@" in url:
        return "youtube", re.search(r"@([\w.-]+)", url).group(1)
    m = re.search(r"instagram\.com/([\w.]+)", url)
    if m and m.group(1) not in ("p", "reel", "reels", "explore", "stories", "accounts"):
        return "instagram", m.group(1)
    return "rss", re.sub(r"[^a-z0-9]+", "-", re.sub(r"^https?://(www\.)?", "", url).lower()).strip("-")[:40]


def _openrss_token():
    """OPENRSS env (GitHub Actions repo secret) or the local vault file, via lib.secrets. Never printed."""
    env = os.environ.get("OPENRSS", "").strip()
    if env:
        return env
    try:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from lib.secrets import openrss_token

        return openrss_token() or ""
    except Exception:
        return ""


def ig_feed_urls(src):
    """Feeds for an Instagram profile, in the order the owner specified (2026-11-29).

    Primary: Open RSS with the repo-secret token —
    https://openrss.org/feed/www.instagram.com/<handle>?token=<OPENRSS>.
    Without a token Open RSS 503s on profiles it has not built yet and can lag ~2 days,
    so RSS-Bridge's public instance stays as the automatic fallback (it served uncached
    profiles immediately when checked 2026-11-29, newest item ~1 h old).
    """
    handle = (src.get("handle") or "").strip()
    if not handle:
        m = re.search(r"instagram\.com/([\w.]+)", src.get("url") or "")
        handle = m.group(1) if m else ""
    q = urllib.parse.quote(handle, safe="")
    openrss = f"https://openrss.org/feed/www.instagram.com/{handle}"
    token = _openrss_token()
    if token:
        openrss += "?token=" + urllib.parse.quote(token, safe="")
    return [
        openrss,
        f"https://rss-bridge.org/bridge01/?action=display&bridge=Instagram&context=Username&u={q}&media_type=all&format=Atom",
    ]


def load():
    return list(csv.DictReader(REG.open(encoding="utf-8"))) if REG.exists() else []


def save(rows):
    REG.parent.mkdir(parents=True, exist_ok=True)
    with REG.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in rows)


def ytdlp_list(url, n):
    p = subprocess.run([YT_DLP, "--flat-playlist", "--playlist-end", str(n), "-J", "--no-warnings", url],
                       capture_output=True, text=True, timeout=240)
    if p.returncode or not p.stdout.strip():
        raise RuntimeError((p.stderr or "no data").strip()[-160:])
    return json.loads(p.stdout).get("entries") or []


def yt_channel_id(url, n=1):
    """Channel id of a YouTube channel URL (flat playlist metadata; entries[0].channel_id)."""
    try:
        p = subprocess.run([YT_DLP, "--flat-playlist", "--playlist-end", "1", "-J", "--no-warnings", url],
                           capture_output=True, text=True, timeout=240)
        j = json.loads(p.stdout) if p.returncode == 0 and p.stdout.strip() else {}
        e = (j.get("entries") or [{}])[0]
        return j.get("channel_id") or e.get("channel_id") or ""
    except Exception:
        return ""


def yt_rss_dates(channel_id):
    """video_id -> unix timestamp from the channel's public Atom feed (flat playlists carry no dates)."""
    if not channel_id:
        return {}
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 reels-studio"})
    try:
        root = ET.fromstring(urllib.request.urlopen(req, timeout=40).read())
    except Exception:
        return {}
    out = {}
    for en in root.findall(f".//{ATOM}entry"):
        vid = en.findtext("{http://www.youtube.com/xml/schemas/2015}videoId") or ""
        pub = en.findtext(f"{ATOM}published") or ""
        try:
            out[vid] = dt.datetime.fromisoformat(pub.replace("Z", "+00:00")).timestamp()
        except (TypeError, ValueError):
            continue
    return out


def rss_list(url, n):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 reels-studio"})
    for attempt in range(4):  # Reddit & co. rate-limit bursts (429); Open RSS 503s while a feed is being built: back off and retry
        try:
            root = ET.fromstring(urllib.request.urlopen(req, timeout=40).read())
            break
        except urllib.error.HTTPError as ex:
            if ex.code not in (429, 503) or attempt == 3:
                raise
            time.sleep(6 * (attempt + 1))
    out = []
    for it in (root.findall(".//item") or root.findall(f".//{ATOM}entry"))[:n]:
        title = (it.findtext("title") or it.findtext(f"{ATOM}title") or "").strip()
        link = it.findtext("link") or ""
        if not link:
            le = it.find(f"{ATOM}link")
            link = le.get("href") if le is not None else ""
        date = it.findtext("pubDate") or it.findtext(f"{ATOM}updated") or it.findtext(f"{ATOM}published") or ""
        try:
            ts = email.utils.parsedate_to_datetime(date).timestamp() if "," in date else dt.datetime.fromisoformat(date.replace("Z", "+00:00")).timestamp()
        except (TypeError, ValueError):
            ts = 0
        desc = re.sub(r"<[^>]+>", " ", it.findtext("description") or it.findtext(f"{ATOM}summary") or it.findtext(f"{ATOM}content") or "")
        out.append({"id": link or title, "url": link, "title": title, "description": desc[:600], "timestamp": ts})
    return out


def fetch(src, n):
    """Latest posts of one source as normalized dicts."""
    kind = src.get("type") or "rss"
    if kind == "rss":
        return [{**e, "platform": "web", "source_type": "rss"} for e in rss_list(src["url"], n)]
    if kind == "instagram":  # public profile via Open RSS / RSS-Bridge (caption/link/date only; no stats upstream)
        last = None
        for feed in ig_feed_urls(src):
            try:
                items = rss_list(feed, n)
            except Exception as ex:  # one bridge down (or feed not built yet) must not kill the source
                last = ex
                host = urllib.parse.urlparse(feed).netloc
                code = getattr(ex, "code", None)  # HTTP status only — the feed URL/token is never logged
                print(f"    (instagram via {host} failed: {type(ex).__name__}{' ' + str(code) if code else ''})")
                continue
            if items:  # an empty feed (parsed OK, zero items) is also a failure: try the next provider
                print(f"    (instagram feed via {urllib.parse.urlparse(feed).netloc})")
                return [{**e, "platform": "instagram", "source_type": "instagram"} for e in items]
            print(f"    (instagram via {urllib.parse.urlparse(feed).netloc} failed: empty feed)")
            last = RuntimeError(f"empty feed from {urllib.parse.urlparse(feed).netloc}")
        raise last
    if kind == "web":  # HTML list pages (no feed): reuse the radar's parser
        sys.path.insert(0, str(ROOT / "tools"))
        import trend_radar
        # A live list page has no per-item date. The page itself IS today's list, so the scan time is
        # the honest publication stamp: it keeps the row inside the rolling 24 h window.
        now = time.time()
        return [{"platform": "web", "source_type": "web", "id": r["name"], "url": r["url"], "title": r["name"], "description": "",
                 "timestamp": now, "views": None, "likes": None, "comments": None, "shares": None, "saves": None,
                 "duration": None} for r in trend_radar.gittrend(n)]
    base = re.sub(r"/(shorts|videos|featured|streams)/?$", "", src["url"].rstrip("/"))  # tabs from the stored URL, not the handle
    urls = [src["url"]] if kind == "tiktok" else [f"{base}/{t}" for t in (src.get("tabs") or "shorts").split(",")]
    dates = yt_rss_dates(yt_channel_id(base)) if kind == "youtube" else {}  # flat playlists have no upload dates
    out = []
    for u in urls:
        for e in ytdlp_list(u, n):
            out.append({"platform": kind + ("-long" if u.endswith("/videos") else ""), "source_type": kind, "id": e.get("id"), "url": e.get("url"),
                        "title": e.get("title") or "", "description": e.get("description") or "",
                        "timestamp": e.get("timestamp") or dates.get(str(e.get("id")), 0),
                        "views": e.get("view_count"), "likes": e.get("like_count"), "comments": e.get("comment_count"),
                        "shares": e.get("repost_count"), "saves": e.get("save_count"), "duration": e.get("duration")})
    return out


def upsert(posts_by_source):
    POSTS.parent.mkdir(parents=True, exist_ok=True)
    # UTF-8 explicitly: a Windows default (cp1252) crashed the whole scan on the first emoji in a
    # title, which cost a full 33-source fetch. The file is read back the same way.
    have = ({(r["platform"], r["post_id"]): r
             for r in csv.DictReader(POSTS.open(encoding="utf-8"))} if POSTS.exists() else {})
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    new = 0
    for handle, posts in posts_by_source.items():
        for e in posts:
            k = (e["platform"], str(e["id"]))
            row = have.get(k) or {"first_seen": now}
            new += k not in have
            # The full ISO timestamp, not a calendar date: the 24 h topic window is a rolling window,
            # and a date-only stamp silently drops everything published yesterday evening.
            pub = (dt.datetime.fromtimestamp(e["timestamp"], dt.timezone.utc).isoformat(timespec="seconds")
                   if e.get("timestamp") else "")
            row.update({"platform": e["platform"], "source": handle, "source_type": e.get("source_type") or "",
                        "post_id": str(e["id"]), "url": e.get("url") or "", "published": pub,
                        "title": re.sub(r"\s+", " ", (e.get("title") or ""))[:140], "views": e.get("views") or "", "likes": e.get("likes") or "",
                        "comments": e.get("comments") or "", "shares": e.get("shares") or "", "saves": e.get("saves") or "",
                        "duration": e.get("duration") or "", "last_seen": now})
            have[k] = row
    rows = sorted(have.values(), key=lambda r: (r["published"], r["source"]), reverse=True)
    with POSTS.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=PFIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in PFIELDS} for r in rows)
    return new, len(rows)


def scan_all(latest=15, priority=None, quiet=False):
    """Fetch every active source; persist to posts.csv; return {handle: posts} for the idea feed."""
    got = {}
    for s in load():
        if s["status"] != "active" or (priority and s["priority"] != priority):
            continue
        try:
            if "reddit.com" in s["url"]:
                time.sleep(10)  # Reddit rate-limits bursts; space its feeds out
            if s["type"] == "instagram":
                time.sleep(8)  # Open RSS throttles bursts too; space Instagram feeds out
            got[s["handle"]] = fetch(s, latest)
            if not quiet:
                print(f"  ✓ {s['type']:7s} {s['handle']:22s} {len(got[s['handle']]):3d} posts")
        except Exception as ex:
            print(f"  ✗ {s['type']:7s} {s['handle']:22s} {str(ex)[:90]}")
    new, total = upsert(got)
    print(f"posts.csv: {new} new posts, {total} total")
    return got


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("url")
    p.add_argument("--name", help="handle override (rss)")
    p.add_argument("--tabs", default="shorts", help="youtube: shorts | videos | shorts,videos")
    p.add_argument("--focus", default="")
    p.add_argument("--why", default="")
    p.add_argument("--priority", default="daily", choices=["daily", "weekly"])
    p.add_argument("--lang", default="en")
    p.add_argument("--type", choices=["rss", "web"],
                   help="force the source type (a live HTML list page, e.g. gittrend.io, is 'web')")
    sub.add_parser("list")
    p = sub.add_parser("scan")
    p.add_argument("--latest", type=int, default=15)
    p.add_argument("--priority", choices=["daily", "weekly"])
    a = ap.parse_args()
    if a.cmd == "add":
        typ, handle = detect(a.url)
        if a.type:
            typ = a.type
            if typ == "web" and not handle:
                handle = re.sub(r"[^a-z0-9]+", "-", re.sub(r"^https?://(www\.)?", "", a.url).lower()).strip("-")[:40]
        handle = a.name or handle
        rows = load()
        if any(r["handle"].lower() == handle.lower() and r["type"] == typ for r in rows):
            raise SystemExit(f"already a source: {typ} {handle}")
        src = {"type": typ, "handle": handle, "url": a.url, "tabs": a.tabs if typ == "youtube" else "", "focus": a.focus,
               "why_follow": a.why, "priority": a.priority, "language": a.lang, "added": dt.date.today().isoformat(), "status": "active"}
        posts = fetch(src, 3)  # verification: must return posts
        if not posts:
            raise SystemExit(f"verification failed: no posts from {a.url}")
        rows.append(src)
        save(rows)
        print(f"added {typ} {handle} (verified: latest = {posts[0]['title'][:60]!r})")
    elif a.cmd == "list":
        for r in load():
            print(f"{r['status']:7s} {r['priority']:6s} {r['type']:7s} {r['handle']:22s} {r['tabs']:14s} {r['focus'][:50]}")
    else:
        scan_all(a.latest, a.priority)


if __name__ == "__main__":
    main()
