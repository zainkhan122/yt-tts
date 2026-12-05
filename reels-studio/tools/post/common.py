"""Shared publishing helpers. No TTS/render dependencies are imported here."""
import datetime as dt
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UTC = dt.timezone.utc
TERMINAL = {"sent", "published_manual", "deleted"}
# Anything except an explicitly rejected/deferred request blocks another createPost.
# "released" (owner-approved queue clear, tools/post/release.py): the Buffer post is
# verifiably deleted, so the row occupies no slot and the planner may recreate it
# against corrected media. Without this, released rows could never be recreated.
RETRYABLE = {"retry_wait", "released"}
PENDING = {"scheduled", "sending", "draft", "needs_approval"}
UNCERTAIN = {"submitting", "uncertain"}


def now_utc():
    return dt.datetime.now(UTC)


def iso(value):
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_time(value):
    if not value:
        return None
    result = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Dates must include a timezone")
    return result.astimezone(UTC)


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def config():
    return load_json(ROOT / "config/publishing.json")


def queue():
    return load_json(ROOT / "queue/publish.json")["items"]


def key(video_id, platform):
    return f"{video_id}:{platform}"


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def media_url(item, cfg):
    return cfg["media"]["base_url"].rstrip("/") + "/" + item["media_path"]


def valid_id(value):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,95}", value):
        raise ValueError("Invalid video ID")
    return value


def check_manifest(manifest, video_id):
    """Require a supported, audited house voice; Chatterbox Option 3 is not mandatory.

    Local renders are explicitly supported by START.md using HyperFrames Kokoro clips.
    Keep the speech/audio checks fail-closed, but accept that documented local engine too.
    """
    checks = dict(manifest.get("qa", {}).get("checks", {}))
    stages = manifest.get("stages", {})
    voice = stages.get("voice") if isinstance(stages, dict) else next((s for s in stages if s.get("stage") == "voice" or s.get("name") == "voice"), None)
    audio = stages.get("audio", {}) if isinstance(stages, dict) else {}
    engine = str((voice or {}).get("engine", "")).lower()
    voice_record = json.dumps(voice or {}).lower()
    # Some audited cloud kits store the Option 3 parameters in `profile`, not `engine`.
    is_option3 = all(v in voice_record for v in ("chatterbox", "exag0.7", "cfg0.4", "michael-ref.wav", "flow"))
    vq = manifest.get("voice_quality") or {}
    is_local_kokoro = (
        "kokoro" in engine and "local" in engine and
        isinstance((voice or {}).get("lines"), (int, float)) and (voice or {}).get("lines", 0) > 0 and
        isinstance(vq.get("wpm"), (int, float)) and 100 <= vq["wpm"] <= 260 and
        isinstance(vq.get("melody_st"), (int, float)) and vq["melody_st"] > 0 and
        bool(audio)
    )
    if is_option3 or is_local_kokoro:
        # This flag now means a supported, audited narration path—not a mandatory vendor/model.
        checks["approved_voice"] = True
    required = {"1080x1920", "30fps", "h264+aac", "duration_matches", "loudness_-14±1", "peak<=-1dBFS", "approved_voice"}
    if manifest.get("id") != video_id or not required.issubset(checks) or not all(v is True for v in checks.values()):
        raise ValueError(f"{video_id}: render QA or supported house-voice gate failed")
    if voice is None or not (is_option3 or is_local_kokoro):
        raise ValueError(f"{video_id}: voice engine is not an audited supported house voice")
    return checks
