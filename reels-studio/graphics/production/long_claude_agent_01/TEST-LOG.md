# Long-Form Pilot #1 — Test-first gate log (GO)

**Subject:** Claude as an agent/builder, tested on our own real production pipeline.
**Test task (fixed mini-brief):** produce one publishable Hypeless Short end-to-end —
research, script, genuine capture, house voice, word-exact animation, QA, scheduling —
with a human owner approval gate before scheduling.
**Gate date:** 2026-11-29. **Verdict: GO** (Class A — fully testable; the pipeline is ours).

## Evidence (all measured, all on file)

| Claim used in the long script | Measured evidence | Source file |
|---|---|---|
| Final Short exists and passed decode | 1080×1920, 875 frames, 29.20 s, full decode passed | `/home/user/flydrones-demo.mp4` sha256 `5813524e…` |
| Loudness in delivery range | −14.47 LUFS / −1.42 dBTP | `flydrones/REPORT.md` |
| House voice QA | Chatterbox option-3, transcript match **0.9975** (run 46238742914) | `flydrones/timings.json` |
| Strict word alignment | **68/68 words**, faster-whisper small.en, thresholds untouched | `flydrones/alignment-body.json` |
| Raw take too slow → tempo fix | 33.58 s at ~149 wpm → atempo 1.16× ≈171 wpm, pitch preserved | `flydrones/REPORT.md` |
| MiniFly vs MaleCNS honesty split | Browser demo = MiniFly 850 neurons / 4,928 connections; ~166k-neuron MaleCNS only via Python package; virtual drone; flight controller + safety governor | Live page + repo (see External Sources); stated on screen S2/S5/S6 |
| Genuine capture | Chromium recordings of the live demo + swat game (dodged=1, GF lead 300 ms), event logs kept | `flydrones/captures/{demo,swat2}.mp4`, `events*.json` |
| Human rejection happened | First wing design rejected by owner (detached/awkward); rebuilt as thorax-rooted teardrop polygons; shipped version is the rebuild | `flydrones/REPORT.md` QA section |
| Scheduling broke, then fixed | First Buffer dispatch 46241948312 failed CI workspace-budget guard; media archived to Release, tracked 88.4 MB / source 16.0 MB; dry-run 46242417773 passed | Session record; `flydrones/REPORT.md` |
| Scheduled (≠ published) | YouTube `0tw1N45kfl4` for 2026-11-30T23:15:00Z, thumbnail confirmed; Buffer FB `6b0be202…` + IG `6b0be205…` read-back verified | Runs 46242576491 / 46242764139 / 46242846084 |
| Second data point | AI Director Short: voice match **1.0**, alignment **60/60**, 29.73 s, scheduled 2026-11-29T23:15Z, YouTube `OoJ1QfmVlLI` | `graphics/production/ai_director_short/timings.json`; tracker |

## Limits observed during the test (scripted in the verdict chapter)

- The agent could not judge visual taste (wing rejection was human-caught).
- Windows/NVIDIA-only software cannot be run in this sandbox (official samples only, never claimed as live tests).
- The sandbox resets between sessions; each job rebuilds its tools. Heavy work runs in GitHub Actions.
- Scheduled ≠ published: live posts must still be verified after the Nov 30 slot.

## Gate decision

GO for Pilot #1 as a capture-led 16:9 deep-dive built only from the evidence above.
No claim enters the script without a row in this table. Production stops for owner
review of the finished MP4 + thumbnail before any Release upload, queueing or scheduling.
