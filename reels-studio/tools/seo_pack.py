#!/usr/bin/env python3
"""
SEO pack: turn a brief's `seo` block into ready-to-paste, VALIDATED copy for YouTube Shorts, TikTok, Instagram Reels,
Facebook Reels and X. Copy is written per video (by the agent); this tool enforces 2026 platform rules
(PLAYBOOK.md §9) and the universal "triple keyword alignment":
  keyword in the first words of title/caption  +  on screen in the first 3 s  +  spoken in the first 5 s.

  python3 tools/seo_pack.py briefs/spotlight-universal-modder-01.json          # -> renders/<id>/seo.md (+ exit 1 on errors)

Brief schema:
  "seo": {"keyword": "AI game modding", "aliases": ["mod PC games with AI"],
          "youtube": {"title": "...", "description": "...", "hashtags": ["#Shorts", ...], "tags": ["...", ...]},
          "tiktok": {"caption": "...", "hashtags": [...]}, "instagram": {"caption": "...", "hashtags": [...]},
          "facebook": {"caption": "...", "hashtags": [...]}, "x": {"text": "...", "hashtags": [...]},
          "onscreen_first3s": "AI MODS ANY PC GAME",   # optional (else the hook scene headline)
          "answer_pack": {"answer": "...", "entity": "...", "facts": ["...", "...", "..."],
                          "summary": "..."}}            # AIO / GEO / LLMO layer (contract_version 2)

PLATFORM STATUS (owner 2026-12-05): this system publishes **Facebook + Instagram** (Buffer) and
**YouTube** (native direct-Shorts). TikTok and X are packaged for completeness only - there is no
publish path for them, so their copy is never posted. SP120 reports that status as a warning.

The answer pack is the metadata layer for answer engines (AIO), generative engines (GEO) and
language models (LLMO): one direct answer, one entity line, exactly three citable facts and a
short summary. It is opt-in per brief: a brief with "contract_version": 2 MUST carry it
(SP200 is an error), an older brief only gets a warning, so nothing already approved changes.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_QA = json.loads((Path(__file__).resolve().parents[1] / "config" / "qa-thresholds.json").read_text(encoding="utf-8"))
HASHTAGS_EXACT = int(_QA["hashtags_per_platform"])  # owner decision 4 Nov 2026: 5 hashtags (overrides PLAYBOOK §1 "<=3")
RULES = {  # platform: (main field, hard max chars, soft max chars, hashtags min, hashtags max, keyword within first N words)
    "youtube": ("title", 100, 60, HASHTAGS_EXACT, HASHTAGS_EXACT, 4),
    "tiktok": ("caption", 4000, 300, HASHTAGS_EXACT, HASHTAGS_EXACT, 8),
    "instagram": ("caption", 2200, 400, HASHTAGS_EXACT, HASHTAGS_EXACT, 10),
    "facebook": ("caption", 5000, 400, HASHTAGS_EXACT, HASHTAGS_EXACT, 10),
    "x": ("text", 280, 240, 0, 2, 12),
}
GENERIC_TAGS = {"#ai", "#coding", "#video", "#tech", "#technology", "#viral", "#fyp", "#foryou", "#foryoupage", "#trending", "#programming"}
CREDIT_TEXT = re.compile(r"\bcredits?\b|own (browser )?captures?|\(checked \d{4}|checked 20\d\d-", re.I)
URL_X = 23  # X counts every link as 23 chars

# Stable rule IDs: code -> (severity, one-line meaning). The receipt stores code + exact message.
RULE_IDS = {
    "SP001": ("error", "seo.keyword present"),
    "SP010": ("warning", "keyword spoken in the first ~10 s"),
    "SP011": ("warning", "keyword in the on-screen text of the first 3 s"),
    "SP020": ("error", "platform block present"),
    "SP030": ("error", "field within the platform hard character limit"),
    "SP031": ("warning", "field within the recommended character limit"),
    "SP040": ("error", "hashtag count within the platform maximum"),
    "SP041": ("warning", "hashtag count within the recommended range"),
    "SP042": ("error", "hashtag count is exactly the owner's count (config/qa-thresholds.json hashtags_per_platform)"),
    "SP050": ("error", "hashtags are well formed"),
    "SP051": ("warning", "no generic tags (#fyp/#viral)"),
    "SP060": ("error", "keyword within the first N words of the field"),
    "SP070": ("error", "youtube: #Shorts in the description hashtags"),
    "SP110": ("warning", "youtube: description is one paragraph"),
    "SP111": ("warning", "youtube: description length within the reference middle 50%"),
    "SP090": ("error", "no generic hashtags (#AI, #Coding, #Video, #Tech, #Viral...) — niche tags only"),
    "SP091": ("error", "no credits/attribution/capture-note text in visible copy (credits live in the kit)"),
    "SP071": ("error", "youtube: keyword in the first 150 chars of the description"),
    "SP072": ("error", "youtube: backend tags within 500 chars"),
    "SP080": ("warning", "no licence/legal term in a title or first line (benefit-first copy)"),
    "SP081": ("warning", "no licence/legal term in the first 150 chars of the youtube description"),
    # Search-tuned copy (owner 31 Oct): the title, tags and captions must carry the search phrase.
    "SP100": ("error", "youtube: primary keyword in the title (search phrase first)"),
    "SP101": ("error", "youtube: 4-10 backend tags, including the keyword and at least two aliases"),
    "SP102": ("error", "youtube: description first line is a full sentence of 60+ chars that names the keyword"),
    "SP103": ("error", "links: only the YouTube description carries one link (the tool page); no link in any other platform's copy"),
    "SP104": ("error", "hashtags: at least one hashtag built from the keyword (e.g. #aivoicecloning)"),
    # The answer pack (owner 2026-12-05): the same copy has to work for search, for answer engines
    # (AIO), for generative engines (GEO) and for language models (LLMO). That needs one more
    # artifact: a direct answer, an entity line, citable facts and a short summary.
    "SP200": ("error", "seo.answer_pack present (answer, entity, facts, summary)"),
    "SP201": ("error", "answer pack: the answer is one sentence of 40-200 chars that names the keyword"),
    "SP202": ("error", "answer pack: the entity line states what the tool is and names the keyword"),
    "SP203": ("error", "answer pack: exactly three citable facts"),
    "SP204": ("error", "answer pack: a fact is a plain attributable statement (no marketing adjectives, no link)"),
    "SP205": ("warning", "answer pack: a fact carries no number - a specific number makes a fact citable"),
    "SP206": ("error", "answer pack: the summary is 2-4 sentences, 80-700 chars, no link"),
    "SP207": ("error", "answer pack: the answer sentence is in the YouTube description's first 200 chars (answer-first)"),
    "SP208": ("warning", "answer pack: the Instagram/Facebook caption does not carry the answer sentence"),
    "SP209": ("error", "answer pack: no links, credits or legal terms in the answer pack"),
    "SP210": ("warning", "answer pack: the answer is not the description's first line"),
    # Packaging status (owner 2026-12-05): TikTok and X are packaged for completeness. This system
    # publishes Facebook + Instagram (Buffer) and YouTube (native) only - there is no publish path
    # for TikTok or X, so their copy is never posted.
    "SP120": ("warning", "tiktok/x are packaged but this system has no publish path for them (Buffer: Facebook+Instagram, YouTube: native)"),
}

# Viewer-benefit first (owner rule 2026-10-18, PLAYBOOK §9): legal detail goes below the fold.
LEGAL = re.compile(r"\b(licen[cs]e[ds]?|mit|apache|gpl|agpl|lgpl|bsd|mpl|openrail)\b", re.I)

# The answer pack (AIO / GEO / LLMO). A fact that carries a marketing adjective is not citable -
# an answer engine needs a plain, attributable statement.
MARKETING = re.compile(
    r"\b(powerful|revolutionary|game[- ]?changing|seamless|cutting[- ]edge|state[- ]of[- ]the[- ]art|"
    r"best[- ]in[- ]class|effortless|blazing|incredible|amazing|ultimate|perfect|magic(?:al)?|"
    r"stunning|beautiful|unbeatable|insanely|supercharge|transform(?:s|ative)?|next[- ]gen)\b", re.I)

#: The brief/plan contract version that turns the answer pack from a warning into a gate.
ANSWER_PACK_CONTRACT = 2


def _sentences(text: str) -> list[str]:
    """Split a copy block into sentences (a final period is optional)."""
    parts = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


def _pack_text(pack: dict) -> str:
    """Every string in the answer pack, flattened for the link/credit/legal scan."""
    out = []
    for key in ("answer", "entity", "summary"):
        out.append(str(pack.get(key) or ""))
    facts = pack.get("facts")
    if isinstance(facts, list):
        out.extend(str(f) for f in facts)
    return "\n".join(out)


def check_answer_pack(brief: dict, seo: dict, kws: list[str], primary: str, add) -> None:
    """Validate the answer pack: the AIO / GEO / LLMO metadata layer.

    The pack is opt-in per brief: `"contract_version": 2` in the brief (copied from the plan) makes
    it mandatory (SP200 is an ERROR); an older brief without the contract only gets a warning, so
    briefs, receipts and approvals that predate this layer are untouched.
    """
    try:
        contract = int(brief.get("contract_version") or 0)
    except (TypeError, ValueError):
        contract = 0
    pack = seo.get("answer_pack")
    if not isinstance(pack, dict) or not pack:
        # Opt-in: a brief that declares contract_version 2 is blocked without the pack; an older
        # brief only gets a warning, so nothing already approved changes.
        sev = "error" if contract >= ANSWER_PACK_CONTRACT else "warning"
        add("SP200", "seo.answer_pack missing - an AIO/GEO/LLMO answer pack "
                     "(answer, entity, 3 facts, summary) is required when the brief declares "
                     f"contract_version {ANSWER_PACK_CONTRACT}", sev)
        return

    answer = str(pack.get("answer") or "").strip()
    entity = str(pack.get("entity") or "").strip()
    summary = str(pack.get("summary") or "").strip()
    facts = pack.get("facts")
    facts = facts if isinstance(facts, list) else []

    # SP201 the answer: one sentence, 40-200 chars, names the keyword.
    if not (40 <= len(answer) <= 200):
        add("SP201", f"answer pack: the answer is {len(answer)} chars; it must be 40-200")
    if len(_sentences(answer)) != 1:
        add("SP201", "answer pack: the answer must be ONE sentence")
    if primary and not has_kw(answer, [primary]):
        add("SP201", f"answer pack: the answer does not name the keyword '{primary}'")

    # SP202 the entity line: what the tool IS, and it names the keyword.
    if primary and not has_kw(entity, [primary]):
        add("SP202", f"answer pack: the entity line does not name the keyword '{primary}'")
    if not re.search(r"\bis (a|an)\b", entity, re.I):
        add("SP202", "answer pack: the entity line must state what the tool is ('<keyword> is a ...')")

    # SP203 exactly three citable facts.
    if len(facts) != 3:
        add("SP203", f"answer pack: {len(facts)} facts; exactly 3 citable facts are required")

    # SP204/SP205 each fact: plain, attributable, and specific.
    for i, fact in enumerate(facts, 1):
        text = str(fact or "").strip()
        if not text:
            add("SP204", f"answer pack: fact {i} is empty")
            continue
        if not text.endswith((".", "!", "?")):
            add("SP204", f"answer pack: fact {i} is not a complete statement")
        if MARKETING.search(text):
            add("SP204", f"answer pack: fact {i} uses a marketing adjective - an answer engine "
                         "needs a plain attributable fact")
        if re.search(r"https?://|\b[\w-]+\.(com|io|dev|ai|org)/", text):
            add("SP204", f"answer pack: fact {i} contains a link - a citable fact is a statement, "
                         "not a pointer")
        if not re.search(r"\d", text):
            add("SP205", f"answer pack: fact {i} carries no number - a specific number makes a "
                         "fact citable")

    # SP206 the summary: 2-4 sentences, 80-700 chars, no link.
    ns = len(_sentences(summary))
    if not (2 <= ns <= 4):
        add("SP206", f"answer pack: the summary is {ns} sentences; it must be 2-4")
    if not (80 <= len(summary) <= 700):
        add("SP206", f"answer pack: the summary is {len(summary)} chars; it must be 80-700")

    # SP209 nothing in the pack is a link, a credit line or a legal term.
    whole = _pack_text(pack)
    if re.search(r"https?://|\b[\w-]+\.(com|io|dev|ai|org)/", whole):
        add("SP209", "answer pack: contains a link - the answer pack is for engines, not for clicks")
    if CREDIT_TEXT.search(whole):
        add("SP209", "answer pack: contains a credit/capture note - credits live in the kit")
    if LEGAL.search(whole):
        add("SP209", "answer pack: contains a licence/legal term - keep legal detail out of the "
                     "answer layer")

    # SP207/SP210 answer-first: the answer sentence is the first thing the description says.
    yt = (seo.get("youtube") or {})
    desc = str(yt.get("description") or "")
    if answer:
        flat_ans = " ".join(norm(answer).split())
        flat_desc = " ".join(norm(desc).split())
        if flat_ans and flat_ans not in flat_desc[:200]:
            add("SP207", "answer pack: the answer sentence is not in the first 200 chars of the "
                         "YouTube description (answer-first)")
        first_line = desc.split("\n")[0]
        if " ".join(norm(first_line).split()) != flat_ans:
            add("SP210", "answer pack: the answer is not the description's first line")

    # SP208 the social captions carry the answer too (a caption-only reader still gets it).
    for plat in ("instagram", "facebook"):
        cap = str((seo.get(plat) or {}).get("caption") or "")
        if answer and cap:
            if " ".join(norm(answer).split()) not in " ".join(norm(cap).split()):
                add("SP208", f"answer pack: the {plat} caption does not carry the answer sentence")


def norm(s):
    return re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower())


def has_kw(text, kws, first_words=None):
    t = norm(text).split()
    if first_words:
        t = t[:first_words]
    blob = " " + " ".join(t) + " "
    return any((" " + " ".join(norm(k).split()) + " ") in blob for k in kws)


def x_len(text):
    return len(re.sub(r"https?://\S+|\b[\w.-]+\.(com|io|dev|ai|org)/\S*", "x" * URL_X, text))


def kw_tag_ok(tags, primary):
    """A hashtag built from the keyword: '#aivoicecloning' for 'AI voice cloning', or the last two words joined."""
    words = norm(primary).split()
    keys = {"".join(words), "".join(words[-2:])} if len(words) >= 2 else {"".join(words)}
    return any(any(k and k in norm(tg).replace(" ", "") for k in keys) for tg in tags or [])


def check(brief_path_or_text):
    """Validate one brief's seo block.

    -> (brief id, error strings, warning strings, findings). Strings carry a leading "[SPxxx] ";
    findings is the structured form [{"id", "severity", "message"}] that receipts persist.
    Reads a path (str/Path) or a raw JSON text (str starting with "{").
    """
    text = str(brief_path_or_text)
    b = json.loads(text) if text.lstrip().startswith("{") else json.loads(Path(text).read_text(encoding="utf-8"))
    bid = b.get("id") or "?"
    seo = b.get("seo") or {}
    kws = [seo.get("keyword", "")] + seo.get("aliases", [])
    kws = [k for k in kws if k]
    errors, warns, findings, blocks = [], [], [], []

    def add(code, message, severity=None):
        severity = severity or RULE_IDS[code][0]
        (errors if severity == "error" else warns).append(f"[{code}] {message}")
        findings.append({"id": code, "severity": severity, "message": message})

    if not kws:
        add("SP001", "seo.keyword missing")
    # spoken + on-screen alignment from the script
    scenes = b.get("scenes") or []
    spoken5 = " ".join(s.get("say", "") for s in scenes[:1])  # hook line ≈ first 4-5 s at ~170 wpm
    onscreen = seo.get("onscreen_first3s") or (scenes[0].get("headline", "") + " " + scenes[0].get("sub", "") if scenes else "")
    if kws and not has_kw(spoken5 + " " + " ".join(s.get("say", "") for s in scenes[1:3]), kws):
        add("SP010", "keyword not spoken in the first ~10 s: TikTok/YouTube index speech (say it in the hook if natural)")
    if kws and not has_kw(onscreen, kws + [w for k in kws for w in k.split() if len(w) > 3]):
        add("SP011", f"keyword not in on-screen text of the first 3 s ('{onscreen.strip()}')")
    for plat, (field, hard, soft, hmin, hmax, firstn) in RULES.items():
        p = seo.get(plat)
        if not p:
            add("SP020", f"{plat}: missing block")
            continue
        text = p.get(field, "")
        tags = p.get("hashtags", [])
        n = x_len(text + " " + " ".join(tags)) if plat == "x" else len(text)
        if n > hard:
            add("SP030", f"{plat}: {field} {n} chars > hard limit {hard}")
        elif n > soft:
            add("SP031", f"{plat}: {field} {n} chars > recommended {soft}")
        if not (hmin <= len(tags) <= hmax):
            add("SP040" if plat in ("instagram", "x") and len(tags) > hmax else "SP041", f"{plat}: {len(tags)} hashtags (want {hmin}-{hmax})")
        if plat != "x" and b.get("qa_gates") is True and len(tags) != HASHTAGS_EXACT:
            add("SP042", f"{plat}: {len(tags)} hashtags; the owner's count is {HASHTAGS_EXACT}")
        if any(not re.fullmatch(r"#\w+", t) for t in tags):
            add("SP050", f"{plat}: malformed hashtag in {tags}")
        if any(t.lower() in GENERIC_TAGS for t in tags if not (plat == "youtube" and t.lower() == "#shorts")):
            add("SP090", f"{plat}: generic hashtag(s) {[t for t in tags if t.lower() in GENERIC_TAGS]} — use niche tags that name the tool's audience or task")
        if CREDIT_TEXT.search(text or "") or CREDIT_TEXT.search(p.get("description", "") or ""):
            add("SP091", f"{plat}: credits/capture note in visible copy — move it to the kit, keep only a plain source link")
        if any(t.lower() in ("#fyp", "#foryou", "#foryoupage", "#viral") for t in tags):
            add("SP051", f"{plat}: generic tags (#fyp/#viral) carry no signal in 2026")
        if kws and not has_kw(text, kws, firstn):
            add("SP060", f"{plat}: keyword not within the first {firstn} words of the {field}")
        first_line = (text or "").split("\n")[0]
        if LEGAL.search(first_line):
            add("SP080", f"{plat}: licence/legal term in the {field} first line — open with who "
                         f"it's for and what it does for them; legal detail goes at the bottom")
        if plat == "youtube":
            if "#shorts" not in [t.lower() for t in tags]:
                add("SP070", "youtube: #Shorts missing from description hashtags")
            desc = p.get("description", "")
            if kws and not has_kw(desc[:150], kws):
                add("SP071", "youtube: keyword not in the first 150 chars of the description")
            # HOOKS section 5.8 (warnings): one paragraph, and the reference middle-50% length.
            if "\n" in desc.strip():
                add("SP110", "youtube: description has more than one paragraph; the references use one paragraph")
            lo, hi = _QA.get("description_chars_ref", [263, 569])
            if desc and not (lo <= len(desc) <= hi):
                add("SP111", f"youtube: description {len(desc)} chars; reference middle 50% is {lo}-{hi}")
            if len(",".join(p.get("tags", []))) > 500:
                add("SP072", "youtube: backend tags exceed 500 chars")
        blocks.append((plat, p, text, tags))
    # Search-tuned copy checks (owner 31 Oct, SEO standard in docs/seo-standard.md)
    yt = seo.get("youtube") or {}
    primary = (seo.get("keyword") or "").strip()
    if primary and yt:
        if not has_kw(yt.get("title", ""), [primary]):
            add("SP100", f"youtube: title does not contain the keyword '{primary}'")
        ytags = yt.get("tags", []) or []
        alias_hits = [a for a in seo.get("aliases", []) if has_kw(" ".join(ytags), [a])]
        if not (4 <= len(ytags) <= 10) or not has_kw(" ".join(ytags), [primary]) or (seo.get("aliases") and len(alias_hits) < min(2, len(seo.get("aliases", [])))):
            add("SP101", f"youtube: {len(ytags)} backend tags; need 4-10, the keyword, and at least two aliases")
        first_line = (yt.get("description", "") or "").split("\n")[0]
        if len(first_line) < 60 or not has_kw(first_line, kws):
            add("SP102", f"youtube: first description line is {len(first_line)} chars or lacks the keyword")
        if not kw_tag_ok(yt.get("hashtags", []), primary):
            add("SP104", "hashtags: no hashtag built from the keyword")
    if primary:
        for plat in ("instagram", "facebook", "tiktok", "x"):
            p = seo.get(plat) or {}
            if not any(p.get(k) for k in ("caption", "text", "description")):
                continue
            body = " ".join(str(p.get(k, "")) for k in ("caption", "text", "description"))
            if re.search(r"https?://|\b[\w-]+\.(com|io|dev|ai|org)/", body):
                add("SP103", f"links: {plat} copy contains a link; only the YouTube description may carry the tool page")
        if re.search(r"https?://", " ".join(str(v) for v in (yt.get("title", ""),))):
            add("SP103", "links: youtube title contains a link")
        if len(re.findall(r"https?://", yt.get("description", "") or "")) > 1:
            add("SP103", "links: youtube description has more than one link")
    for plat in ("instagram", "facebook", "tiktok"):
        p = seo.get(plat) or {}
        if primary and p.get("hashtags") and not kw_tag_ok(p["hashtags"], primary):
            add("SP104", f"hashtags: {plat} has no hashtag built from the keyword")
    # The AIO/GEO/LLMO answer pack (opt-in per brief via contract_version).
    check_answer_pack(b, seo, kws, primary, add)
    # Platform status: TikTok and X are packaged but this system has no publish path for them.
    packaged_only = [p for p in ("tiktok", "x") if seo.get(p)]
    if packaged_only:
        add("SP120", f"packaged but never posted: {', '.join(packaged_only)} - this system "
                     "publishes Facebook + Instagram (Buffer) and YouTube (native); there is no "
                     "TikTok or X publish path")
    return bid, errors, warns, findings, b, seo, blocks, spoken5, onscreen


def render_report(b, seo, blocks, spoken5, onscreen, errors, warns, findings):
    out_dir = ROOT / "renders" / b["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    L = [f"# SEO pack: {b['id']}", "", f"**Primary keyword:** `{seo.get('keyword', '')}` · aliases: {', '.join(seo.get('aliases', [])) or '-'}",
         f"**Triple alignment:** spoken hook \"{spoken5[:90]}…\" · on-screen first 3 s \"{onscreen.strip()}\"", ""]
    names = {"youtube": "YouTube Shorts", "tiktok": "TikTok", "instagram": "Instagram Reels", "facebook": "Facebook Reels", "x": "X"}
    pack = seo.get("answer_pack")
    if isinstance(pack, dict) and pack:
        L += ["## Answer pack (SEO / AIO / GEO / LLMO)", "",
              "**Direct answer (AIO)**", "```", str(pack.get("answer", "")).strip(), "```", "",
              "**Entity (GEO)**", "```", str(pack.get("entity", "")).strip(), "```", "",
              "**Citable facts**", ""]
        for fact in (pack.get("facts") or []):
            L.append(f"- {str(fact).strip()}")
        L += ["", "**Summary (LLMO)**", "```", str(pack.get("summary", "")).strip(), "```", ""]
    L += ["## Platform status", "",
          "- Facebook + Instagram: published through Buffer",
          "- YouTube: published natively (direct Shorts)",
          "- TikTok / X: packaged only - this system has no publish path for them", ""]
    for plat, p, text, tags in blocks:
        L += [f"## {names[plat]}", ""]
        if plat == "youtube":
            desc_txt = p.get("description", "").strip()
            cr = (b.get("credits_on_screen") or "").strip()
            links = re.findall(r"[\w-]+(?:\.[\w-]+)+/[\w./-]+|[\w-]+\.(?:com|ai|org|io|dev|app|video)\b", cr)
            L += ["**Title**", "```", text, "```", "**Description**", "```", desc_txt + ("\n\n" + " ".join(x for x in tags if x not in desc_txt) if any(x not in desc_txt for x in tags) else ""), "```",
                  "**Tags (backend)**", "```", ", ".join(p.get("tags", [])), "```", ""]
        else:
            L += ["```", text.strip() + ("\n\n" + " ".join(x for x in tags if x not in text) if any(x not in text for x in tags) else ""), "```", ""]
    L += ["## Checks", ""] + [f"- ❌ {e}" for e in errors] + [f"- ⚠ {w}" for w in warns] + (["- ✅ all platform rules pass"] if not errors and not warns else [])
    (out_dir / "seo.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out_dir / "seo.md", findings


def main():
    argv = sys.argv[1:]
    as_json = "--json" in argv
    args = [a for a in argv if a != "--json"]
    if not args:
        print(__doc__)
        return 2
    rc = 0
    report = {}
    for a in args:
        bid, errors, warns, findings, b, seo, blocks, spoken5, onscreen = check(a)
        path, _ = render_report(b, seo, blocks, spoken5, onscreen, errors, warns, findings)
        report[bid] = {"errors": errors, "warnings": warns, "findings": findings}
        if as_json:
            rc = rc or bool(errors)
            continue
        print(f"seo pack -> {path.relative_to(ROOT)}  ({len(errors)} errors, {len(warns)} warnings)")
        for e in errors:
            print("  ❌", e)
        for w in warns:
            print("  ⚠", w)
        rc = rc or bool(errors)
    if as_json:
        print(json.dumps(report, indent=2))
    return 1 if rc else 0


if __name__ == "__main__":
    sys.exit(main())
