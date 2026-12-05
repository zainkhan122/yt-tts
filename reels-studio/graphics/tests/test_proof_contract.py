"""The proof contract (owner 2026-12-05): every feature beat shows an ACTION and its OUTCOME.

Before this contract, a feature point could be carried by a text label. A label states a claim;
it does not show the workflow or its result, so the Short talked about a tool instead of
demonstrating it. The contract is opt-in per beat plan (`"proof_contract": 2`), so beat plans
that predate it are untouched.

Rules:
  B14  a feature beat must declare `action` and `outcome`
  B15  a feature beat may not use a text-only archetype (concept_card, quote_block)
  B16  the outcome must share a word with what the beat depicts
"""
from pathlib import Path

from graphics.beats import (PROOF_CONTRACT, TEXT_ONLY_ARCHETYPES, lint_beats,
                             proof_contract_errors)


def _sheet():
    return {
        "tool": {"name": "T"},
        "features": [
            {"id": "f1", "title": "a", "what": "It reads every changed file before it comments.",
             "evidence_quote": "It reads every changed file"},
        ],
    }


def _phrases(texts):
    return [{"sid": f"s{k}", "text": t, "words": [], "t0": float(k), "t1": float(k + 1)}
            for k, t in enumerate(texts)]


def _beat(**over):
    scene = {
        "phrase": 0,
        "archetype": "app_mock",
        "feature_id": "f1",
        "depicts": "the call window with the system audio read directly",
        "headline": "NO BOT IN THE ROOM",
        "payload": {},
        "action": "the call window with the system audio read directly",
        "outcome": "the translation appears on screen beside the call",
    }
    scene.update(over)
    return scene


def _beats(*scenes, **over):
    beats = {"scenes": list(scenes) or [_beat()], "proof_contract": PROOF_CONTRACT}
    beats.update(over)
    return beats


def _rules(beats):
    return [v.rule for v in lint_beats(beats, _phrases(["reads every changed file"]), _sheet())]


# ---------------------------------------------------------------- the opt-in
def test_a_beat_plan_without_the_contract_is_not_checked():
    beats = _beats(_beat(action=None, outcome=None))
    del beats["proof_contract"]
    rules = _rules(beats)
    assert "B14" not in rules
    assert "B15" not in rules


def test_the_contract_is_checked_when_declared():
    rules = _rules(_beats(_beat(action=None, outcome=None)))
    assert rules.count("B14") == 2, rules


# ---------------------------------------------------------------- B14
def test_a_feature_beat_without_an_action_is_rejected():
    rules = _rules(_beats(_beat(action="")))
    assert "B14" in rules


def test_a_feature_beat_without_an_outcome_is_rejected():
    rules = _rules(_beats(_beat(outcome="")))
    assert "B14" in rules


def test_a_non_feature_beat_does_not_need_the_contract_fields():
    """The hook and the outro carry no feature, so they are not asked for an outcome."""
    rules = _rules(_beats(_beat(feature_id=None, action="", outcome="")))
    assert "B14" not in rules


# ---------------------------------------------------------------- B15
def test_a_text_only_archetype_may_not_carry_a_feature():
    rules = _rules(_beats(_beat(archetype="concept_card",
                                payload={"big": "NO BOT"})))
    assert "B15" in rules


def test_every_text_only_archetype_is_blocked():
    for archetype in TEXT_ONLY_ARCHETYPES:
        rules = _rules(_beats(_beat(archetype=archetype)))
        assert "B15" in rules, archetype


# ---------------------------------------------------------------- B16
def test_an_outcome_that_shares_no_word_with_the_depiction_is_rejected():
    rules = _rules(_beats(_beat(outcome="the battery charge reaches eighty percent")))
    assert "B16" in rules


def test_an_outcome_grounded_in_the_depiction_is_accepted():
    rules = _rules(_beats(_beat()))
    assert "B16" not in rules
    assert "B14" not in rules


# ---------------------------------------------------------------- the cross-check
def test_a_brief_with_the_contract_and_a_beat_plan_without_it_is_a_problem():
    brief = {"contract_version": 2}
    beats = _beats()
    del beats["proof_contract"]
    problems = proof_contract_errors(brief, beats)
    assert problems
    assert "proof_contract" in problems[0]


def test_a_brief_without_the_contract_has_no_problem():
    assert proof_contract_errors({}, _beats()) == []


def test_matching_contracts_have_no_problem():
    assert proof_contract_errors({"contract_version": 2}, _beats()) == []


def test_the_beats_file_is_where_the_contract_lives():
    """The contract is declared in the beat plan, next to the beats it governs."""
    beats = _beats()
    assert beats["proof_contract"] == PROOF_CONTRACT
