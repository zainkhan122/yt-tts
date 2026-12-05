"""Tests for the release-media verification in the publish chain (owner 2026-12-05).

Gap D: the owner asked whether Buffer's Facebook/Instagram posts actually use the approved
cover. Buffer's post state exposes no thumbnail or image field at all - `assets` is a list of
`{mimeType, source}` - so the verifiable assertion is:

  (a) the bytes Buffer ingests (the release asset) hash to the approved master's digest, and
  (b) the approved cover is decoded frame zero of that master (the manifest's frame-0 contract).

The receipt records `media_digest_verified`, `frame0_is_approved_cover`, `cover_digest` and an
honest `thumbnail_source` note that says what is actually true.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import publish_short  # noqa: E402


def _manifest(cover_sha="sha256:" + "a" * 64, frame=0, rgb_error=0.99,
              dedicated=True, visible=True, cover_block=True):
    manifest = {"qa": {"checks": {"dedicated_cover_frame0": dedicated, "frame0_visible": visible}}}
    if cover_block:
        manifest["cover"] = {"sha256": cover_sha,
                             "frame0": {"cover_frame": frame,
                                        "decoded_mean_abs_rgb_error": rgb_error}}
    return manifest


def _kit(tmp_path, video_id="x", cover_bytes=b"cover-art"):
    kit = tmp_path / "kit"
    kit.mkdir()
    (kit / f"{video_id}.mp4").write_bytes(b"master-bytes")
    (kit / "cover.jpg").write_bytes(cover_bytes)
    return kit


# ------------------------------------------------------------------ frame0 contract
def test_a_holding_frame0_contract_has_no_problems():
    assert publish_short.frame0_contract(_manifest()) == []


def test_a_cover_that_is_not_frame_zero_is_a_problem():
    problems = publish_short.frame0_contract(_manifest(frame=1))
    assert any("decoded frame zero" in p for p in problems)


def test_a_missing_frame0_block_is_a_problem():
    problems = publish_short.frame0_contract(_manifest(cover_block=False))
    assert problems


def test_a_large_decoded_error_is_a_problem():
    problems = publish_short.frame0_contract(_manifest(rgb_error=40.0))
    assert any("decoded_mean_abs_rgb_error" in p for p in problems)


def test_the_qa_checks_must_say_so():
    problems = publish_short.frame0_contract(_manifest(dedicated=False, visible=False))
    assert any("dedicated_cover_frame0" in p for p in problems)
    assert any("frame0_visible" in p for p in problems)


# ------------------------------------------------------------------ cover digest
def test_the_cover_file_digest_must_match_the_manifest(tmp_path):
    import hashlib
    kit = _kit(tmp_path)
    digest = "sha256:" + hashlib.sha256(b"cover-art").hexdigest()
    problems, got = publish_short.check_kit_cover(kit, _manifest(cover_sha=digest))
    assert problems == []
    assert got == digest


def test_a_cover_file_that_is_not_the_manifest_cover_is_a_problem(tmp_path):
    kit = _kit(tmp_path)
    problems, _got = publish_short.check_kit_cover(kit, _manifest(cover_sha="sha256:" + "b" * 64))
    assert any("cover digest" in p for p in problems)


def test_a_missing_cover_file_is_a_problem(tmp_path):
    kit = _kit(tmp_path)
    (kit / "cover.jpg").unlink()
    problems, got = publish_short.check_kit_cover(kit, _manifest())
    assert any("cover missing" in p for p in problems)
    assert got is None


# ------------------------------------------------------------------ release media
def _plan(kit):
    return {"video_id": "x", "kit": str(kit), "repository": "zainkhan122/yt-tts",
            "release_tag": "renders-2026-12-05-x"}


def test_the_release_asset_digest_must_match_the_approved_master(tmp_path, monkeypatch):
    kit = _kit(tmp_path)
    (kit / "manifest.json").write_text(json.dumps(_manifest()), encoding="utf-8")
    monkeypatch.setattr(publish_short, "fetch_release_digest", lambda url: "d" * 64)
    with pytest.raises(SystemExit) as exc:
        publish_short.verify_release_media(_plan(kit), "x")
    assert "digest mismatch" in str(exc.value)


def test_a_verified_asset_records_the_honest_thumbnail_note(tmp_path, monkeypatch):
    kit = _kit(tmp_path)
    import hashlib
    digest = "sha256:" + hashlib.sha256(b"cover-art").hexdigest()
    (kit / "manifest.json").write_text(json.dumps(_manifest(cover_sha=digest)), encoding="utf-8")
    local = hashlib.sha256(b"master-bytes").hexdigest()
    monkeypatch.setattr(publish_short, "fetch_release_digest", lambda url: local)
    out = publish_short.verify_release_media(_plan(kit), "x")
    assert out["media_digest_verified"] is True
    assert out["frame0_is_approved_cover"] is True
    assert out["cover_digest"] == digest
    # The note must not claim a thumbnail field Buffer does not have.
    assert "no thumbnail field" in out["thumbnail_source"]
    assert "frame 0" in out["thumbnail_source"]


def test_a_broken_frame0_contract_fails_the_media_verification(tmp_path, monkeypatch):
    kit = _kit(tmp_path)
    (kit / "manifest.json").write_text(json.dumps(_manifest(frame=3)), encoding="utf-8")
    import hashlib
    local = hashlib.sha256(b"master-bytes").hexdigest()
    monkeypatch.setattr(publish_short, "fetch_release_digest", lambda url: local)
    with pytest.raises(SystemExit) as exc:
        publish_short.verify_release_media(_plan(kit), "x")
    assert "frame-zero cover contract" in str(exc.value)


def test_a_kit_without_a_master_is_rejected(tmp_path):
    kit = tmp_path / "kit"
    kit.mkdir()
    with pytest.raises(SystemExit):
        publish_short.verify_release_media(_plan(kit), "x")


# ------------------------------------------------------------------ preflight
def test_preflight_blocks_a_kit_whose_cover_is_not_frame_zero(tmp_path, monkeypatch):
    """The frame-zero contract is checked BEFORE any platform is touched."""
    kit = _kit(tmp_path)
    (kit / "manifest.json").write_text(json.dumps(_manifest(frame=2)), encoding="utf-8")
    plan = {"video_id": "x", "kit": str(kit), "publish_at": "2030-01-01T00:00:00+00:00",
            "buffer_platforms": [], "youtube_native": False, "queue_platforms": [],
            "release_tag": "renders-2030-01-01-x", "repository": "zainkhan122/yt-tts"}
    monkeypatch.setattr(publish_short, "missing", lambda names: [])
    monkeypatch.setattr(publish_short, "now_utc", lambda: __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc))
    monkeypatch.setattr(publish_short, "load_json", lambda path: (_manifest(frame=2)
                                                                  if str(path).endswith("manifest.json")
                                                                  else {}))
    monkeypatch.setattr(Path, "exists", lambda self: True)
    problems = publish_short.preflight("x", plan)
    assert any("decoded frame zero" in p for p in problems)
