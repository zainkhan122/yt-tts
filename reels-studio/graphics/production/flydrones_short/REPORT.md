# A Fruit Fly Brain Pilots a Drone — FlyDrones — Execution Report

**Deliverable:** `/home/user/flydrones-demo.mp4`
1080×1920 · 30 fps · 875 frames · 29.20 s · −14.47 LUFS / −1.42 dBTP
sha256 `5813524ea775cc683b898256d9c071f33eef0d58705e9b3b4e5a8cd8686a6b24`
**Status: SCHEDULED by owner instruction — Mon 30 Nov 2026, 6:15 PM New York (2026-11-30T23:15:00Z).**
- YouTube (direct workflow only): ID `0tw1N45kfl4` — youtube.com/shorts/0tw1N45kfl4 — state `scheduled`, custom cover confirmed (submit run 46242846084).
- Buffer Facebook `6b0be2025d138ae0a84e7499` + Instagram `6b0be2056c638cc069a03c6e`: both `scheduled`, Buffer read-back verified due 2026-11-30T23:15:00.000Z (schedule run 46242576491, verify run 46242764139).
- Slot chosen by owner from house Buffer Insights evidence (snapshot 2026-11-28: YouTube best hour 18:00 ET, IG plateau 11:00–18:00, FB evening tied-best).
- Note: first Buffer dispatch (46241948312) failed the CI workspace-budget guard — tracked cover media pushed during local slimming had bloated the repo past 128MB/20MB budgets. Media was archived to release `archive-media-20261129` and untracked; guard now passes (tracked 88.4MB, source 16.0MB). Scheduled ≠ published; verify live posts after the slot.

## Voice & sync
- Approved house voice (Chatterbox workflow run 46238742914), QA match **0.9975**.
- Script: owner's 6 lines verbatim + house CTA (keyword **FLY**). Take was 33.58s at
  149 wpm; atempo 1.16× (pitch-preserving) brings it to ~171 wpm, inside the
  25–30s brief with the shared house outro. CTA timings rescaled mathematically.
- **Strict word-level alignment PASSED: 68/68 words** (faster-whisper small.en,
  thresholds untouched). Spoken form "Fly Drones" used for alignment (that is how
  the voice pronounces the brand); display form "FlyDrones" restored in captions.
- Every beat is keyed to measured timestamps: network ignites at "pilot" 1.32s,
  drone icon at "drone" 1.78s, eyes card at "visual input" 4.16s, brain card at
  "feeds" 5.28s, motor card at "converts" 7.76s, reaction chips at "movement"
  11.24s / "reacts" 11.86s / "controls" 13.58s, URL typed from "watch" 16.76s,
  payoff bands at "wiring" 20.68s / "controlling" 21.72s / "virtual" 22.32s.

## Genuine demo recordings (nothing fabricated)
Recorded live in Chromium from https://spikecalls.github.io/FlyDrones/ with real
interactions (event logs: captures/events*.json):
- Autoplay flight; gesture keys 1–6 (PALM climb, LEFT/RIGHT yaw, RUSH → giant-fiber
  escape, DROP); a real Brain-panel click-poke (ZAP PVLP L); CHAIR RUN.
- Swat game (?scene=game): after repeated SWAT IT swings the score changed to
  **dodged=1, GF lead 300 ms** (DOM-polled). The video shows the genuine
  "SWATTER INCOMING" approach plus the genuine RUSH giant-fiber escape reaction.
- Footage segments (demo.mp4 33–67s, swat2.mp4 88–91s) were frame-extracted at
  24 fps and composited at 1.0–1.2× playback. All footage cards carry a
  "REAL RECORDING · LIVE PAGE" label. Neural activity shown in footage is the
  app's own live Brain/Spikes panels — never drawn by us. The drawn network in
  the hook/payoff is illustration only and never presented as app output.

## Visual execution (Zipper benchmark)
1. Hook — drawn fruit fly (facet eyes, striped abdomen, flapping teardrop wings)
   over an individually animated neural network (52 nodes, travelling pulses,
   firing flashes); drone icon rises on "drone".
2. Meet — genuine full demo in a browser-chrome card; 850 neurons / 4,928 connections.
3. Pipeline — three genuine dashboard crops (Fly Eyes → Brain → descending-neuron
   motor panel) staged in on the spoken words, with signal pulses between cards.
4. Control — genuine gesture/swat/escape/steer montage with word-synced chips.
5. Live — browser card, URL typed on "watch", LIVE badge, honesty chips.
6. Payoff — split bands: drawn fly, animated network, genuine drone footage,
   with the three accuracy facts popping on their spoken words.
Karaoke captions (Anton) throughout; no scene kicker labels; shared house outro
(keyword FLY); purpose-made Frame-0 cover embedded and verified (MAE 1.31).

## Factual accuracy (on screen + here)
- Browser demo pilot = **MiniFly: 850-neuron synthetic stand-in** with real fly
  cell types (4,928 connections) — stated on screen in S2, S5 and S6.
- **MaleCNS ~166,000-neuron connectome** loads only via the separate local
  Python package — stated on screen; never claimed for the browser demo.
- The drone is **virtual** (browser simulation); no physical drone is controlled
  and no living fly is involved — stated on screen in S4/S6 and on the cover.
- The fly riding the 3D drone is the demo's mascot; the pilot is the simulated
  brain panel — stated on screen in S2.

## QA
Full PyAV decode 878/878 frames; loudness measured; body contact sheets inspected
scene-by-scene at three review rounds (fixed: staged-reveal float-epsilon bug;
fly scaled up; wings rebuilt after owner review — now teardrop polygons rooted
exactly on the thorax with a shoulder cap, arched span and pointed tips,
flapping from the root instead of floating rotated layers). Weak point,
honestly: S5's footage window is the calm takeoff phase (chosen for the clean
browser framing); the energetic reactions live in S4. No publishing performed.
