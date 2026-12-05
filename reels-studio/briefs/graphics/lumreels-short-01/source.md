# LumReels — primary-source excerpts

Repository at inspected revision: https://github.com/lumtekvn/lumreels/tree/da4c683292a8bc37acbee4e4faffe7ccd9099bb1

## README.md (verbatim excerpts)

> Each style is a text file (palette, fonts, layout, beat-by-beat timing), not a video.

> The AI reads a written description of the style and codes a brand-new HTML/SVG/WebGL scene for your content.

> 16-frame preview + font check

> Voice-over is optional. Music and sound effects need nothing extra.

## engine/AUTHORING.md and docs/CHI-TIET.md (source-backed summary)

The authoring contract documents Canvas and Three.js alongside DOM, SVG, and WebGL. The detailed workflow states: manual (= agent) mode stops at `waiting_agent`; an outside agent writes the scene and submits it before rendering.

## generator/api.mjs

The API generation path runs lint and preview, then performs up to two image-based review/fix rounds.

## engine/render.mjs and engine/audio/mix.mjs

HyperFrames is used for rendering. The audio mixer supports music, sound effects, and voice and mixes/muxes audio into the output.

## Visual accuracy

No fabricated LumReels UI, invented benchmark/chart, or independently tested behavior. The actual screenshot source for the selected cover is in `captures/lumreels-short-01/`; motion scenes remain illustrative visualizations of the documented workflow.
