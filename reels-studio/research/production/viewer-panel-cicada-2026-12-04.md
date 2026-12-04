# Viewer panel: cicada

Video: `cicada.mp4` · 38.2 s · frames: panel-1-2.7s.jpg, panel-2-8.2s.jpg, panel-3-13.6s.jpg, panel-4-19.1s.jpg, panel-5-24.6s.jpg, panel-6-30.0s.jpg, panel-7-35.5s.jpg (+ extra-s04-16.0s.jpg sampled for scene 04)

Reviewer: open EVERY frame. Score as the persona, not as the producer.

Review date: 2026-12-04. All 7 panel frames + scene-04 sample + contact.jpg + frame.jpg +
cover.jpg + cover-sheet.jpg inspected in two batches (7 + 5 images). Frame order was verified
against `captions.srt`: the spoken timeline runs scene 01 → 02 → 03 → 04 → 05 → 06 → outro in
order (no scene repeats or jumps).

## Benchmark bars (decode 2026-10-18)
- first frame = the product/result (or face + one symbol), benefit legible muted
- giant captions from the first spoken word; never an empty or placeholder stage
- generated graphics carry the explanation; real product media appears as honestly labelled proof support, never generic filler
- one idea per scene; a visual change every 4-5 s; hook claim in sentence one
- honest catch in plain user-impact words; spoken CTA before the end
- motion: a visual change at least every 5 s; real media cropped or animated to the feature (no full static screenshot held over 1 s); each graphic names a tool-specific element; comparisons and charts use real data only

## Persona verdicts (fill in: PASS / SWIPE + one line why)
- **Cold scroller** (sees 100 Shorts a day, sound off, thumb ready — decides in 1-2 s): **PASS** — first frame is the hook question "Need a translator on every call?" over a live call window with a giant caption; benefit reads with sound off.
- **Niche dev/gamer** (the target viewer; allergic to hype, wants proof it works): **PASS** — the schematic call window names the real mechanism (system audio, bot not invited, hold-one-key answer) and scene 02 carries a `SCHEMATIC` tag instead of pretending to be a product recording.
- **Curious outsider** (not technical; needs the benefit in plain words instantly): **PASS** — "Cicada interprets you live." + 3-step subtitle rail in plain language.
- **Saver/searcher** (saves and searches later; judges save-worthiness and the title): **PASS** — concrete how-it-works (detect → write → follow along; hold key → they hear you) and the title names the category ("live interpreter for calls").
- **Skeptic** (assumes AI slop until shown the real product working): **PASS** — no fake screenshots (graphics are labelled schematics), and scene 06 states the limits plainly: written notes and Windows/Linux/Intel Macs need an AI service key — verified against the repo README (free without a key: subtitles, translation, interpreting).

## Scene-by-scene media check
- [x] every scene has a justified animated graphic (no empty stages) — contact.jpg shows all 7 scenes filled: call window, system-audio panel, 3-step rail, hold-key checklist, notes flow, free/key comparison, CTA card.
- [x] the promised proof moment is visible and any source media is honestly labelled — scene 02 window tagged `SCHEMATIC`; waveform/subtitle demo is generated graphics, not passed off as a real recording.
- [x] first frame sells the benefit muted, in the first 3 s — frame.jpg at ~0 s: hook question + "client call / speaker the client / bot not invited" + caption.
- [x] one-sentence takeaway a first-time viewer would repeat: **"Cicada listens to your call's system audio and puts live translated subtitles on screen — no bot joins the meeting — then writes your notes after."**

Notes (honest, non-blocking):
- Scene 05 at 19.1 s catches the first beat ("Call ends") with the summary/to-dos line still animating in — the lower half fills seconds later (contact tile shows "Call ends → Notes written").
- Scene 03 step labels are mid-grey on light paper — readable at size but the lowest-contrast text in the set; layout gate measured it clear of the caption band.
- Scene 06 is sampled twice (24.6 s reveal, 30.0 s full) because it carries the catch; both states are clean.

## Cover (judge cold, as it would appear in a stranger's feed)
- [x] cover concepts rendered by tools/cover_lab.py and opened (sheet.jpg) — 3 concepts: LIVE INTERPRETER FOR CALLS / SPEAK, AND BE HEARD / NOTES THAT JUMP BACK.
- [x] winning concept readable muted at feed size (<= 4 words, real media): "LIVE INTERPRETER FOR CALLS" — 4 words, white 19.87 / accent 14.07 contrast, product window + waveform visible.
- [x] selected_cover in the brief matches the winning concept — `cover-selection.json` `selected: 0`, sha `8dba2e2d9569…` = applied `cover.jpg`.
- [x] Would YOU tap this cover between two strangers' videos? why: **Yes** — a live call with an actual translated line ("Can you send the price list?") plus "no bot in the meeting" answers the two objections before the tap.

## Panel verdict (fail = back to production, no queueing)

**PASS** — all persona verdicts, all media checks, cover checks, and the machine gates
(render QA 10/10, `short_qa.py video` PASS, wpm 189.8, whisper char match 99.2%) are green.
Ready for owner review; nothing queued or published.

## Machine-readable verdict (read by tools/ship.py)

Video: `cicada.mp4` · 38.20 s · 1080x1920 · 30 fps
Video sha256: 65259569d460fd6f2fbc9a9eec98e93252b097bd98128e06bd2e480b6f6cd638
Release asset: `renders-2026-12-04-cicada-r2` / `cicada.mp4` (13,566,040 B)

The panel verdict above is the reviewer's: PASS, from the cold-viewer personas and the
scene-by-scene media check. The exact bytes reviewed are the bytes pinned by the release
asset digest above, so this panel cannot be reused for a different render.

Panel result: PASS
