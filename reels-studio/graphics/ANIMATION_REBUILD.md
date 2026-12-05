# AnyModelBot workflow animation rebuild

## Scope and guardrails

Keep the existing Hypeless graphics renderer, narration timing, and delivery pipeline. Do not replace the pipeline with a standalone animation app. Every frame must be a pure function of absolute scene time so offline rendering is deterministic and seeking never accumulates transform drift. Keep the camera locked on workflow scenes; motion belongs to the process objects, state changes, connector flow, and resolved outputs.

## Repository/tool review (GitHub sources only)

- **Motion Canvas** — MIT, open-source TypeScript vector-animation framework with generator-driven sequencing and a realtime editor. Useful reference for sequencing/voice timing, but do not migrate the house renderer to it: migration would create a disconnected pipeline. https://github.com/motion-canvas/motion-canvas
- **GSAP** — available in the existing house stage and described upstream as free, including plugins; its Standard No-Charge license is not MIT/OSI open source. Use only the already-vendored copy and its existing easing support; do not add/rehost a new copy or make it a build dependency. https://github.com/greensock/GSAP
- **Playwright** — use the renderer's existing browser-based scene/layout checks for deterministic frame capture. Do not add a new remote service. https://github.com/microsoft/playwright
- **pixelmatch** — MIT pixel-level image comparison is a suitable small local helper if the current QA cannot measure temporal jitter/scene motion. https://github.com/mapbox/pixelmatch

No external design assets or paid tools are in scope. No pipeline replacement.

## Animation model

Each workflow beat is a small state machine with a fixed composition and named semantic stages: `input → processing → review/decision → output`. Stage boundaries are timed against scene-local narration cues, not generic entrance effects. Each stage has explicit start/end seconds and easing. Its frame state is computed as `state = f(sceneTime)`; never read the previous frame's transforms.

Each scene owns a single SVG `world` coordinate system. Objects, their connector paths, and moving flow tokens are descendants of that same world. A connector endpoint is derived from an object's declared anchor (not copied as an unrelated magic coordinate). If an object moves, either its connector shares the same parent transform or its endpoint is recalculated from the object's anchor. No independent scene/camera transform is permitted on `agent_*` beats.

Motion is purposeful and bounded:

- input artifacts enter along a short eased path and settle on a fixed anchor;
- process progress advances visibly through 2–4 distinct operations (transfer, parse/build, review/approval, commit/output), each with its own visual state;
- connectors reveal from source to target and flow markers are clipped to the currently revealed portion;
- the output resolves into a clearly different artifact, then holds long enough to read;
- micro-motion (glow, stroke, waveform, progress) is supplementary and never substitutes for the major state changes;
- no full-frame drift, unrelated parallax, per-frame noise jumps, or oscillating object placement.

Each archetype gets its own storyboard and geometry. No universal builder that changes only colors/labels. Each plan lists inputs, operations, output, anchor names, stage timings, and forbidden overlaps.

## Required per-archetype storyboards

- **Team / overnight work:** computer/workspace wakes → task card enters → worker agents take distinct subtasks → joined, visibly completed deliverable.
- **Setup:** platform choices converge to one installed local runtime → authenticated connection → ready state. No floating endpoints.
- **Slides:** document pages enter → pages are parsed/chunked → slide frames are assembled sequentially → editable deck output appears; input and output remain distinct.
- **Approval:** proposed action reaches a visible gate → pause/pending review → human approval signal → action proceeds to its destination. Denial/hold must not look like success.
- **Memory:** shared profile is written once → separate memory stores receive scoped copies → retrieval shows isolation (no cross-links between bot memories).
- **Telegram:** chat request leaves the phone/chat node → computer performs a visibly progressing task → result returns to the same chat endpoint.
- **Cost:** several model-call tokens accumulate into a per-use meter → no subscription block → local computer availability shown separately. No invented numerical prices.

## Frame-level acceptance checks

1. **Determinism:** render timestamps in ascending, descending, and shuffled order; identical timestamp must produce the same frame hash.
2. **No camera jerk:** compare stationary background/plate regions across adjacent frames; fixed regions must remain pixel-stable apart from grain-free static texture.
3. **Connector attachment:** at sampled times, connector endpoints must remain within a small geometric tolerance of declared object anchors. Flow particles must stay on the path and inside its visible/revealed portion.
4. **Non-collision:** test object bounding boxes against an archetype-specific collision/overlap allowlist; captions, brand, and HUD zones are excluded from workflow art bounds.
5. **Narrative motion:** capture at each cue and at regular intervals; each required stage must visibly change, every scene must resolve its output, and no long hold may exceed the motion-gap budget.
6. **Human review:** inspect the actual encoded MP4 at representative frames and watch it at speed. Passing geometry, layout, or encoder checks alone is not creative approval.
7. **Delivery:** retain H.264/AAC, 30 fps vertical format, target ≤15 MB; verify duration, audio, captions, and QA before opening the actual MP4. Never publish without permission.

## Current implementation status (2026-11-06)

The house engine now has a shared adaptive-sizing pass: short labels and values in house props and flow nodes grow toward a bounded fill target, long labels shrink to their containers, and spoken caption windows size from the visible words rather than a fixed one-size setting. The workflow graph's default 2–3 node portrait layout also uses larger cards/type and a cropped viewBox to use more of the visual band. The slides-mode marker path now sets its per-time opacity before marker evaluation, removing seek-order-dependent marker positions. These are shared-engine changes, not proof that every archetype is finished; run the archetype layout gallery/overflow review and tune outliers before production.

The default Hypeless house engine now has a new general-purpose `workflow_graph` archetype, registered in the beat linter and all tool-category visual-language allowlists. Its payload supplies 2–8 semantic nodes, connector edges, and ordered input/process/decision/output stages. It uses a portrait-first stacked layout (or two-column graph for larger node counts), purpose-specific generic glyphs (document, output/deck, agent, gate, app/screen, chat, database, chart, generic process), progressive edge drawing, flow markers constrained to actual SVG paths, bounded eased node entrances, live connector-endpoint recalculation from object bounds, active-stage highlighting/progress, and explicit stage labels. The camera/background stay locked for this archetype. It is designed to explain arbitrary tool workflows without pretending to show a real UI.

`graphics/production/vector_motion.py` also has normalized anchor geometry for its declarative review-render route, curve/path-bound moving flow markers, a progress-meter primitive, and an input/process/output stage contract. `pos` for vector entities is now explicitly a center coordinate. Tests cover anchor following, path endpoint stability, progress fills, and same-time determinism.

A system-generated AnyModelBot document-to-slides sample is captured by the existing `graphics_preview.py` house tool. Its beat-plan lint passes and eight frames were inspected. The vertical composition and document-to-deck distinction are working; labels, active stage, and movement continue to need visual iteration. No delivery MP4 has been rerendered or approved from this new graph system. `short_qa.py` on the previous MP4 still blocks speech pace/hook length and motion coverage; that prior file is not evidence of this new archetype's quality.

Checks run after the system changes: JS/Python syntax checks pass; `graphics_tests.py` passes 56 with 1 browser-overflow test skipped because `playwright.sync_api` is unavailable; 47 focused planner/renderer/house-vocabulary tests pass; the active AnyModelBot brief's layout gate passes. The generic engine sample passes the normal house preview/lint and frame capture. The manual generic preview is not a delivery render and is not human approval.

Remaining before any Short is called sufficient: extend the standard scene plan to use `workflow_graph` for each relevant workflow, add the per-scene storyboard and beat-timed stage choreography, improve the house QA to quantitatively test random-access determinism, connector endpoint continuity, per-scene motion coverage and empty holds, then rerender/inspect the actual MP4 and run short QA. The old shared `agent_workflow` builder is not deleted until the replacement has passed those checks across different tool categories.
