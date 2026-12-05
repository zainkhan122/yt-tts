"""Tests for contract version 2 (owner 2026-12-05).

Version 2 adds two promises to a plan/brief:

  * the PROOF CONTRACT - every feature beat shows an action and its outcome (B14/B15/B16), and
  * the AIO/GEO/LLMO ANSWER PACK - a direct answer, an entity line, three citable facts and a
    short summary, with the answer first in the YouTube description.

Both are opt-in per brief: a brief without `contract_version` keeps the legacy behaviour, so a
brief, receipt or published Short that predates this contract is untouched.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from tools import brief_lint, seo_pack, video_plan  # noqa: E402

KEYWORD = "live call interpreter"


# --------------------------------------------------------------------- fixtures
def answer_pack(keyword=KEYWORD):
    answer = f"{keyword} is an app that interprets live calls and shows the translation on screen."
    return {
        "answer": answer,
        "entity": f"{keyword} is a live interpretation app for calls.",
        "facts": [
            "It reads the system audio directly, with no bot in the meeting.",
            "It detects the spoken language within 2 seconds.",
            "It supports 14 language pairs today.",
        ],
        "summary": ("The tool listens to the call audio and writes the translation on screen. "
                    "It runs beside the call rather than joining it as a bot. "
                    "The language pair has to be selected before the call starts."),
    }


def seo_block(keyword=KEYWORD, pack=None):
    answer = (pack or answer_pack(keyword))["answer"]
    description = answer + " It is free and open source. " + ("x" * 60)
    return {
        "keyword": keyword,
        "aliases": ["live translation"],
        "onscreen_first3s": "LIVE INTERPRETER FOR CALLS",
        "youtube": {
            "title": f"{keyword} for live calls",
            "description": description,
            "hashtags": ["#Shorts", "#liveinterpretation", "#calls", "#translation", "#speech"],
            "tags": [keyword, "live translation", "calls", "speech"],
        },
        "tiktok": {"caption": f"{keyword} for live calls. Would you use it?",
                   "hashtags": ["#liveinterpretation", "#calls", "#translation", "#speech", "#ai"]},
        "instagram": {"caption": f"{answer} Would you use it?",
                      "hashtags": ["#liveinterpretation", "#calls", "#translation", "#speech", "#ai"]},
        "facebook": {"caption": f"{answer} Would you use it?",
                      "hashtags": ["#liveinterpretation", "#calls", "#translation", "#speech", "#ai"]},
        "x": {"text": f"{keyword} for live calls", "hashtags": ["#liveinterpretation"]},
        "answer_pack": pack if pack is not None else answer_pack(keyword),
    }


def brief(contract=None, pack=None, proof=True):
    b = {
        "id": "contract-fixture",
        "capture": "captures/contract-fixture",
        "title": "Fixture",
        "keywords": ["fixture"],
        "facts": {"checked": "2026-12-05"},
        "credits_on_screen": "",
        "sources": ["https://example.com"],
        "verify_before_render": ["checked"],
        "research_basis": ["research/social/decode-test.md"],
        "scenes": [{"id": "hook", "type": "steps", "heading": "HOOK", "steps": ["one"],
                    "say": "A hook."}],
        "seo": seo_block(pack=pack),
        "qa_gates": False,
    }
    if contract is not None:
        b["contract_version"] = contract
    if proof:
        b["proof_plan"] = [{"claim": "c1", "evidence": "source:https://example.com",
                            "how_shown": "the call window with the audio read directly",
                            "action": "the call window with the audio read directly",
                            "outcome": "the translation appears on screen"}]
    return b


def write_brief(tmp: Path, payload: dict) -> Path:
    path = tmp / f"{payload['id']}.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def codes(findings, code):
    return [f for f in findings if f["id"] == code]


# ------------------------------------------------------------------ answer pack
class AnswerPackTests(unittest.TestCase):
    def test_a_complete_answer_pack_passes(self):
        _, errors, warns, findings, *_ = seo_pack.check(json.dumps(brief(contract=2)))
        self.assertEqual([c for c in codes(findings, "SP200") if c["severity"] == "error"], [])
        self.assertEqual([e for e in errors if "answer pack" in e], [])

    def test_contract_2_without_a_pack_is_an_error(self):
        b = brief(contract=2)
        b["seo"].pop("answer_pack")
        _, errors, _, findings, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP200]")])
        self.assertTrue(codes(findings, "SP200"))

    def test_a_legacy_brief_without_a_pack_only_warns(self):
        """Opt-in: briefs that predate the contract are not broken."""
        b = brief()
        b["seo"].pop("answer_pack")
        _, errors, warns, findings, *_ = seo_pack.check(json.dumps(b))
        self.assertEqual([e for e in errors if e.startswith("[SP200]")], [])
        self.assertTrue([w for w in warns if w.startswith("[SP200]")])

    def test_the_answer_must_name_the_keyword(self):
        pack = answer_pack()
        pack["answer"] = "It is an app that interprets live calls and shows the translation."
        b = brief(contract=2, pack=pack)
        _, errors, _, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP201]")])

    def test_the_answer_must_be_one_sentence_in_range(self):
        pack = answer_pack()
        pack["answer"] = ("A live call interpreter is an app that interprets live calls. "
                          "It also shows the translation on screen.")
        b = brief(contract=2, pack=pack)
        _, errors, _, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP201]")])

    def test_the_entity_line_must_state_what_the_tool_is(self):
        pack = answer_pack()
        pack["entity"] = "the live call interpreter app"
        b = brief(contract=2, pack=pack)
        _, errors, _, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP202]")])

    def test_exactly_three_facts(self):
        pack = answer_pack()
        pack["facts"] = pack["facts"][:2]
        b = brief(contract=2, pack=pack)
        _, errors, _, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP203]")])

    def test_a_fact_with_a_marketing_adjective_is_rejected(self):
        pack = answer_pack()
        pack["facts"][0] = "It is a powerful interpreter that reads the system audio directly."
        b = brief(contract=2, pack=pack)
        _, errors, _, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP204]")])

    def test_a_fact_without_a_number_warns(self):
        pack = answer_pack()
        pack["facts"][1] = "It detects the spoken language within a couple of seconds."
        b = brief(contract=2, pack=pack)
        _, errors, warns, _, *_ = seo_pack.check(json.dumps(b))
        self.assertEqual([e for e in errors if e.startswith("[SP205]")], [])
        self.assertTrue([w for w in warns if w.startswith("[SP205]")])

    def test_the_summary_must_be_two_to_four_sentences(self):
        pack = answer_pack()
        pack["summary"] = "One sentence only."
        b = brief(contract=2, pack=pack)
        _, errors, _, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP206]")])

    def test_the_answer_must_be_first_in_the_description(self):
        b = brief(contract=2)
        b["seo"]["youtube"]["description"] = ("A short intro line. " * 12) + \
            b["seo"]["youtube"]["description"]
        _, errors, warns, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP207]")])
        self.assertTrue([w for w in warns if w.startswith("[SP210]")])

    def test_no_links_or_legal_terms_in_the_pack(self):
        pack = answer_pack()
        pack["summary"] = ("It reads the call audio. See https://example.com/tool for the tool. "
                           "It is free. The last line closes the summary.")
        b = brief(contract=2, pack=pack)
        _, errors, _, _, *_ = seo_pack.check(json.dumps(b))
        self.assertTrue([e for e in errors if e.startswith("[SP209]")])

    def test_a_caption_without_the_answer_warns(self):
        b = brief(contract=2)
        b["seo"]["instagram"]["caption"] = "A caption with no answer sentence in it."
        _, errors, warns, _, *_ = seo_pack.check(json.dumps(b))
        self.assertEqual([e for e in errors if e.startswith("[SP208]")], [])
        self.assertTrue([w for w in warns if w.startswith("[SP208]")])

    def test_tiktok_and_x_are_reported_as_packaged_only(self):
        _, errors, warns, findings, *_ = seo_pack.check(json.dumps(brief(contract=2)))
        self.assertEqual([e for e in errors if e.startswith("[SP120]")], [])
        self.assertTrue([w for w in warns if w.startswith("[SP120]")])
        self.assertTrue(codes(findings, "SP120"))


# ---------------------------------------------------------------- brief lint
class BriefLintContractTests(unittest.TestCase):
    def test_contract_2_without_an_answer_pack_is_a_block(self):
        import tempfile
        b = brief(contract=2)
        b["seo"].pop("answer_pack")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_brief(Path(tmp), b)
            _bid, errors, _warns, _findings = brief_lint.check(path)
        self.assertTrue([e for e in errors if e.startswith("[BL121]")])

    def test_contract_2_needs_action_and_outcome_on_every_proof_entry(self):
        import tempfile
        b = brief(contract=2)
        b["proof_plan"][0].pop("outcome")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_brief(Path(tmp), b)
            _bid, errors, _warns, _findings = brief_lint.check(path)
        self.assertTrue([e for e in errors if e.startswith("[BL122]")])

    def test_an_unknown_contract_version_is_a_block(self):
        import tempfile
        b = brief(contract=7)
        with tempfile.TemporaryDirectory() as tmp:
            path = write_brief(Path(tmp), b)
            _bid, errors, _warns, _findings = brief_lint.check(path)
        self.assertTrue([e for e in errors if e.startswith("[BL120]")])

    def test_a_legacy_brief_is_not_blocked(self):
        import tempfile
        b = brief()
        b["seo"].pop("answer_pack")
        with tempfile.TemporaryDirectory() as tmp:
            path = write_brief(Path(tmp), b)
            _bid, errors, _warns, _findings = brief_lint.check(path)
        self.assertEqual([e for e in errors if e.startswith("[BL12")], [])


# ---------------------------------------------------------------- video plan
def plan(contract=None, outcome=None):
    p = {
        "id": "plan-fixture",
        "hook": "Need a translator on every call?",
        "script_review": {"viewer_outcome": "x", "hook_reason": "y", "demonstration": "z",
                          "payoff": "p", "caveat": "c", "reviewer": "r"},
        "points": [{"n": 1, "claim": "A claim", "spoken": "A spoken line without digits.",
                    "source": "https://example.com", "title": "T", "sub": "A sub line.",
                    "visual": {"kind": "steps", "intent": "the call window with audio read directly",
                               "outcome": outcome if outcome is not None else
                               "the translation appears on screen",
                               "steps": ["a", "b", "c"]}}],
        "catch": "It needs the language pair chosen first.",
        "catch_sub": "A catch sub line.",
        "catch_visual": {"kind": "steps", "steps": ["a", "b", "c"]},
    }
    if contract is not None:
        p["contract_version"] = contract
    return p


class PlanContractTests(unittest.TestCase):
    def test_contract_2_requires_a_visual_outcome(self):
        results = video_plan.check(plan(contract=2, outcome=""))
        blocked = [m for s, m in results if s == "BLOCK"]
        self.assertTrue([m for m in blocked if "visual.outcome" in m])

    def test_contract_2_requires_the_outcome_to_share_a_word_with_the_action(self):
        results = video_plan.check(plan(contract=2, outcome="a completely unrelated result"))
        blocked = [m for s, m in results if s == "BLOCK"]
        self.assertTrue([m for m in blocked if "shares a word" in m])

    def test_an_unknown_contract_version_blocks(self):
        results = video_plan.check(plan(contract=9))
        blocked = [m for s, m in results if s == "BLOCK"]
        self.assertTrue([m for m in blocked if "contract_version" in m])

    def test_a_legacy_plan_only_warns(self):
        results = video_plan.check(plan())
        blocked = [m for s, m in results if s == "BLOCK"]
        self.assertEqual([m for m in blocked if "contract_version" in m], [])
        self.assertTrue([m for s, m in results if s == "WARN" and "contract_version" in m])


if __name__ == "__main__":
    unittest.main()
