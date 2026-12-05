"""Render retention: keep only the last two render folders, and delete their per-id data with them.

Owner rule (see PLAYBOOK.md 7.1 and the hypeless-short skill, non-negotiable 13).
The command is read-only unless --apply is passed, and it never touches the kept ids,
the trackers, or anything outside the studio root.
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location(
    "hypeless_storage", ROOT / "tools" / "maintenance" / "storage.py")
storage = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(storage)


def _make_render(root, rid, age_days=0):
    folder = root / "renders" / rid
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text(json.dumps({"id": rid}), encoding="utf-8")
    (folder / f"{rid}.mp4").write_bytes(b"x" * 16)
    if age_days:
        stamp = 1_700_000_000 - age_days * 86_400
        os.utime(folder, (stamp, stamp))
    return folder


def _make_id_data(root, rid):
    paths = [
        root / "briefs" / f"{rid}.json",
        root / "briefs" / "graphics" / rid,
        root / "videos" / rid,
        root / "covers" / rid,
        root / "captures" / rid,
        root / "research" / "production" / "receipts" / f"2026-01-01-{rid}.json",
        root / "research" / "production" / "cover-receipts" / f"{rid}.json",
        root / "research" / "production" / "outro-receipts" / f"{rid}.json",
    ]
    for p in paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.suffix == ".json":
            p.write_text(json.dumps({"briefs": {rid: {}}}), encoding="utf-8")
        else:
            p.mkdir(exist_ok=True)
            (p / "file.bin").write_bytes(b"y" * 8)
    return paths


@pytest.fixture()
def studio(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    (tmp_path / "tracker").mkdir()
    (tmp_path / "tracker" / "topics-covered.json").write_text("[]", encoding="utf-8")
    (tmp_path / "renders").mkdir()
    return tmp_path


def test_keeps_only_the_last_two(studio):
    _make_render(studio, "old", age_days=3)
    _make_render(studio, "mid", age_days=2)
    _make_render(studio, "new", age_days=1)
    plan = storage.prune_renders(2, apply=False)
    assert plan["keep"] == ["mid", "new"]
    assert plan["removed_ids"] == ["old"]


def test_dry_run_deletes_nothing(studio):
    _make_render(studio, "old", age_days=3)
    _make_render(studio, "mid", age_days=2)
    _make_render(studio, "new", age_days=1)
    _make_id_data(studio, "old")
    plan = storage.prune_renders(2, apply=False)
    assert plan["applied"] is False
    assert (studio / "renders" / "old").is_dir()
    assert (studio / "briefs" / "old.json").is_file()


def test_apply_deletes_old_folder_and_its_data(studio):
    _make_render(studio, "old", age_days=3)
    _make_render(studio, "mid", age_days=2)
    _make_render(studio, "new", age_days=1)
    _make_id_data(studio, "old")
    plan = storage.prune_renders(2, apply=True)
    assert plan["applied"] is True
    assert plan["removed_ids"] == ["old"]
    assert not (studio / "renders" / "old").exists()
    assert not (studio / "briefs" / "old.json").exists()
    assert not (studio / "briefs" / "graphics" / "old").exists()
    assert not (studio / "captures" / "old").exists()
    assert not (studio / "research" / "production" / "receipts" / "2026-01-01-old.json").exists()
    assert plan["freed_bytes"] > 0


def test_apply_keeps_the_newest_two_intact(studio):
    _make_render(studio, "old", age_days=3)
    _make_render(studio, "mid", age_days=2)
    _make_render(studio, "new", age_days=1)
    _make_id_data(studio, "mid")
    _make_id_data(studio, "new")
    storage.prune_renders(2, apply=True)
    assert (studio / "renders" / "mid" / "manifest.json").is_file()
    assert (studio / "renders" / "new" / "manifest.json").is_file()
    assert (studio / "briefs" / "mid.json").is_file()
    assert (studio / "briefs" / "new.json").is_file()


def test_tracker_is_never_touched(studio):
    _make_render(studio, "old", age_days=3)
    _make_render(studio, "mid", age_days=2)
    _make_render(studio, "new", age_days=1)
    tracker = studio / "tracker" / "topics-covered.json"
    storage.prune_renders(2, apply=True)
    assert tracker.is_file()


def test_helper_folder_is_not_a_render_id(studio):
    helper = studio / "renders" / "covers"
    helper.mkdir()
    (helper / "cover.jpg").write_bytes(b"z")
    _make_render(studio, "new", age_days=1)
    plan = storage.prune_renders(2, apply=True)
    assert "covers" not in plan["removed_ids"]
    assert helper.is_dir()
    assert (helper / "cover.jpg").is_file()
