# LumReels — source evidence and draft creative brief

## Scope and source provenance

The user selected LumReels directly; topic-option discovery is therefore not repeated. Primary source: https://github.com/lumtekvn/lumreels

The repository was captured through the house capture tool into `captures/tool-lumreels-01/` (10 files, 54 mapped regions). Source-code inspection used a shallow local clone at commit `da4c683292a8bc37acbee4e4faffe7ccd9099bb1`; the temporary clone has been removed after inspection. The capture pack in this project is the retained visual evidence.

## Claims checked against repository files

- README describes 100+ styles and says styles are text files specifying palette, fonts, layout, and beat-by-beat timing; they are not video files. [README](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/README.md)
- README describes the AI writing a new HTML/SVG/WebGL scene for the content. The scene-authoring contract also documents Canvas and Three.js as supported scene techniques. [README](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/README.md) · [AUTHORING](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/engine/AUTHORING.md)
- `generator/api.mjs` writes `scene/index.html`, statically lints it, renders a 4×4 preview, and requests AI review/repair (configured for up to two review rounds). [generator/api.mjs](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4faffe7ccd9099bb1/generator/api.mjs)
- `engine/preview.mjs` samples 16 evenly spaced frames and runs font checks. [preview.mjs](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4faffe7ccd9099bb1/engine/preview.mjs)
- README and `engine/render.mjs` document HyperFrames rendering at 1080×1920, 30 fps by default. `engine/audio/mix.mjs` documents mixing music, SFX, and voice, with a −14 LUFS target; voice-over can be optional. [README](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/README.md) · [render.mjs](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/engine/render.mjs) · [mix.mjs](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/engine/audio/mix.mjs)
- README and `mcp/server.mjs` document MCP, CLI, and REST interfaces. The documented MCP workflow includes creating a job, submitting the scene, previewing it, and rendering it. [README](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/README.md) · [MCP server](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/mcp/server.mjs)
- `docs/CHI-TIET.md` documents the job lifecycle, manual/agent mode, scene-writer requirement, rendering, and audio behavior. The README says an AI scene writer is required; in agent/manual mode the job waits for an outside agent to submit the scene. [Detailed docs](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/docs/CHI-TIET.md)
- `package.json` identifies version `0.3.0` and MIT license at the inspected commit. This is repository metadata, not an independent quality or adoption claim. [package.json](https://github.com/lumtekvn/lumreels/blob/da4c683292a8bc37acbee4e4faffe7ccd9099bb1/package.json)

## Explicit limitations for the script

- Do not claim every style is English-ready or every AI backend is included. README says the agent/writer may be API, Claude Code, or an outside agent, and the website UI is Vietnamese while the API/CLI/MCP accept content in any language.
- Do not invent speed, cost, reliability, adoption, or output-quality claims.
- Treat 100+ as the README's documented claim; do not narrate a more exact count unless rechecked from the catalog for the exact release.
- Distinguish repo documentation from independently tested behavior. This work inspected source; it did not install or run LumReels itself.

## Draft script (English; target roughly 45–50 seconds)

1. **Hook:** “This video style isn’t a template. It’s instructions for code.”
2. “LumReels treats each style as written guidance: palette, fonts, layout, and beat timing.”
3. “Give it your content and a style; an AI writer codes a new HTML scene for those words.”
4. “That scene can use SVG, Canvas, WebGL, or Three.js—fresh scene code, not a pasted video.”
5. “Then come a sixteen-frame preview and a font check; the AI can review and revise the scene.”
6. “HyperFrames renders the frames. Music, sound effects, and optional voice are mixed into the MP4.”
7. **Catch:** “Without an AI scene writer, a job waits for an outside agent to submit its scene.”
8. **CTA:** “Would you let AI code your next video? Comment SCENE and follow Hypeless.”

## Topic-specific visual direction

A “style recipe becoming a rendered world” is the central visual metaphor. Treat the style guide as a physical blueprint: palette chips, font specimens, layout rails, and beat marks assemble around the actual phrase being narrated. Those elements resolve into a short, original animated scene, then pass through a visibly sampled 4×4 frame strip and into a vertical output frame with separate sound layers. Keep the source code and captured repository imagery as evidence, not as a fabricated product UI. No data chart: the story has no cited comparative dataset. Every transition is motivated by the narration: phrase → recipe → scene code → preview/review → rendered MP4/audio.

**Identity:** technical-but-cinematic “scene compiler,” midnight ink with restrained electric cyan and violet; an occasional warm white/paper plane for the authored style brief. Use actual object motion (type specimens, SVG paths, scene layers and frame tiles), changing shot scale and perspective as the narration moves from input to output. Do not use generic code rain, decorative charts, a repeated card slideshow, or a fake screenshot/demo.

## Production state

Source capture and source-code review are complete. Script and visual direction are draft artifacts only. No LumReels Short MP4, cover options, or SEO pack has been produced or accepted yet. The house pipeline preflight needs to be rechecked before production; report any persistent pipeline failure plainly rather than claiming delivery.
