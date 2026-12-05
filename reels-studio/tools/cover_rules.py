#!/usr/bin/env python3
"""Single source of truth for the cover contract; see COVER-RULES.md.

Rendering/layouts are implemented only in tools.cover_make. This module owns policy
constants and validation primitives consumed by planning, rendering, and QA.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADLINE_WORDS = (4, 5)
CONCEPTS = 3
LAYOUTS = ("bleed", "window", "split")
MIN_MEDIA_SIDE = 1080
CONTRAST_MIN = 4.5
CANVAS = (1080, 1920)
SAFE_TOP, SAFE_BOTTOM = 335, 1610
SAFE_LEFT, SAFE_RIGHT = 54, 1026
MEDIA_KINDS = ("tool_media", "designed")
HEADLINE_CHARS = re.compile(r"^[A-Z0-9 ?!',\-]+$")
DESIGN_NOTE_MIN = 20
MIN_COVER_STDDEV = 25
# Explicit legacy still-media exceptions: only their capture-source diversity check is waived.
NO_VIDEO_STILL_ALLOWED = {"repo-deeptutor-01", "repo-impeccable-01", "repo-edge0-01", "repo-cleanyourtv-01"}


def headline_problems(text):
    if not isinstance(text, str) or not text.strip():
        return ["headline is empty"]
    out=[]
    n=len(text.split())
    if not HEADLINE_WORDS[0] <= n <= HEADLINE_WORDS[1]:
        out.append(f"headline {text!r} has {n} words (must be {HEADLINE_WORDS[0]}-{HEADLINE_WORDS[1]})")
    if text != text.upper(): out.append(f"headline {text!r} is not all caps")
    if not HEADLINE_CHARS.fullmatch(text): out.append(f"headline {text!r} has characters outside A-Z, digits and ? ! ' , -")
    return out


def media_problems(media, tool_dir=None, cover_dir=None):
    if not isinstance(media,dict): return ["media missing"]
    kind=media.get("kind")
    if kind not in MEDIA_KINDS: return [f"media kind {kind!r} must be one of {MEDIA_KINDS}"]
    if kind=="designed":
        note=media.get("design","")
        if not isinstance(note,str) or len(note.strip())<DESIGN_NOTE_MIN:
            return ["designed media needs a design note (what the graphic shows of the tool, >= 20 characters)"]
        base=cover_dir
    else: base=tool_dir
    name=media.get("file")
    if not isinstance(name,str) or not name or Path(name).name != name:
        return [f"{kind} media needs a safe file name"]
    if base is None: return []
    path=Path(base)/name
    if not path.is_file(): return [f"{kind} media file missing: {path}"]
    try:
        from PIL import Image
        with Image.open(path) as im:
            w,h=im.size
            im.verify()
    except Exception as exc: return [f"{kind} media unreadable: {path.name} ({exc})"]
    if max(w,h)<MIN_MEDIA_SIDE:
        return [f"{kind} media {path.name} is {w}x{h}; longest side must be >= {MIN_MEDIA_SIDE}px"]
    return []


def concepts_problems(concepts,tool_dir=None,cover_dir=None):
    if not isinstance(concepts,list): return ["cover.concepts must be a list of three concepts"]
    out=[]
    if len(concepts)!=CONCEPTS: out.append(f"cover needs {CONCEPTS} concepts, found {len(concepts)}")
    layouts=[c.get("layout") for c in concepts if isinstance(c,dict)]
    if sorted(layouts)!=sorted(LAYOUTS): out.append(f"concept layouts must be exactly {LAYOUTS}, found {layouts}")
    for i,c in enumerate(concepts):
        if not isinstance(c,dict): out.append(f"concept {i} is not an object");continue
        out.extend(f"concept {i}: {p}" for p in headline_problems(c.get("text")))
        out.extend(f"concept {i}: {p}" for p in media_problems(c.get("media"),tool_dir,cover_dir))
    texts=[c.get("text") for c in concepts if isinstance(c,dict)]
    if len(set(texts))!=len(texts): out.append("concept headlines must differ from each other")
    return out


def plan_cover_problems(plan,tool_dir=None,cover_dir=None):
    cov=plan.get("cover") or {}
    concepts=cov.get("concepts")
    out=concepts_problems(concepts,tool_dir,cover_dir)
    texts=[c.get("text") for c in concepts or [] if isinstance(c,dict)]
    if cov.get("text") not in texts: out.append("cover.text must be the headline of one of the three concepts")
    return out


def validate_image(path,headline=None,subheading=None):
    """Validate a flattened 1080x1920 cover and optional cover text contract."""
    problems=[]
    if headline is not None: problems.extend(headline_problems(headline))
    try:
        from PIL import Image,ImageStat
        with Image.open(path) as im:
            im.load()
            if im.size!=CANVAS: problems.append(f"cover size {im.size} != {CANVAS}")
            std=ImageStat.Stat(im.convert("L")).stddev[0]
            if std<MIN_COVER_STDDEV: problems.append(f"cover looks blank: stddev {std:.1f} < {MIN_COVER_STDDEV}")
    except Exception as exc: problems.append(f"cover image unreadable: {exc}")
    return problems
