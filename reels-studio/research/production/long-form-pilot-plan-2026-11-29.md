# Long-form YouTube pilot plan — 2026-11-29

Owner decisions (2026-11-29): format = deep-dive expansion of validated Short topics,
with the tool **fully installed and tested before scripting**; length **8–12 min**;
cadence **1/week for a 4-video pilot**; a paired teaser Short **when it fits**.
Publish slot: Friday 18:15 ET (the proven best-time slot), Shorts cadence untouched.

## Can we install and fully test the tools? (the deciding question)

Yes — for the classes this channel actually covers, with a test-first gate (below).
This sandbox is small (2 cores, ~1 GB RAM; pip packages reset between sessions) and
heavy work runs in GitHub Actions, so "fully test" means install + run + capture +
measure in whichever environment fits, with the evidence filed either way.

| Class | Examples | Verdict |
|---|---|---|
| A. Fully testable | Browser/web tools and demos (Playwright capture stack), GitHub repos (CLI, Node/Python, web UIs), APIs with keys held as Actions secrets | ✅ Install, run end-to-end, record genuine capture |
| B. Partially testable | Freemium tools (test the free tier and say so on screen), tools needing a free signup, heavy local models (slow/small in this sandbox — route to Actions runners or use smaller variants) | ⚠️ Test what's reachable; limits are part of the script |
| C. Not testable here | Windows/NVIDIA-only desktop apps (RGB MoCap precedent), physical hardware we don't own, paid-only tools, anything needing the owner's personal accounts | ❌ No long video. Owner-assisted capture or skip — never simulate |

### Test-first gate (no exceptions, same spirit as the Shorts gates)
1. Official source only (repo/site), license checked and recorded.
2. Clean install in a throwaway workspace dir or an Actions runner.
3. One real end-to-end task from a fixed mini-brief — the actual workflow, not a tour.
4. Genuine screen capture into a capture pack (`captures/<id>/`) while it runs.
5. Measured: time, cost, limits, failures, output quality.
6. Every headline claim checked against observed behaviour.
7. GO / NO-GO note filed in `research/production/` **before** scripting.
Only observed behaviour may be scripted. A failed gate is a result, not a problem:
the topic dies and the next one is tested.

## Format
"Short = trailer, Long = the full test." Each long expands a topic the Shorts data
already signalled: full demo, steps, failure(s), honest verdict, chapters throughout.
Capture-led (real screen recording carries the video; house motion graphics
punctuate), house voice, strict word alignment per chapter, Anton captions.

## Pilot slate (from published-Short signals; each must pass the gate)
1. **Claude as an agent/builder** — consensus topic 2026-11-28 and again 2026-11-29.
   Test subject is our own real pipeline: fully testable (Class A).
2. **An AI tool that makes/edits video** — pick an open-source/free-tier tool in the
   class today's Sabrina Ramonov Short validated; Class A/B, gate decides which one.
3. **GitHub repo deep-dive** — the channel's backbone format; take the strongest
   repo-spotlight Short and go deep. GitHub = Class A by definition.
4. **One of today's fresh signals** — Open 3D Skills (a Claude skill: Class A) or
   Phosphor (Class A only if its touchscreen hardware isn't required; otherwise it
   stays a Short). Gate decides.

## Weekly rhythm (1 long/week; Shorts production unchanged)
| Day | Work |
|---|---|
| Mon | Pick from briefing data; run the test-first gate; write script from observations |
| Tue | Genuine captures (full task, including one failure) |
| Wed | House voice per chapter + strict alignment |
| Thu | 16:9 render (capture-led hybrid) + QA + CTR thumbnail + chapters |
| Fri | Publish 18:15 ET; teaser Short same day when a clean 30 s moment exists; pinned comment links both ways |

## Reuse vs build
Reuse as-is: topic engine + briefing, brief system, house voice + alignment gates,
capture discipline, QA/ship gates, best-time data, YouTube OAuth workflows.
Build once: (a) 16:9 render profile in the graphics engine; (b) long brief variant
(chapters, per-chapter alignment); (c) CTR thumbnail step (packaging ≠ Shorts'
frame-0 cover); (d) verify the `youtube.yml` upload path for regular videos +
scheduling (the direct workflow stays Shorts-only); (e) playlists per cluster +
end-screen wiring.

## Gates after 4 videos (scale / iterate / kill)
Scale to 2/week only if all hold: CTR ≥ ~4%, average % viewed ≥ ~40%,
production ≤ ~2 working days per video, Shorts cadence never slipped.
Otherwise iterate format once, or kill long-form and keep the learnings.

## Standing rules
No pure Short compilations (reused-content/monetization risk). No stretched Shorts —
structure is per-chapter with a payoff each. Claims must trace to the gate evidence.
Analytics reviewed at 48 h and 7 d like Shorts; small samples are directional.
