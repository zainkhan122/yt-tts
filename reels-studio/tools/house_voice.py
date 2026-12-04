"""The one definition of an audited house voice.

Why this module exists
----------------------
The publishing gate used to accept a local Kokoro render only when the literal
word ``local`` appeared inside the free-text ``stages.voice.engine`` string. A
decorative wording change could therefore fail a release *after* the render was
approved and the kit was already uploaded, which forced a second, corrected
release tag (and left two live tags serving different kits for the same Short).

The contract is now expressed in facts, not prose:

  * **engine identity** - the narration engine id (``kokoro``) and the approved
    profile (``am_michael``). The profile may be written ``am_michael``,
    ``am-michael`` or ``AM MICHAEL``; it is compared case- and separator-insensitively.
  * **voice evidence** - lines rendered > 0, words-per-minute inside the house
    range, non-zero melody variance.
  * **audio stage** - the render records a real audio stage.

Legacy Chatterbox Option-3 kits stay valid: they are recognised by their
audited parameter set and are never required.

Both the production tree (which renders) and the publishing tree (which gates
and uploads) import this module, so a render that passes locally also passes
the publishing gate by construction.
"""
from __future__ import annotations

import json

KOKORO_ENGINE = "kokoro"
KOKORO_PROFILE = "am_michael"

#: Audited legacy Chatterbox Option-3 parameter set (owner 2026-11): still valid for
#: kits rendered before 2026-12-04, and never a blocker.
LEGACY_OPTION3_TOKENS = ("chatterbox", "exag0.7", "cfg0.4", "michael-ref.wav", "flow")

WPM_MIN = 100
WPM_MAX = 260


def _normalise(text: str) -> str:
    return str(text or "").lower().replace("-", "_").replace(" ", "_")


def voice_stage(manifest: dict) -> dict | None:
    """Return the manifest's voice stage, however the manifest spells it."""
    stages = (manifest or {}).get("stages") or {}
    if isinstance(stages, dict):
        voice = stages.get("voice")
        if isinstance(voice, dict):
            return voice
        for item in stages.values():
            if isinstance(item, dict) and (item.get("stage") == "voice" or item.get("name") == "voice"):
                return item
    if isinstance(stages, list):
        for item in stages:
            if isinstance(item, dict) and (item.get("stage") == "voice" or item.get("name") == "voice"):
                return item
    return None


def voice_record(voice: dict | None) -> str:
    """The whole voice stage as text, so a profile can live in any field."""
    try:
        return _normalise(json.dumps(voice or {}))
    except (TypeError, ValueError):
        return _normalise(str(voice or ""))


def raw_voice_record(voice: dict | None) -> str:
    """The voice stage as plain lower-case text (no separator normalisation)."""
    try:
        return str(json.dumps(voice or {})).lower()
    except (TypeError, ValueError):
        return str(voice or "").lower()


def is_kokoro(voice: dict | None) -> bool:
    """True when the narration is the approved Kokoro profile.

    The profile token is matched case- and separator-insensitively, so
    ``am_michael``, ``am-michael`` and ``AM MICHAEL`` all count.
    """
    record = voice_record(voice)
    return KOKORO_ENGINE in record and KOKORO_PROFILE in record


def is_legacy_option3(voice: dict | None) -> bool:
    # Matched on the raw text: the audited parameter set contains dots and hyphens.
    record = raw_voice_record(voice)
    return all(token in record for token in LEGACY_OPTION3_TOKENS)


def quality_evidence(voice: dict | None, manifest: dict | None = None) -> bool:
    """The measured evidence that a narration really happened and was checked."""
    voice = voice or {}
    manifest = manifest or {}
    lines = voice.get("lines")
    if not isinstance(lines, (int, float)) or lines <= 0:
        return False
    quality = manifest.get("voice_quality") or {}
    wpm = quality.get("wpm")
    if not isinstance(wpm, (int, float)) or not (WPM_MIN <= wpm <= WPM_MAX):
        return False
    melody = quality.get("melody_st")
    if not isinstance(melody, (int, float)) or melody <= 0:
        return False
    stages = manifest.get("stages") or {}
    audio = stages.get("audio") if isinstance(stages, dict) else None
    return bool(audio)


def is_house_voice(manifest: dict) -> bool:
    """True when the manifest records an audited, supported narration."""
    voice = voice_stage(manifest)
    if not voice:
        return False
    if is_legacy_option3(voice):
        return True
    return is_kokoro(voice) and quality_evidence(voice, manifest)


def canonical_engine(profile: str = KOKORO_PROFILE, speed: float | None = None,
                     lang: str = "en-us") -> str:
    """The engine string the renderer writes into ``stages.voice.engine``.

    Kept free of decorative wording on purpose: the gate reads engine identity
    and profile, not prose, so this string can be extended without invalidating
    a release.
    """
    parts = [KOKORO_ENGINE, profile]
    if speed:
        parts.append(f"x{float(speed):g}")
    parts.append(f"({lang})")
    return " ".join(parts)
