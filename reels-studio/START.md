# Start Here — Every Short

**IMPORTANT — REQUIRED starting point for every new Short.** Read this before topic discovery or production. See [`DOCS-INDEX.md`](DOCS-INDEX.md) for the authority/importance map of the remaining Markdown files. Keep the existing Hypeless house pipeline and tools; do not create a disconnected workflow or rewrite the pipeline.

## Non-negotiable house identity (read before making assets)

- Use the approved house voice and existing house outro from the current channel config/pipeline. **Do not audition, invent, or substitute a voice or outro** unless the owner explicitly asks for a change.
- Read [`COVER-RULES.md`](COVER-RULES.md) before making cover concepts. Use the existing cover pipeline and authentic captured/design media; do not make a generic AI-art cover or bypass Cover Lab. Headlines must be short, bold, truthful, curiosity-driven/clickbaited, and **must not name the tool/product** unless the owner explicitly requests it. Product identity is secondary context, never the cover hook.
- Preserve an approved cover concept when the owner says it is okay; make only the requested changes. Do not discard or silently replace a chosen concept. Record the exact selected concept and revised headline before applying it.
- Frame 0 must match the approved cover under the existing frame-zero gate. The cover is a designed asset, not a frozen subtitle or a tool-name card.

## Date and “today”

- Interpret “today” using the current conversation/system date, not a stale training date, old handoff, or prior session.
- When asked for topics for today, start topic discovery. Do not lead with a date disclaimer or announce a date unless it is relevant.
- If date context is genuinely ambiguous, verify it before giving date-sensitive results; never guess or invent a date.

## Required sequence — tools for each step

### 1. Find and present topic options

**House tools:** `tools/get_topics.py` (preferred daily scan-and-sheet entry point); `tools/sources.py` (source registry and scan); `tools/todays_topics.py` (daily sheet); `tools/topic_briefing.py` (platform-organized scripts/descriptions); `tools/topics_covered.py` (duplicate/previously-covered filter). Use `tools/recent_social_scan.py` only when its verified scan workflow is the appropriate input. Check source status with `tools/sources.py list` and coverage in the generated sheet; do not claim a platform was checked if it was not.

**Source policy:** topic discovery must be from Instagram, TikTok, and YouTube social/video sources—not news. The registry may contain RSS or other non-social sources; exclude those from recommendations for this request. If a platform cannot be accessed, say so plainly and show which platforms did work. Do not fabricate source posts, publication ages, or engagement scores. Link the source item/profile or post whenever available.

**Present every option in this exact user-given format** (one row/block per candidate):

- **Topic**
- **Source**
- **Age+ score**
- **Script/Description**
- **Our angle**

Do not replace this with another format or ask the user to repeat it. Preserve the supplied field names. Fill “Age+ score” from available source/timing/performance evidence; label missing data as unavailable rather than estimating it. Use `tools/topic_briefing.py` to retrieve the source script/description where applicable; preserve its distinction between a full transcript and caption-only metadata, especially for Instagram. “Our angle” is editorial and must be clearly a proposed angle, not a source fact.

### 2. Wait for the human to choose

Do not research a full topic, draft a script, make a plan, or start production before the human selects one of the presented options. Record the choice through the current house workflow; do not silently substitute another topic.

### 3. Research the selected topic and verify facts

**House tools:** `tools/capture.py` / `reels.py capture` for real source/repository capture packs; `tools/social_scan.py`, `tools/channel_study.py`, `tools/reference_analyzer.py`, and `tools/sources.py` for source and reference evidence as relevant; `tools/source_scan_report.py` for source-scan reporting. Use `tools/search_probe.py` only as an additional discovery/research aid, not as a substitute for checking primary evidence.

Check claims against reliable, preferably primary/authoritative sources. Keep source URLs and evidence with the plan/brief. Separate confirmed facts from documented-only claims and unverified statements; omit unsupported claims. Report actual tool/access failures as blockers, not as completed research.

### 4. Create the brief, script, and visual direction

**House tools:** `tools/video_plan.py` for the topic-specific plan; `tools/brief_from_plan.py` to construct the brief from the plan; `tools/brief_lint.py`, `tools/creative_check.py`, `tools/brief_identity.py`, and `tools/seo_generate.py --check` for the applicable brief/copy checks. Use `tools/motion/build_plan_kit.py` and the house graphics/layout tools (including `tools/graphics_layout_gate.py`, `tools/graphics_preview.py`, and `tools/graphics_tests.py`) to validate the visual plan when applicable. Do not hand-roll a disconnected render workflow.

The brief must include hook, narration, factual/source notes, target format/duration, and topic-specific visual direction. The visual direction is a **narration-led motion system**: purposeful chart builds only when supported by real data; clear visual hierarchy; transitions tied to narration; and animation of the actual objects, process, and output. Every Short has its own visual identity. No generic template or decorative animation by default. Charts/metrics require real cited data; no fabricated demos or visual claims. Resolve lint/creative/visual blockers before rendering.

### 5. Build visuals, voice, music, captions, and sound

**House tools:** use the existing pipeline/orchestrator (`tools/pipeline.py` and its `voice`/`assets` stages) and the render system (`reels.py make`); for voice/audio evidence and alignment use `tools/tts_roundtrip.py`, `tools/voice_study.py`, `tools/align_words.py`, and `tools/audio_analyze.py` as the current pipeline requires. Use the actual graphics/template and capture tools named by the validated plan. Generate voice, music, captions, and sound effects, then verify the produced files and synchronization.

**Approved house voice and local/cloud split:** Kokoro is the approved house voice for local production, using the existing local HyperFrames Kokoro CLI. Chatterbox is used **only when a cloud render is being done**; it is not an alternative for local rendering. Do not audition, invent, or substitute voices. For a local render, create per-scene voice clips using the house HyperFrames Kokoro CLI with `python3 tools/local_kokoro_pack.py briefs/<id>.json`, then render locally with `python3 reels.py make --receipt <receipt> briefs/<id>.json`. The helper records Kokoro as the local voice engine and uses the brief's per-scene `vo/` files; it avoids loading Chatterbox in the local process. The first Kokoro CLI use may download its optional model through the existing HyperFrames TTS path. Cloud CI continues to use Chatterbox and its cloud setup. If Kokoro or its runtime still fails after the prescribed restore, report the actual failure rather than switching to an unapproved voice source.

Never claim an asset or tool ran unless it did. Never replace a real asset with a mockup or pretend output. A missing tool or dependency after a session reset is **not by itself a blocker**: first run the existing one-click restore, `bash ~/yt-tts/reels-studio/bootstrap.sh`. It restores the workspace/toolchain and runs `reels.py doctor`. Then retry the needed task tool and verify the actual result. Only report **BLOCKED** if the restore/doctor or the required tool still fails; state the observed failure accurately. Do not invent an extra manual installation workflow.

### 6. Render and inspect

**House tools:** `tools/production_gate.py` for the fail-closed production receipt; `tools/preflight.py` before dispatch; `tools/pipeline.py` render stage or `reels.py make` for the actual render; `tools/short_qa.py plan` before rendering and `tools/short_qa.py video` after rendering; `tools/viewer_panel.py`, `tools/frame_critique.py`, and `tools/video_critique.py` for review artifacts where applicable; `ffprobe`/the house QA checks for technical media properties.

Verify that the actual MP4 exists and plays, duration/format meet the brief, audio is genuinely generated and synchronized, and captions and sound are present. Inspect preview frames across the whole timeline. Explicitly compare visual content to the narration and flag blank, repeated, generic, or unrelated scenes. Technical QA does **not** establish factual accuracy or cinema quality. Do not call the Short finished just because an automated gate passed.

### 7. Generate and select the cover

**House tools:** `tools/cover_lab.py` to generate the cover concepts from real captured media; `tools/cover_store.py verify <id>` to verify the selected pack/hash; use the house cover workflow/system of record to persist the human's selection. Follow any required capture-pack handoff for cloud rendering.

Present the generated options and wait for the human to choose. Record that choice in the brief's `treatment.selected_cover`, then run the cover tool's `--apply` path and verify the output and selection metadata agree. Do not manually patch metadata or imply another concept was applied. Do not create a made-up cover or use an unverified frame grab as a substitute for the cover system.

### 8. Prepare SEO materials

**House tools:** `tools/seo_generate.py <brief> --write --check` to generate and validate SEO blocks; `tools/seo_pack.py <brief>` for the SEO rulebook check; `tools/brand_kit.py` / the house kit packaging stage for final assets as applicable.

Prepare title, description, keywords, and post text from the selected topic and supported claims. Check each required platform block. Do not imply that content has been uploaded, scheduled, or published.

### 9. Present for human review; do not publish

**House tools:** use `tools/viewer_panel.py` / the house review viewer to inspect the actual MP4. After enqueueing, run `python3 tools/preflight.py <id> --phase full` before approval/dispatch; it aggregates the pinned-kit voice/QA, ship, cover, and outro gates. Fix every BLOCK locally and rerun once; only report a blocker if the required tool or permission is genuinely unavailable.

Show the finished Short, selected cover, SEO materials, and concise QA/fact-check results. Acceptance remains **pending** until the human approves cinema quality. Do not upload, publish, or schedule without the user's explicit approval; uploads remain disabled unless the user explicitly changes that constraint.

## Session-reset recovery

The existing one-click restore is `~/yt-tts/reels-studio/bootstrap.sh`. After a session reset or when expected dependencies are absent, run `bash ~/yt-tts/reels-studio/bootstrap.sh` before concluding that a workflow is blocked. It restores the toolchain and runs `reels.py doctor`. Verify tool health after restore; do not label an expected session-reset dependency as a blocker before using this script.

## Stop, report, preserve trust

- Keep status updates aligned to these nine stages: current step, completed evidence, next human gate, and blockers.
- Human gates: topic choice, cover choice, and final cinema approval. Do not proceed past a required gate without the human's decision.
- Do not add deadlines or time targets the human did not set. Never claim a completion time as fact.
- Do not silently change scope or replace the chosen topic. Resolve implementation, compatibility, and workflow failures autonomously when scope is unchanged; ask only for a human decision or authorization that has not already been given.
- Keep source verification, technical QA, visual inspection, cover verification, and cinema approval distinct. Report each accurately.
- At completion, state what was actually produced, where it is, which checks passed/failed, and whether human approval is pending. Never imply acceptance or publication before that is true.
