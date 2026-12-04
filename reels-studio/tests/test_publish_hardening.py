"""Tests for the publishing-path hardening: house voice, text hashing, receipt order."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import ship  # noqa: E402
from house_voice import canonical_engine, is_house_voice  # noqa: E402


def _manifest(engine="kokoro am_michael x1.33 (en-us)", lines=7, wpm=189.8, melody=1.4, audio=True):
    stages = {"voice": {"engine": engine, "lines": lines}}
    if audio:
        stages["audio"] = {"loudness_lufs": -14.1, "peak_dbfs": -2.3}
    return {"id": "x", "stages": stages, "voice_quality": {"wpm": wpm, "melody_st": melody}}


# ------------------------------------------------------------------ house voice
def test_kokoro_engine_without_the_word_local_is_house_voice():
    """A decorative wording change must not invalidate an approved release."""
    assert is_house_voice(_manifest("kokoro am_michael x1.33 (en-us)"))


def test_kokoro_engine_with_local_is_house_voice():
    assert is_house_voice(_manifest("kokoro local am_michael x1.33 (en-us)"))


def test_profile_separator_and_case_do_not_matter():
    assert is_house_voice(_manifest("Kokoro AM-MICHAEL x1.33 (en-us)"))


def test_other_kokoro_profiles_are_not_the_house_voice():
    assert not is_house_voice(_manifest("kokoro af_heart x1.33 (en-us)"))


def test_voice_needs_measured_evidence():
    assert not is_house_voice(_manifest(wpm=40))
    assert not is_house_voice(_manifest(melody=0))
    assert not is_house_voice(_manifest(lines=0))
    assert not is_house_voice(_manifest(audio=False))


def test_legacy_option3_kit_stays_valid():
    manifest = _manifest(engine="chatterbox", lines=1, wpm=0, melody=0, audio=False)
    manifest["stages"]["voice"] = {"engine": "chatterbox", "profile": "exag0.7 cfg0.4 michael-ref.wav flow"}
    assert is_house_voice(manifest)


def test_canonical_engine_matches_what_the_renderer_writes():
    assert canonical_engine(speed=1.33) == "kokoro am_michael x1.33 (en-us)"
    assert is_house_voice(_manifest(canonical_engine(speed=1.33)))


# ------------------------------------------------------------------ text hashing
def test_text_digest_is_line_ending_independent(tmp_path):
    lf = tmp_path / "lf.md"
    crlf = tmp_path / "crlf.md"
    lf.write_bytes(b"# Panel\n\nPanel result: PASS\n")
    crlf.write_bytes(b"# Panel\r\n\r\nPanel result: PASS\r\n")
    assert ship.sha256_text_file(lf) == ship.sha256_text_file(crlf)


def test_binary_digest_still_sees_raw_bytes(tmp_path):
    a = tmp_path / "a.bin"
    b = tmp_path / "b.bin"
    a.write_bytes(b"one\r\ntwo")
    b.write_bytes(b"one\ntwo")
    assert ship.sha256_file(a) != ship.sha256_file(b)


def test_panel_pin_survives_a_crlf_checkout(tmp_path):
    prod = tmp_path / "research" / "production"
    prod.mkdir(parents=True)
    panel = prod / "viewer-panel-x.md"
    panel.write_bytes(b"# Panel\r\nVideo sha256: " + b"a" * 64 + b"\r\nPanel result: PASS\r\n")
    assert ship.panel_sha("x", tmp_path) == ship.sha256_text_file(panel)


# ------------------------------------------------------------------ receipt order
def test_latest_receipt_is_chosen_by_content_not_mtime(tmp_path):
    receipts = tmp_path / "research" / "production" / "receipts"
    receipts.mkdir(parents=True)
    old = receipts / "2026-11-04-shorts-01.json"
    new = receipts / "2026-11-05-shorts-01.json"
    old.write_text(json.dumps({"briefs": {"x": {"brief_identity_sha256": "0" * 64}}}), encoding="utf-8")
    new.write_text(json.dumps({"briefs": {"x": {"brief_identity_sha256": "1" * 64}}}), encoding="utf-8")
    # the older receipt was written last on disk: mtime must not decide
    assert ship.latest_receipt_pin("x", tmp_path) == (new.name, "1" * 64)
