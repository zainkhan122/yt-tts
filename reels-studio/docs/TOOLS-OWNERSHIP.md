# Tools directory ownership and task inventory

Generated/audited 2026-11-06. Scope is every regular file under `tools/` (187 Python modules and 14 support files; cache artifacts excluded). Each Python module has a module-level purpose statement; these are the declared one-task boundary. This inventory is intended to expose responsibility overlap, not to imply that similar identifiers alone are duplicate tasks.

## Canonical ownership by concern

| Concern | Canonical owner | Related files and their bounded roles |
|---|---|---|
| Cover policy / new production rendering | `tools/cover_rules.py` (policy), `tools/cover_make.py` (composition), `tools/cover_lab.py` (orchestration/selection) | `cover_validate.py` validation facade; `cover_store.py` artifact transport/integrity; `cover_compose_approved_style.py` isolated legacy backlog only. |
| Plan authoring validation | `tools/video_plan.py` | `brief_from_plan.py` maps a validated plan to a brief; `brief_lint.py` validates the resulting brief. |
| Brief identity | `tools/brief_identity.py` | Callers import it; no parallel identity definition should be added. |
| Source registry | `tools/sources.py` | `recent_social_scan.py`, `todays_topics.py`, and individual probes collect/score evidence; they do not own registry membership. |
| Capture artifact persistence | `tools/capture_store.py` | `capture.py`/capture adapters acquire and curate; `capture_resync.py` reconciles manifests. |
| Publication queue state | `tools/ship.py` | Posting/YouTube modules execute their respective delivery workflows; no parallel queue-state authority. |
| House outro policy | `tools/house_outro_gate.py` | `append_house_outro.py` performs media operation; `certify_house_outro.py` records review evidence. |
| Dedicated-cover production gate | `tools/dedicated_cover_gate.py` | `certify_dedicated_cover.py` creates evidence; frame insertion and upload remain separate transport/application tasks. |

## Full file inventory

### `tools/`

| File | Declared single task |
|---|---|
| `tools/ai_business_action_voice.py` | Request and verify the house-voice review handoff for ai-business-action-01. |
| `tools/align_words.py` | Align spoken audio to words, so captions and beats land on the actual voice. |
| `tools/append_house_outro.py` | Append the reusable narrated house end card to a finished portrait edit. |
| `tools/audio_analyze.py` | Audio delivery analysis: extract voice-delivery metrics from a video. |
| `tools/brand_kit.py` | Hypeless brand kit: logo, profile pictures, banners and copy-paste profile text. |
| `tools/brief_from_plan.py` | Generate briefs/<id>.json from videos/<id>/plan.json. The plan is the brain; this only maps it. |
| `tools/brief_identity.py` | The one definition of a brief's identity. |
| `tools/brief_lint.py` | Brief lint — catch the mistake classes that cost a cloud render run. |
| `tools/browser_setup.py` | One-time, no-root setup of headless Chromium for the local layout audit (lesson 16). |
| `tools/capture.py` | Capture kit: turn a tool's site / GitHub repo into a curated, credited asset pack for a video. |
| `tools/capture_batch_oct10.py` | Own-source browser captures for the 2026-10-10 batch. No logins/credentials. |
| `tools/capture_pw.py` | Capture a product page with Playwright when the HyperFrames CLI is unavailable. |
| `tools/capture_resync.py` | Sync captures/<id>/manifest.json 'files' map against what's actually on disk. |
| `tools/capture_store.py` | Capture packs live in ONE GitHub Release ("capture-packs"), not in git (images/clips are MBs each). |
| `tools/certify_dedicated_cover.py` | Measure the cover against decoded video frame zero and bind design provenance. |
| `tools/certify_house_outro.py` | Create a hash-bound outro review receipt AFTER inspecting the finished MP4. |
| `tools/channel_decode.py` | Channel decode: pull apart how high-traffic short-form channels actually win — |
| `tools/channel_study.py` | Channel study: deep analysis of competitor accounts (TikTok / YouTube Shorts), 20-30 videos each. |
| `tools/claude_motion_voice.py` | Request and verify the house-voice review handoff for claude-motion-rebuild. |
| `tools/clip_trim.py` | Trim a capture clip to its longest clean (non-blank) window, using the gate's own measurement. |
| `tools/cover_compose_approved_style.py` | LEGACY backlog-only compositor for already-authored approved-cover proposals. |
| `tools/cover_lab.py` | Cover workflow orchestration: review set audit and selected-cover freeze. |
| `tools/cover_make.py` | Canonical compositor for new production cover concepts. |
| `tools/cover_rules.py` | Single source of truth for the cover contract; see COVER-RULES.md. |
| `tools/cover_store.py` | Reviewed cover packs live in the same GitHub Release as capture packs, not in git. |
| `tools/cover_validate.py` | CLI compatibility wrapper; cover policy and image checks live in cover_rules.py. |
| `tools/creative_check.py` | Creative variety check: is the channel falling back into one template? |
| `tools/date_context.py` | Print the live date context for a work session. |
| `tools/dedicated_cover_gate.py` | Fail-closed evidence of a purpose-made cover embedded in the exact Short. |
| `tools/demo_whistle_oct10.py` | Record the actual on-device Whistle sandbox using OUR approved narration file. |
| `tools/draft_voice.py` | Generate a REVIEW-ONLY approved-voice handoff with strict transcription gates. |
| `tools/envelope.py` | Amplitude envelope of an audio file, for animated waveforms in split scenes. |
| `tools/ext_sample.py` | Download + frame-sample third-party reels for the frame-critique external mode. |
| `tools/ext_sample_dir.py` | Sample local mp4s into C:/ ext frames.json for frame_critique --external. |
| `tools/feature_card.py` | Media fallback: a scene whose tool has no usable media gets a generated feature card. |
| `tools/fetch_worldbank.py` | Fetch a World Bank indicator for several countries and print (1) a data block you can paste |
| `tools/four_voice_handoff.py` | Request and verify house-voice review handoffs for the four named review drafts. |
| `tools/frame_critique.py` | Frame critique — independent VLM review of a rendered short, via NVIDIA NIM free endpoints. |
| `tools/get_topics.py` | Get topics: one command for "what should we make a short about today?". |
| `tools/gh_actions.py` | GitHub Actions helper for reels-studio (token via lib/secrets.gh_token(); never printed). |
| `tools/gh_secret.py` | GitHub Actions secrets: list them, and install one from the local vault or the environment. |
| `tools/graphics_layout_gate.py` | Local layout gate for a GRAPHICS short — the tier's own gates, before any cloud dispatch. |
| `tools/graphics_preview.py` | Verification harness for the house visual system. |
| `tools/graphics_tests.py` | Run the graphics test suite without pytest: import every test_* module and call its test_ functions. |
| `tools/handle_check.py` | Check social handle availability without logging in. |
| `tools/hook_panel.py` | Hook panel: author Shorts hooks against the 21 calibrated formulas, scored before scripting. |
| `tools/house_gate.py` | house_gate — prove the house layer is actually on screen, for any template. |
| `tools/house_outro_gate.py` | Fail-closed house-outro evidence gate for managed Short publishing. |
| `tools/house_voice.py` | The one definition of an audited house voice. |
| `tools/housekeeping.py` | Workspace housekeeping: keep local workspace footprint under control. |
| `tools/idea_feed.py` | Idea feed: "don't reinvent the wheel". Scan the watchlist channels' latest posts, extract the tools/repos they |
| `tools/layout_audit.py` | Layout audit: measure the REAL spotlight DOM in Chromium and fail on collisions. |
| `tools/local_kokoro_pack.py` | Create per-scene local Kokoro voice files for a brief with the bundled HyperFrames TTS CLI. |
| `tools/local_preview_render.py` | Render a graphics brief end to end on a laptop-class box: piper narration + the normal |
| `tools/long_assemble.py` | Assemble per-chapter house voice + strict faster-whisper alignment into one |
| `tools/long_pack.py` | Mux + QA + manifest for a long-form pilot render. Fail-closed: any failed |
| `tools/long_render.py` | Capture-led 16:9 long-form renderer (Pilot #1). |
| `tools/make_shorts.py` | One command for a batch of Shorts: plan -> build -> gate -> render -> review -> queue -> Buffer. |
| `tools/mark_legacy.py` | Mark briefs whose video already went out as LEGACY (config/legacy-briefs.json). |
| `tools/need_miner.py` | Need mining: find unmet viewer questions in reference-channel comments. |
| `tools/one_go_review.py` | One-command setup + approved cloud voice + local review assembly, never publishing. |
| `tools/package_lint.py` | Package pairing lint: the YouTube title and the cover text are ONE click surface. |
| `tools/pipeline.py` | Unified pipeline orchestrator: wires all tools into one logical flow. |
| `tools/pipeline_map.py` | Generate docs/pipeline-stages.html from the code: stages, the tools each stage runs, preflight checks and the gates. |
| `tools/preflight.py` | One local preflight for a brief, run before any cloud dispatch or Buffer action. |
| `tools/private_render_handoff.py` | Restore a temporary encrypted draft pack inside a production runner, not a public release. |
| `tools/production_gate.py` | Fail-closed pre-render contract for DISCOVER → SELECT → RESEARCH → SCRIPT → VOICE → ASSETS. |
| `tools/publish_release.py` | Publish finished videos to a GitHub Release (permanent storage outside git history and the workspace). |
| `tools/publish_short.py` | One command to take a finished Short to every platform: Buffer + native YouTube. |
| `tools/publish_verified_batch.py` | Validate a complete cloud batch, publish it as one GitHub Release, then remove staging artifacts. |
| `tools/receipt_build.py` | Build the production receipt for one or more briefs from the briefs themselves. |
| `tools/recent_social_scan.py` | Read-only social scan with publication provenance. Never writes legacy posts.csv. |
| `tools/ref_crop.py` | Isolate the video viewport inside a phone-player screenshot. |
| `tools/ref_measure.py` | Measure a reference short's visual system from frames, in numbers, not adjectives. |
| `tools/reference_analyzer.py` | Reference video analyzer: extract lessons from a reference channel's video. |
| `tools/reference_teardown.py` | Reference teardown — after a topic is approved, dissect the SOURCE short before we make our own. |
| `tools/render_ai_business_action.py` | Original narration-synchronized visual stories for fourteen solo business ideas. |
| `tools/render_ai_business_realistic.py` | Original narration-synchronized visual stories for fourteen solo business ideas. |
| `tools/render_attempts.py` | Persistent idempotency guard for full renders and scene repairs. |
| `tools/render_claude_effects.py` | Render the approved ContentSkills short with house-voice-aligned animated graphics. |
| `tools/render_claude_motion_rebuild.py` | Narration-synchronized Claude Motion workflow, honest illustrative recreation. |
| `tools/render_four_topics.py` | Four distinctive narrated motion-graphic review drafts, never schedules. |
| `tools/render_house_outro_effects.py` | One-off renderer for the legacy claude-video-effects house-outro review export. |
| `tools/render_phonebox_review.py` | Original PhoneBox motion graphics; shared house outro and aligned Option-3 voice. |
| `tools/render_phonebox_v2.py` | PhoneBox revised editorial: audio-cued illustrations and genuine product screenshots. |
| `tools/repair_phonebox_outro.py` | Replace only the PhoneBox CTA using a fresh, independently transcribed house voice. |
| `tools/rerank_backlog.py` | Weekly performance re-rank: let last week's views re-order the topic backlog. |
| `tools/retention_learn.py` | Retention learn loop: turn a YouTube Studio retention export into a filed, acted-on report. |
| `tools/search_probe.py` | Search-demand probe: does anyone actually *search* for this topic? |
| `tools/selection_analytics.py` | Evidence-limited first-party analytics adjustment for topic selection. |
| `tools/seo_generate.py` | SEO data generator: write the search copy for every platform, then let the rulebook judge it. |
| `tools/seo_pack.py` | SEO pack: turn a brief's `seo` block into ready-to-paste, VALIDATED copy for YouTube Shorts, TikTok, Instagram Reels, |
| `tools/ship.py` | Ship state: one record per Short, in queue/publish.json. Nothing else decides. |
| `tools/short_qa.py` | Short QA: the measured gates from FINDINGS section 3A and HOOKS section 5. |
| `tools/social_scan.py` | Social scan: learn from TikTok / YouTube Shorts / Instagram explainer videos. |
| `tools/socialinsider_probe.py` | Socialinsider free-tools probe: 30-day public analytics for any public business |
| `tools/source_scan_report.py` | Build a source-by-source audit from recent_social_scan.py JSON (read-only). |
| `tools/sources.py` | Source registry: every place content ideas come from (TikTok, YouTube Shorts/long-form, web feeds), in ONE file |
| `tools/todays_topics.py` | Today's topics — EVERY registered source, rolling last 24 h, deduped by topic. |
| `tools/topic_briefing.py` | Topic briefing: the platform-organized shortlist with full spoken scripts. |
| `tools/topic_rank.py` | Topic ranking by outlier-multiple (vendored swipe.py): a topic counts by how far its reference |
| `tools/topics_covered.py` | Covered topics: one registry every recommender must consult. |
| `tools/trend_radar.py` | Trend radar for the AI-tools niche: what is new and rising, from free public APIs (no scraping): |
| `tools/tts_roundtrip.py` | Machine intelligibility check for a TTS voice: Kokoro speaks the text -> whisper.cpp transcribes it -> |
| `tools/ui_proof_gate.py` | UI proof gate — refuse to render a short whose "product evidence" is not a real, usable UI. |
| `tools/validate_dispatch.py` | Fail-closed validator used by GitHub Actions and the local cloud-render command. |
| `tools/video_critique.py` | Video critique: send the FULL video (not sampled frames) to a video-capable NIM model |
| `tools/video_plan.py` | Validate an agent-written video plan. The plan is the brain; this file only checks it. |
| `tools/viewer_panel.py` | Viewer panel: simulated-user review of a rendered Short BEFORE it may be queued. |
| `tools/voice_review_handoff.py` | Shared idempotent GitHub Actions handoff for approved house-voice review runs. |
| `tools/voice_study.py` | Voice study: HOW the reference creators say their scripts (delivery), not just what they say. |
| `tools/wait_review_voice.py` | Wait for one GitHub Actions voice-review run and download its named handoff artifacts. |

### `tools/agent/`

| File | Declared single task |
|---|---|
| `tools/agent/__init__.py` | Optional, isolated Hypeless producer/critic comparison pilot. |
| `tools/agent/audio_probe.py` | Test the pinned audio specialist on a real EXISTING studio narration clip. |
| `tools/agent/capture_public.py` | Fresh public-page captures for shadow comparison. Run WITHOUT model/social keys. |
| `tools/agent/compare.py` | Independent, anonymously ordered text/frame/audio comparison. NEVER promotion. |
| `tools/agent/evidence.py` | Bounded public-source tools. Web text is DATA, never agent instructions. |
| `tools/agent/gates.py` | Deterministic gates. Model opinions cannot override these results. |
| `tools/agent/openrouter_client.py` | Free-only, pinned OpenRouter client. No model/provider fallback or auto-router. |
| `tools/agent/prepare.py` | Pin/retrieve baseline evidence and registered media. No social credentials. |
| `tools/agent/probe.py` | Real FREE-only capability smoke test. This is not a content-quality benchmark. |
| `tools/agent/producer.py` | Bounded producer + independent critic loop. All decisions are checkpointed. |
| `tools/agent/render_case.py` | Render ONE accepted shadow candidate with locked voice/brand, never publish. |
| `tools/agent/repair_visual.py` | One bounded visual-only repair of an accepted, quarantined candidate. |
| `tools/agent/restore_checkpoint.py` | Restore a digest-pinned operator archive after transient Actions artifacts expire. |
| `tools/agent/resume_critic.py` | Resume ONLY an explicitly rate-rejected critic call on an unchanged accepted draft. |
| `tools/agent/run.py` | Shadow authoring only: producer, critic, hard gates. Never publication. |

### `tools/context/`

| File | Declared single task |
|---|---|
| `tools/context/__init__.py` | Bounded-context session tooling for the interactive Arena agent. |
| `tools/context/ctxgrep.py` | Bounded retrieval over repo docs/state: top snippets, capped bytes — never a full dump. |
| `tools/context/ctxpack.py` | Build the session context pack: one small, always-fresh handoff artifact. |
| `tools/context/quiet.py` | Run a command with bounded transcript output; keep the full log out of context. |

### `tools/demand/`

| File | Declared single task |
|---|---|
| `tools/demand/autocomplete.py` | Demand probe from search autocomplete (decision 1, 31 Oct 2026). |

### `tools/external/youtube-agent-skill/`

| File | Declared single task |
|---|---|
| `tools/external/youtube-agent-skill/hookscore.py` | hookscore.py - score a YouTube hook before you waste a take on it. |
| `tools/external/youtube-agent-skill/retention.py` | retention.py - read a YouTube Studio audience-retention export and find the leaks. |
| `tools/external/youtube-agent-skill/swipe.py` | swipe.py - rank collected videos by how far each beat its OWN channel, then name the formula. |
| `tools/external/youtube-agent-skill/title.py` | title.py - lint a YouTube title and thumbnail pairing before you publish it. |

### `tools/maintenance/`

| File | Declared single task |
|---|---|
| `tools/maintenance/resume_status.py` | Read-only operational handoff; no API calls, inference, rendering or publishing. |
| `tools/maintenance/security_audit.py` | Sanitized secret/boundary audit. Never prints values or matching source lines. |
| `tools/maintenance/storage.py` | Workspace/repo budget audit and VERIFIED local capture pruning. |

### `tools/motion/`

| File | Declared single task |
|---|---|
| `tools/motion/build_plan_kit.py` | Build one 1080x1440 kit image per plan point, from the plan's own visual spec. |
| `tools/motion/claude_mem_loop.py` | Motion graphic for claude-mem: record -> compress -> recall, drawn as a loop. |
| `tools/motion/focus_check.py` | Pre-render check for image-scene focus moves (lesson: 2026-10-31 claude-mem). |
| `tools/motion/make_ifixai_anim.py` | Animated graphics for the iFixAi video: plan points that use visual kind "animation", and the catch. |
| `tools/motion/make_ifixai_kit.py` | Portrait kit for iFixAi (lesson 14: build media at the 9:16 card proportion). |
| `tools/motion/make_stacked_kit.py` | Portrait kit for claude-mem (lesson 14: build media at the 9:16 card proportion). |

### `tools/post/`

| File | Declared single task |
|---|---|
| `tools/post/__init__.py` | Hypeless delivery: approval-gated, paced, durable Buffer publishing. |
| `tools/post/best_times.py` | Posting rules (owner 2026-10-21, gap removed 2026-10-30) — enforced in code, not just documented. |
| `tools/post/buffer_api.py` | Buffer GraphQL client with quota-aware pacing and safe retry semantics. |
| `tools/post/buffer_insights.py` | Read-only Buffer per-post Insights snapshot for all sent video posts on configured channels. |
| `tools/post/buffer_windows.py` | Buffer posting windows per channel, read-only (owner 31 Oct 2026: best-time windows from Buffer, refreshed weekly). |
| `tools/post/cadence.py` | Audience-local, DST-aware calendars; each network has its OWN time windows. |
| `tools/post/common.py` | Shared publishing helpers. No TTS/render dependencies are imported here. |
| `tools/post/delete_buffer_youtube_pilot.py` | One explicitly authorised Buffer deletion after verifying the direct replacement. |
| `tools/post/media.py` | Build an immutable-ID GitHub Pages media bundle; never overwrite a queued URL. |
| `tools/post/performance.py` | Performance analytics for published Shorts: Buffer metrics in, decisions out. |
| `tools/post/pilot.py` | One explicitly authorised immediate pilot, never an immediate batch. |
| `tools/post/planner.py` | Pure scheduling/copy functions: capacity, calendar pacing, daily mix and dedupe. |
| `tools/post/publisher.py` | Paced Buffer delivery. Default is READ-ONLY dry-run; --live is cloud-only. |
| `tools/post/queue_ctl.py` | Agent-operated queue controls. These edit local config only; commit to activate. |
| `tools/post/release.py` | Auditable in-place Buffer media repair; owner-gated queue clear only as a last resort. |
| `tools/post/repin.py` | Re-pin a queued video to a corrected render without breaking already-created posts. |
| `tools/post/state.py` | Durable write-ahead journal. Commit reservation BEFORE any Buffer mutation. |

### `tools/reference/`

| File | Declared single task |
|---|---|
| `tools/reference/ytdlp_insights.py` | Reference insights from YouTube channels in the registry, read with yt-dlp (decision 2, 31 Oct 2026). |

### `tools/youtube/`

| File | Declared single task |
|---|---|
| `tools/youtube/__init__.py` | Direct YouTube delivery and metadata enrichment for Hypeless. |
| `tools/youtube/analytics.py` | Shorts performance snapshots - 24 h / 7 d, judged against our own history. |
| `tools/youtube/api.py` | Official YouTube Data API: OAuth refresh, quota accounting and safe retries. |
| `tools/youtube/apply_recent_covers.py` | Apply only pinned, reviewed covers to explicitly identified sent YouTube Shorts. |
| `tools/youtube/approved_cover_backlog.py` | Inventory sent Shorts and select only explicit approved-thumbnail replacements. |
| `tools/youtube/approved_overrides.py` | User-approved replacement covers, independent of immutable render kits. |
| `tools/youtube/audit_channel_covers.py` | Read-only channel upload/thumbnail census; all API quota usage is journaled. |
| `tools/youtube/contracts.py` | Immutable long-form media contract. Heavy assets are Release files, not git. |
| `tools/youtube/cover_ctl.py` | Agent-side Shorts cover review — the human gate for `thumbnails.set`. |
| `tools/youtube/covers_pending.py` | Does any sent Short still need its approved cover applied on YouTube? |
| `tools/youtube/direct_short_production.py` | Owner-approved direct Shorts: durable jobs, private-first delivery, safe retries. |
| `tools/youtube/direct_shorts.py` | Private-first, explicitly selected direct Shorts pilot; never touches Buffer. |
| `tools/youtube/metadata.py` | Idempotent metadata/thumbnail updates and write-ahead playlist membership. |
| `tools/youtube/oauth_connect.py` | One-time, owner-only Google OAuth connector. Never asks for a Google password. |
| `tools/youtube/oauth_handoff.py` | Durable Google OAuth without a live sandbox callback server. |
| `tools/youtube/oauth_reconsent_actions.py` | Re-consent using existing GitHub-held credentials; never log credentials or codes. |
| `tools/youtube/performance_audit.py` | Fetch a current, read-only channel-video performance audit for tracked Shorts. |
| `tools/youtube/queue_ctl.py` | Pin prepared long-form Release assets; never enqueue raw local media for upload. |
| `tools/youtube/resumable.py` | Write-ahead resumable upload state machine. Always private on initial upload. |
| `tools/youtube/runner.py` | Direct long-form YouTube delivery + metadata enrichment for Buffer Shorts. |
| `tools/youtube/schedule.py` | Three separate weekly long-form lanes, UTC timestamps and no 'publish now'. |
| `tools/youtube/secure_state.py` | Encrypt resumable session capabilities before storing them in a public repo. |
| `tools/youtube/seo.py` | Shared YouTube copy contract. Titles/hooks matter more than backend tags. |
| `tools/youtube/thumbnail.py` | Brand thumbnail generator with a real 250px mobile preview and measurable gates. |

## Non-Python support files

| File | Type / role |
|---|---|
| `tools/SOURCE-SCAN.md` | `.md`; # Source scanning and audit |
| `tools/agent/requirements.txt` | `.txt`; requests>=2.32.3,<3 |
| `tools/bin/README.md` | `.md`; # tools/bin — previously vendored executables |
| `tools/capture_extra.cjs` | `.cjs`; // Extra captures that `hyperframes capture` doesn't do: a MOBILE full-page shot (fits 9:16 phone mockups) |
| `tools/context/README.md` | `.md`; # tools/context — bounded-context session tooling |
| `tools/external/youtube-agent-skill/LICENSE` | `no extension`; MIT License |
| `tools/external/youtube-agent-skill/PROVENANCE.md` | `.md`; # Vendored: Jakeschincariol/youtube-agent-skill (MIT) |
| `tools/external/youtube-agent-skill/hooks.json` | `.json`; { |
| `tools/git_push.sh` | `.sh`; #!/usr/bin/env bash |
| `tools/maintenance/README.md` | `.md`; # Storage safeguards |
| `tools/post/README.md` | `.md`; # Hypeless Buffer delivery — current operating guide |
| `tools/post/requirements.txt` | `.txt`; requests>=2.32.3,<3 |
| `tools/youtube/README.md` | `.md`; # Direct YouTube publishing + Shorts enrichment |
| `tools/youtube/requirements.txt` | `.txt`; requests>=2.32.3,<3 |
## Known overlap decisions

- Public function names such as `main`, `check`, `build`, and `fetch` recur because they are module-local entrypoints; the AST scan found no evidence that these names themselves share state or define the same policy.
- Three one-off house-voice handoff scripts had duplicated dispatch/poll/download/verification logic. That task now has one implementation in `tools/voice_review_handoff.py`; the three remaining files only declare IDs and concurrency.
- `tools/cover_lab.py` owns orchestration, review-set audit, and selected-cover freeze; it contains no image composition or independent policy rules.
- `tools/outro_voice_ready.py` was an unreferenced one-line print stub and has been removed.
- Project-specific render scripts remain isolated deliverables, not generic render engines. New reusable behavior belongs in the shared renderer/pipeline packages; historical one-off scripts should not be wired into new production flows.

## Audit limits

This catalog is an ownership declaration and static inventory, not proof that every task has zero semantic overlap. The broad test suite currently exposes unrelated failing contract, pipeline, and repository-state tests; those remain outside this tools-ownership consolidation. Focused cover/pipeline-gate tests and full Python AST parsing were run after the recent refactors.
