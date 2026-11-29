# Long-Form Pilot #1 — Owner Review Pack

**Video:** `long-claude-agent-01.mp4` — 1920×1080, 30 fps, 8:18 (498.07 s), H.264 + AAC 48 kHz
**Loudness:** −14.6 LUFS integrated, −1.3 dB peak (house delivery range; FlyDrones Short was −14.47)
**SHA-256:** `63cd8c090fcec47f42deb9b7001e1b645b0a88634cbb53f68d06502cdb89922e`
**Status: OWNER REVIEW. Not uploaded, not queued, not scheduled. No Release created.**

## What it is
"I Let an AI Agent Make a YouTube Short — Full Honest Test." The Claude-as-agent
deep-dive (Pilot slate #1): our own FlyDrones production is the fully-tested subject.
Capture-led 16:9: genuine 1600×900 live-demo recordings carry chapters 3 and 5;
the finished Shorts play in cards; measured results appear as house stat cards.
Every claim traces to `TEST-LOG.md` in the production folder.

## Gates (all measured, none weakened)
- Test-first gate: GO log filed before scripting (evidence table, FlyDrones + AI Director).
- House voice: 9 per-chapter Chatterbox option-3 handoffs, transcript match 0.983–1.000 each.
- Pace: atempo 0.92 pitch-preserved (disclosed; FlyDrones precedent) → 8:18 total.
- Strict alignment: faster-whisper per chapter, method `whisper-word`, 0.931–0.988.
  Two chapters initially failed (0.894 / 0.858); script spoken-forms were fixed and
  those chapters re-voiced. Thresholds were never lowered; no fallback timings shipped.
- Render QA: full decode clean; 1920×1080 16:9; duration in 180–1800 s window;
  chapter starts in the brief match the render (generated from the same timings).
- Thumbnail: house tool, all checks pass; 250 px preview visually inspected
  ("AI AGENT / FULL TEST" + genuine demo frame). Owner thumbnail review still pending.

## Known weak points (honest)
- One stat card overflow was caught on frame inspection and re-rendered (chapter 4).
- A few captions fall back to alignment tokens (lowercase, no punctuation) where
  digit tokenization splits display numbers; numbers themselves render correctly.
- The hook chapter plays the Short inside a card; its own burned captions sit under ours.
- Narration is synthetic (disclosed in the description); no live human audio review
  was possible in this environment — sync was verified on extracted frames.

## Deliverables in this folder
- `long-claude-agent-01.mp4` (review master; segments kept for chapter fixes)
- `long-claude-agent-01-manifest.json`, `long-claude-agent-01-thumbnail.jpg`,
  `long-claude-agent-01-thumbnail-report.json`, `thumbnail/thumbnail-250.jpg`
- `contact-sheet.jpg`, `qa-frames/` (frames pulled from the final file)
- Brief: `reels-studio/briefs/long/long-claude-agent-01.json` (SEO-validated)

## Next step (needs your word)
Approve / request changes. On approval only: upload the 4 artifacts to a GitHub
Release, `queue_ctl.py enqueue` (held), thumbnail review pin, then schedule for the
Friday 18:15 ET pilot slot. Teaser Short only if a clean 30 s moment is cut from
the verdict chapter — not planned unless you want it.
