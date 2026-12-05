#!/usr/bin/env python3
"""Cover workflow orchestration: review set audit and selected-cover freeze.

Image composition belongs to cover_make.py; policy/geometry belongs to cover_rules.py.
This module only orchestrates those pieces, emits the human-review artifact set, and
freezes the explicitly selected candidate for downstream production.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import cover_make, cover_rules  # noqa: E402

# Preserve the historical utility surface, but do not duplicate its implementations.
W, H, LAYOUTS, ACCENTS, TYPE = cover_make.W, cover_make.H, cover_make.LAYOUTS, cover_make.ACCENTS, cover_make.TYPE
cover_crop, contain = cover_make.cover_crop, cover_make.contain
fit_text, draw_text_block = cover_make.fit_text, cover_make.draw_text_block
luminance, contrast = cover_make.luminance, cover_make.contrast
block_background, is_blank = cover_make.block_background, cover_make.is_blank
concept_source, make_concepts = cover_make.concept_source, cover_make.make_concepts
NO_VIDEO_STILL_ALLOWED = cover_rules.NO_VIDEO_STILL_ALLOWED


def audit(report, brief_id=None):
    """Audit render measurements and review-set diversity against the shared policy."""
    problems=[]
    if not isinstance(report,list) or len(report)!=cover_rules.CONCEPTS:
        return [f"a cover set needs {cover_rules.CONCEPTS} concepts, rendered {len(report) if isinstance(report,list) else 0}"]
    layouts=[c.get("layout") for c in report]
    if len(set(layouts)) != len(layouts):
        problems.append(f"concepts reuse a layout: {layouts}")
    if sorted(layouts)!=sorted(cover_rules.LAYOUTS):
        problems.append(f"concept layouts must be exactly {cover_rules.LAYOUTS}, found {layouts}")
    sources=[c.get("source") for c in report]
    if len(set(sources))!=len(sources) and brief_id not in cover_rules.NO_VIDEO_STILL_ALLOWED:
        seen,dupes=set(),set()
        for source in sources:
            (dupes if source in seen else seen).add(source)
        problems.append(f"concepts share capture images ({', '.join(sorted(str(x) for x in dupes))}); each concept needs its own real media")
    for c in report:
        text=c.get("text")
        problems.extend(f"concept {c.get('concept')}: {p}" for p in cover_rules.headline_problems(text))
        box=c.get("text_box") or []
        if len(box)!=4:
            problems.append(f"concept {c.get('concept')} has no valid text_box measurement")
        else:
            if box[1]<cover_rules.SAFE_TOP or box[3]>cover_rules.SAFE_BOTTOM:
                problems.append(f"concept {c.get('concept')} headline is outside the safe vertical area")
            if box[0]<cover_rules.SAFE_LEFT or box[2]>cover_rules.SAFE_RIGHT:
                problems.append(f"concept {c.get('concept')} headline is outside the safe horizontal area")
        if min(c.get("contrast_white",0),c.get("contrast_accent",0))<cover_rules.CONTRAST_MIN:
            problems.append(f"concept {c.get('concept')} contrast {c.get('contrast_white')}:1 / {c.get('contrast_accent')}:1 below {cover_rules.CONTRAST_MIN}:1 against its plate")
    return problems


def apply(brief,out_dir,report):
    """Freeze exactly the brief-selected concept and its review provenance."""
    tr=brief["treatment"]
    sel=tr.get("selected_cover")
    if isinstance(sel,bool) or not isinstance(sel,int) or not 0<=sel<len(report):
        raise SystemExit("treatment.selected_cover must pick one of the rendered concepts")
    out_dir=Path(out_dir)
    src=out_dir/report[sel]["file"]
    dst=out_dir/"cover-selected.jpg"
    dst.write_bytes(src.read_bytes())
    selection={"brief":brief["id"],"selected":sel,"text":report[sel]["text"],
               "layout":report[sel]["layout"],"source":report[sel]["source"],
               "file":dst.name,"sha256":hashlib.sha256(dst.read_bytes()).hexdigest(),
               "archetype":tr.get("archetype"),"concepts":report}
    (out_dir/"selection.json").write_text(json.dumps(selection,indent=2)+"\n",encoding="utf-8")
    return selection


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief")
    parser.add_argument("--out","--shots",dest="out")
    parser.add_argument("--apply",action="store_true",help="write cover-selected.jpg + selection.json")
    args=parser.parse_args()
    brief=json.loads(Path(args.brief).read_text(encoding="utf-8"))
    if not isinstance(brief.get("treatment"),dict):
        raise SystemExit("brief has no treatment — design the cover concepts first (PLAYBOOK §8A)")
    out=Path(args.out) if args.out else ROOT/"covers"/brief["id"]
    made,report=make_concepts(brief,out)
    (out/"concepts.json").write_text(json.dumps({"brief":brief["id"],"concepts":report},indent=2)+"\n",encoding="utf-8")
    problems=audit(report,brief.get("id"))
    print(f"{brief['id']}: {len(made)} concepts -> {out}")
    for c in report:
        print(f"  cover-{c['concept']+1}.jpg  {c['layout']:<6} {c['text']:<24} contrast {c['contrast_white']}:1  {c['source']}")
    if problems:
        for problem in problems: print("  FAIL",problem)
    if args.apply:
        if problems: raise SystemExit("refusing to apply a failing cover set")
        selected=apply(brief,out,report)
        print(f"  applied: {selected['file']} ({selected['text']}, {selected['sha256'][:12]}) -> renders/<id>/cover.jpg, kit, YouTube thumbnail")
    return 1 if problems else 0

if __name__=="__main__":
    raise SystemExit(main())
