#!/usr/bin/env python3
"""Validate an agent-written video plan. The plan is the brain; this file only checks it.

A plan lives at videos/<id>/plan.json and is written by the agent from the tool's own material.
Nothing in the plan is supplied by a template. The checks below enforce the owner's rules:

  * a viewer-first hook statement or question; legacy 'question' plans remain compatible
  * new 'hook' plans carry a recorded editorial review (outcome, demonstration, payoff and caveat)
  * 1 to 5 points, numbered 1..n, each with a claim, a spoken line and a source URL (https)
  * spoken lines: no digits (no exact figures), no URLs, no legal/licence/terms/privacy words,
    at most 180 characters
  * every point has a visual of a known kind with the fields that kind needs
  * an asset named in a plan must exist in the workspace
  * a catch line (the cost, limit or what it cannot do)

Exit 0 = PASS, 1 = BLOCK. Usage:
  python3 tools/video_plan.py videos/repo-ifixai-01/plan.json
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[1]
VISUAL_KINDS = {
    "findings": ("rows",),
    "chips": ("chips",),
    "steps": ("steps",),
    "chart": ("asset",),
    "tiers": ("tiers",),
    "clip": ("asset",),
    "diagram": ("intent",),
    "animation": ("animation",),
}
LEGAL = re.compile(r"\b(licen[cs]e[ds]?|licensing|terms|privacy|legal|copyright|gdpr|tos)\b", re.I)
MAX_CHARS = 180

#: The plan/brief contract version this studio implements (owner 2026-12-05).
#: Version 2 adds the per-beat proof contract and the AIO/GEO/LLMO answer pack.
CONTRACT_VERSION = 2


def check(plan):
    res = []

    def add(ok, msg):
        res.append(("PASS" if ok else "BLOCK", msg))

    def warn(msg):
        res.append(("WARN", msg))

    hook = plan.get("hook")
    if hook is not None:
        add(isinstance(hook, str) and bool(hook.strip()), "viewer-first hook is written (statement or question)")
        review = plan.get("script_review") or {}
        for field in ("viewer_outcome", "hook_reason", "demonstration", "payoff", "caveat", "reviewer"):
            value = review.get(field) if isinstance(review, dict) else None
            add(isinstance(value, str) and bool(value.strip()), f"viewer-first editorial review: {field} recorded")
    else:
        # Older authored plans use this field. New work should use `hook` and its review.
        q = plan.get("question", "")
        add(isinstance(q, str) and bool(q.strip()) and q.strip().endswith("?"), "legacy viewer question present and ends with '?'")
    # Contract version (owner 2026-12-05): the proof contract (per-beat action + outcome) and the
    # AIO/GEO/LLMO answer pack are opt-in per plan/brief. A plan that declares a version we do not
    # implement is BLOCKED (it would silently render without the contract it promised).
    cv = plan.get("contract_version")
    try:
        contract = int(cv) if cv is not None else 0
    except (TypeError, ValueError):
        contract = -1
    add(cv is None or contract == CONTRACT_VERSION,
        f"contract_version is {cv!r} (supported: {CONTRACT_VERSION}; omit for the legacy contract)")
    if cv is None:
        warn("contract_version not declared: the per-beat proof contract and the answer pack are "
             "optional on this plan (legacy contract)")
    elif contract != CONTRACT_VERSION:
        add(False, f"contract_version {contract} is not implemented; supported version is "
                   f"{CONTRACT_VERSION}")
    pts = plan.get("points", [])
    add(1 <= len(pts) <= 5, f"points: {len(pts)} (must be 1 to 5)")
    add([p.get("n") for p in pts] == list(range(1, len(pts) + 1)), "points numbered 1..n in order")
    for p in pts:
        n = p.get("n")
        spoken = p.get("spoken", "")
        add(bool(p.get("claim")), f"point {n}: claim written")
        add(bool(spoken), f"point {n}: spoken line written")
        add(not re.search(r"\d", spoken), f"point {n}: no digits in spoken line (no exact figures)")
        add("http" not in spoken and "www." not in spoken, f"point {n}: no URL in spoken line")
        add(not LEGAL.search(spoken), f"point {n}: no legal/licence/terms wording in spoken line")
        add(len(spoken) <= MAX_CHARS, f"point {n}: spoken line within {MAX_CHARS} characters")
        src = p.get("source", "")
        add(src.startswith("https://"), f"point {n}: source is https")
        vis = p.get("visual") or {}
        kind = vis.get("kind")
        add(kind in VISUAL_KINDS, f"point {n}: visual kind '{kind}' is known")
        for field in VISUAL_KINDS.get(kind, ()):
            ok = bool(vis.get(field)) if field in ("intent", "animation") else bool(p.get(field))
            add(ok, f"point {n}: visual has '{field}'")
        # Proof contract: every feature point declares the ACTION it shows (visual.intent) and the
        # OUTCOME the viewer sees (visual.outcome). A point without an outcome is a claim, not a
        # demonstration.
        if contract == CONTRACT_VERSION:
            add(bool(str(vis.get("intent") or "").strip()),
                f"point {n}: visual.intent names the action the viewer sees")
            outcome = str(vis.get("outcome") or "").strip()
            add(bool(outcome), f"point {n}: visual.outcome names the result the viewer sees")
            if outcome:
                add(len(outcome) <= 160, f"point {n}: visual.outcome at most 160 characters")
                intent_words = set(re.findall(r"[a-z0-9]+", str(vis.get("intent") or "").lower()))
                outcome_words = set(re.findall(r"[a-z0-9]+", outcome.lower()))
                shared = intent_words & outcome_words
                add(bool(shared), f"point {n}: visual.outcome shares a word with visual.intent "
                                  "(the result must come from the shown action)")
        sub = p.get("sub", "")
        add(bool(sub) and len(sub) <= 90 and sub.rstrip()[-1:] in ".!?", f"point {n}: sub-line written, complete, at most 90 characters")
        if p.get("asset"):
            add((ROOT / p["asset"]).exists(), f"point {n}: asset exists {p['asset']}")
    cv = plan.get("catch_visual") or {}
    add(cv.get("kind") in VISUAL_KINDS, "catch visual kind is known")
    add(bool(plan.get("catch_sub")), "catch sub-line written")
    catch = plan.get("catch", "")
    add(bool(catch), "catch line written (cost, limit or what it cannot do)")
    add(not re.search(r"https?://", catch), "no URL in catch line")
    res += check_visual_system(plan)
    res += check_packaging(plan)
    return res


VISUAL_SYSTEMS = ("graphics",)
VISUAL_CATEGORIES = ("coding", "audio", "video3d", "design", "data", "system", "general")


def check_visual_system(plan):
    """The optional visual_system block: which renderer draws this short and in what language.

    "graphics" is the house renderer (reels-studio/graphics): every scene is generated motion
    graphics built from the tool's own features — no official demo clip, no README scroll. The
    category picks the visual language (plate, accent pair, which archetypes are on the table).
    """
    res = []

    def add(ok, msg):
        res.append(("PASS" if ok else "BLOCK", msg))

    vs = plan.get("visual_system")
    if vs is None:
        add(True, "visual system: not declared (the plan builder keeps the current renderer)")
        return res
    add(isinstance(vs, dict), "visual system: is an object")
    if not isinstance(vs, dict):
        return res
    add(vs.get("system") in VISUAL_SYSTEMS, f"visual system: system is one of {VISUAL_SYSTEMS}")
    add(not vs.get("category") or vs.get("category") in VISUAL_CATEGORIES,
        f"visual system: category is one of {VISUAL_CATEGORIES}")
    gdir = vs.get("dir") or f"briefs/graphics/{plan.get('id')}"
    add((ROOT / gdir).is_dir(), f"visual system: graphics dir exists ({gdir})")
    if (ROOT / gdir).is_dir():
        for name in ("features.json", "beats.json", "source.md"):
            add((ROOT / gdir / name).exists(), f"visual system: {gdir}/{name} exists")
    return res


PACKAGING_KEYS = ("brand_line", "seo", "brief_meta", "cover", "cta", "cta_keyword")


def check_packaging(plan):
    """Everything brief_from_plan needs, checked here so a plan fails at authoring time, not at build.

    The copy itself is run through the studio's own copy rules (studio/rules.py), so the wording
    that reaches preflight has already been checked.
    """
    res = []

    def add(ok, msg):
        res.append(("PASS" if ok else "BLOCK", msg))

    for key in PACKAGING_KEYS:
        add(bool(plan.get(key)), f"packaging: '{key}' written")
    bl = plan.get("brand_line", "")
    add(isinstance(bl, str) and 0 < len(bl) <= 40, "packaging: brand_line 1-40 characters")
    kw = plan.get("cta_keyword", "")
    add(isinstance(kw, str) and bool(re.fullmatch(r"[A-Z]{2,12}", kw)), "packaging: cta_keyword is one capital word, 2-12 letters")
    cta = plan.get("cta", "")
    add(isinstance(cta, str) and 0 < len(cta) <= 140 and not re.search(r"https?://", cta), "packaging: cta written, no URL, at most 140 characters")
    # Cover rules live in tools/cover_rules.py (COVER-RULES.md). Three concepts, 4-5 word all-caps
    # headlines, one usable tool asset or a designed graphic per concept. Checked here, at authoring.
    import cover_rules
    pid = str(plan.get("id", ""))
    cover_problems = cover_rules.plan_cover_problems(plan, ROOT / "captures" / pid, ROOT / "covers" / pid)
    add(not cover_problems, "packaging: cover rules (COVER-RULES.md): " + ("; ".join(cover_problems) or "ok"))

    seo = plan.get("seo") or {}
    add(isinstance(seo.get("keyword"), str) and bool(seo.get("keyword")), "packaging: seo.keyword present")
    add(isinstance(seo.get("onscreen_first3s"), str) and 0 < len(seo.get("onscreen_first3s", "")) <= 30, "packaging: seo.onscreen_first3s 1-30 characters")
    for platform in ("youtube", "tiktok", "instagram", "facebook", "x"):
        block = seo.get(platform)
        add(isinstance(block, dict), f"packaging: seo.{platform} present")
    yt = seo.get("youtube") or {}
    add(isinstance(yt.get("title"), str) and bool(yt.get("title")), "packaging: seo.youtube.title present")
    add(isinstance(yt.get("description"), str) and bool(yt.get("description")), "packaging: seo.youtube.description present")
    add(isinstance(yt.get("tags"), list) and len(yt.get("tags", [])) >= 3, "packaging: seo.youtube.tags at least 3")

    meta = plan.get("brief_meta") or {}
    for key in ("title", "niche", "idea"):
        add(bool(meta.get(key)), f"packaging: brief_meta.{key} present")
    add(isinstance(meta.get("keywords"), list) and len(meta.get("keywords", [])) >= 2, "packaging: brief_meta.keywords at least 2")
    viewer = meta.get("viewer") or {}
    add(all(viewer.get(k) for k in ("who", "problem", "job")), "packaging: brief_meta.viewer has who, problem and job")

    # Platform copy rules (length, hashtags, credit words, placeholders, https links).
    try:
        import sys as _sys
        from pathlib import Path as _P
        _sys.path.insert(0, str(ROOT))
        from studio import rules as _rules
        findings = _rules.check_copy({"id": plan.get("id", "?"), "seo": seo, "voice": {"synthetic": True}, "qa_gates": True})  # new plans are new batches (owner, 4 Nov)
        errors = [f for f in findings if f.level == "error"]
        add(not errors, f"copy rules: {len(errors)} problem(s)" + ("" if not errors else ": " + "; ".join(f.code + " " + f.message for f in errors[:4])))
    except Exception as exc:  # the checker itself must not hide a failure
        add(False, f"copy rules could not run: {exc}")
    return res


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    plan = json.loads(path.read_text(encoding="utf-8"))
    results = check(plan)
    for status, msg in results:
        print(f"{status:5} {msg}")
    blocked = [m for s, m in results if s == "BLOCK"]
    print("PLAN", "PASS" if not blocked else f"BLOCK ({len(blocked)} problem(s))")
    return 0 if not blocked else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
