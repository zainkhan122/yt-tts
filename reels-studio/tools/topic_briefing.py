#!/usr/bin/env python3
"""Topic briefing: the platform-organized shortlist with full spoken scripts.

Reads the daily topic sheet (research/topics/daily-*.json), takes the top uncovered
topics per platform, and pulls each best post's spoken script:

  tiktok / youtube : yt-dlp captions first (free, instant); faster-whisper on the
                     downloaded audio when a post has no captions.
  instagram        : no login-free media path exists (direct yt-dlp, the embed page
                     and both RSS bridges were checked 2026-11-29 and none expose the
                     video), so the script slot carries the post's full caption from
                     the RSS-Bridge feed and is labelled caption-only. Never invented.

Output is the house briefing format, organized platform-wise:

  Full Topic / Age with score + link / Summary of video / Full script of video / Our angle

Summary and angle are editorial: the tool leaves TODO markers, the producer fills them
from the script (house rules: show the real product, keep claims traceable, niche angle).

  python3 tools/topic_briefing.py                      # top 3 per platform, today's sheet
  python3 tools/topic_briefing.py --per-platform 2 --model base.en
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import html
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

PLATFORMS = ["youtube", "tiktok", "instagram"]  # house order in the briefing
DISPLAY = {"youtube": "YouTube", "tiktok": "TikTok", "instagram": "Instagram"}
KIND2PLATFORM = {"youtube": "youtube", "youtube-long": "youtube", "tiktok": "tiktok", "instagram": "instagram"}
WORK = Path("/var/tmp/briefing")
_MODEL = None


def ytdlp():
    import sources

    return sources.YT_DLP


def ffmpeg_exe():
    from imageio_ffmpeg import get_ffmpeg_exe

    return get_ffmpeg_exe()


def _run(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def _vtt_text(path: Path) -> str:
    lines, seen = [], set()
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = raw.strip()
        if not s or s.startswith(("WEBVTT", "Kind:", "Language:")) or "-->" in s or s.isdigit():
            continue
        s = re.sub(r"<[^>]+>", "", s)
        s = html.unescape(s)
        if s and s not in seen:
            seen.add(s)
            lines.append(s)
    return " ".join(lines)


def subtitles(url: str, work: Path) -> str:
    """Caption track if the post has one (TikTok eng-US, YouTube en auto/manual)."""
    work.mkdir(parents=True, exist_ok=True)
    _run([ytdlp(), "--write-subs", "--write-auto-subs", "--sub-langs", "en.*",
          "--sub-format", "vtt", "--skip-download", "--no-warnings", "-q",
          "-o", str(work / "subs.%(ext)s"), url], timeout=240)
    files = sorted(work.glob("subs*.vtt"), key=lambda p: p.stat().st_size, reverse=True)
    return _vtt_text(files[0]) if files else ""


def whisper_model(name: str):
    global _MODEL
    if _MODEL is None:
        from faster_whisper import WhisperModel

        _MODEL = WhisperModel(name, device="cpu", compute_type="int8")
    return _MODEL


def audio_transcript(url: str, work: Path, model: str) -> str:
    """Audio-only download -> faster-whisper. The media file is deleted after use."""
    work.mkdir(parents=True, exist_ok=True)
    p = _run([ytdlp(), "-f", "ba/b", "-x", "--audio-format", "wav",
              "--ffmpeg-location", ffmpeg_exe(), "--no-warnings", "-q",
              "-o", str(work / "audio.%(ext)s"), url], timeout=300)
    wavs = list(work.glob("audio*.wav"))
    if p.returncode != 0 or not wavs:
        raise RuntimeError((p.stderr or "audio download failed").strip()[-160:])
    try:
        # Decode with soundfile and pass an array: faster-whisper's own PyAV
        # decoder passes a metadata_errors kwarg current PyAV builds reject.
        import numpy as np
        import soundfile as sf

        audio, sr = sf.read(str(wavs[0]), dtype="float32", always_2d=False)
        if getattr(audio, "ndim", 1) > 1:
            audio = audio.mean(axis=1)
        if sr != 16000:
            n = int(round(len(audio) * 16000 / sr))
            audio = np.interp(np.linspace(0, len(audio) - 1, n),
                              np.arange(len(audio)), audio).astype("float32")
        segments, _info = whisper_model(model).transcribe(np.ascontiguousarray(audio), language="en")
        return " ".join(s.text.strip() for s in segments).strip()
    finally:
        for w in wavs:
            w.unlink(missing_ok=True)


def script_for(url: str, platform: str, work: Path, model: str) -> tuple[str, str]:
    """(script, how it was obtained). Instagram is caption-only by design (see docstring)."""
    if platform == "instagram":
        return "", "unavailable"
    try:
        text = subtitles(url, work / "subs")
        if text:
            return text, "captions"
    except Exception:
        pass
    return audio_transcript(url, work / "audio", model), "whisper"


ATOM = "{http://www.w3.org/2005/Atom}"


def ig_caption(handle: str, url: str) -> str:
    """Full caption of one Instagram post from the RSS-Bridge Atom feed (tags stripped)."""
    feed = ("https://rss-bridge.org/bridge01/?action=display&bridge=Instagram"
            f"&context=Username&u={urllib.parse.quote(handle, safe='')}&media_type=all&format=Atom")
    req = urllib.request.Request(feed, headers={"User-Agent": "Mozilla/5.0 reels-studio"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=60).read())
    want = url.rstrip("/")
    for entry in root.findall(f"{ATOM}entry"):
        link = ""
        for el in entry.findall(f"{ATOM}link"):
            if el.get("rel") in (None, "alternate"):
                link = el.get("href") or ""
        if link.rstrip("/") != want:
            continue
        raw = entry.findtext(f"{ATOM}content") or entry.findtext(f"{ATOM}summary") or ""
        text = re.sub(r"<[^>]+>", " ", html.unescape(raw))
        return re.sub(r"\s+", " ", text).strip()
    return ""


def pick_topics(sheet: dict, per_platform: int) -> list[dict]:
    picked: list[dict] = []
    for platform in PLATFORMS:
        cands = []
        for t in sheet.get("topics") or []:
            if t.get("covered"):
                continue
            if not t.get("best_url"):
                continue
            if KIND2PLATFORM.get(str(t.get("kind") or "")) != platform:
                continue
            cands.append(t)
        cands.sort(key=lambda t: -(t.get("selection_score") or {}).get("total_score", 0))
        for t in cands[:per_platform]:
            post = next((p for p in t.get("posts") or [] if p.get("url") == t["best_url"]), {})
            label = str(post.get("source") or f"{platform}:")
            picked.append({
                "platform": platform,
                "topic": t.get("name") or "",
                "age_h": round(float(t.get("age_h") or 0), 1),
                "score": round(float((t.get("selection_score") or {}).get("total_score", 0)), 2),
                "consensus": t.get("consensus") or len(t.get("sources") or []),
                "sources": t.get("sources") or [],
                "link": t["best_url"],
                "source_label": label,
                "handle": label.split(":", 1)[-1] if ":" in label else "",
                "caption_title": post.get("title") or "",
            })
    return picked


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet", help="daily sheet JSON (default: newest research/topics/daily-*.json)")
    ap.add_argument("--per-platform", type=int, default=3)
    ap.add_argument("--model", default="small.en", help="faster-whisper model for the no-captions fallback")
    ap.add_argument("--no-scripts", action="store_true", help="metadata only (no caption/audio fetching)")
    a = ap.parse_args(argv)

    sheet_path = Path(a.sheet) if a.sheet else Path(sorted(glob.glob(str(ROOT / "research/topics/daily-*.json")))[-1])
    sheet = json.loads(sheet_path.read_text(encoding="utf-8"))
    date = sheet_path.stem.replace("daily-", "")
    items = pick_topics(sheet, a.per_platform)
    if not items:
        print("briefing: no uncovered topics with a usable best post in the sheet", file=sys.stderr)
        return 3

    for i, it in enumerate(items, 1):
        if a.no_scripts:
            it["script"], it["script_source"] = "", "skipped"
            continue
        work = WORK / f"item{i}"
        try:
            if it["platform"] == "instagram":
                cap = ig_caption(it["handle"], it["link"])
                it["script"] = cap
                it["script_source"] = ("caption-only (no login-free transcript path for Instagram)"
                                        if cap else "unavailable")
            else:
                it["script"], src = script_for(it["link"], it["platform"], work, a.model)
                it["script_source"] = src
        except Exception as ex:
            it["script"], it["script_source"] = "", f"unavailable: {type(ex).__name__}: {ex}"
        print(f"  {it['platform']:9s} {it['topic'][:40]:42s} script[{it['script_source']}] {len(it['script'])} chars")
        it.setdefault("summary", "TODO")
        it.setdefault("angle", "TODO")

    out_json = ROOT / "research/topics" / f"briefing-{date}.json"
    out_md = ROOT / "research/topics" / f"briefing-{date}.md"
    payload = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "sheet": str(sheet_path.relative_to(ROOT)), "items": items}
    out_json.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")

    L = [f"# Topic briefing: {date}", "",
         "Organized platform-wise. Age/score from the daily sheet (score = discovery + first-party analytics adjustment).", ""]
    for platform in PLATFORMS:
        group = [it for it in items if it["platform"] == platform]
        if not group:
            continue
        L += [f"## {DISPLAY[platform]}", ""]
        for it in group:
            L += [f"### Full Topic: {it['topic']}",
                  f"**Age with score + link:** {it['age_h']} h old · score {it['score']} · consensus {it['consensus']} "
                  f"({', '.join(it['sources'])}) · [{it['link']}]({it['link']})",
                  f"**Summary of video:** {it['summary']}",
                  f"**Full script of video:** _{it['script_source']}_",
                  "", it["script"] or "(no script retrieved)", "",
                  f"**Our angle:** {it['angle']}", ""]
    out_md.write_text("\n".join(L), encoding="utf-8")
    print(f"briefing: {len(items)} topics -> {out_md.relative_to(ROOT)} (+ .json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
