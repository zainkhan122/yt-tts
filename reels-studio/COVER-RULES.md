# Cover rules (owner, 2 Nov 2026)

**Executable ownership:** `tools/cover_rules.py` owns policy constants and validators;
`tools/cover_make.py` is the sole new-production compositor; `tools/cover_lab.py` owns
concept-set orchestration, review-set audit, and selected-cover freeze. `tools/cover_validate.py`
delegates to `cover_rules.py`; it carries no second style contract. `tools/cover_compose_approved_style.py`
is restricted to the explicitly documented legacy approved-backlog flow, not new Shorts.

Every Short gets a designed cover. It is the first frame every platform shows, so it has to make a
viewer stop, read the headline, and want the answer. These rules apply to every cover from now on.

## 1. Headline (the words on the cover)

- **4 to 5 words**, all caps, bold, at the top of the cover.
- **Do not put the product/tool name in the headline.** Lead with the viewer's curiosity, problem, or payoff; product identity belongs in the graphic/context and supporting metadata, not the hook line. Only include the name if the owner explicitly asks for it.
- **Click-baited and intent-seeking.** It must do one of these, and must be true to the tool:
  - ask the viewer's real question ("CAN AI RUN YOUR PC?"),
  - promise a concrete outcome ("GET YOUR GUIDE TO INSTALL"),
  - or open a specific, checkable gap ("NOW AI TO RUN YOUR PC").
- **Honest.** No invented numbers, no "free" or "best" unless the repo shows it, no claim the video
  cannot prove. Click-bait that the video does not pay off is a failure, not a win.
- Plain words. No hashtags, no emoji, no punctuation other than "?" or "!" where it reads naturally.

## 2. Graphic (the visual that sits with the headline)

- First choice is a designed graphic built from the tool's actual flow.
- A generic AI picture is an automatic fail.
- No fallback.

## 3. Layout

- Canvas 1080 × 1920. Keep every headline inside x = 54–1026 and y = 335–1610, including strokes and shadows. This is an editorial 5% horizontal margin plus 50 px at the top and 25 px at the bottom inside a centered 4:5 crop; not a YouTube-published pixel specification.
- Use the safe area fully: maximize readable headline size and the recognizable topic-specific graphic without clipping, collisions or overlaid UI. Do not shrink the whole composition into a small central island; background and nonessential decoration may bleed. Keep critical detail within the safe area.
- Inspect the full portrait and simulated centered 2:3 and 4:5 crops at mobile size (and the actual platform preview when available). Different surfaces crop differently; these are conservative checks, not platform guarantees.
- Three concepts per video, each using a different layout:
  - **bleed**: graphic full-bleed behind the headline,
  - **window**: graphic inside a framed window or laptop,
  - **split**: headline and graphic side by side or top and bottom.

## 4. Contrast and legibility

- Headline contrast against its actual background: at least **4.5:1** (measured, not guessed).
- Maximum three colours plus white and black. One accent colour, used for the key word or underline.
- Headline must not overlap the graphic's key detail.

## 5. Selection

- Each video gets **three concepts**: different headline or different layout, same tool, same truth.
- The viewer panel judges the three cold. The winner is pinned as the cover.
- A set that is the same design three times fails.

## 6. What fails (automatic reject)

- Headline outside 4–5 words, or not all caps.
- A headline that promises something the video does not show.
- A generated graphic that could be any AI tool (not tied to this tool's world).
- A graphic that is blurred, pixelated, or unreadable at phone size.
- Any text under contrast 4.5:1.
- Only one layout across the three concepts.

## 7. Evidence and limits (Nov 2026)

YouTube recommends a 9:16 Shorts thumbnail, not a universal pixel safe zone: https://support.google.com/youtube/answer/72431?hl=en. Independently measured 2:3 tiles remove about 150px at top and bottom of a 1080 × 1920 image: https://thumbnailpeak.com/blog/youtube-shorts-thumbnail. A centered 4:5 crop is a more conservative stress test (crop top/bottom 285px); 335/1610 add 50px top and 25px bottom breathing room. 4:5 is not guaranteed everywhere. Preview full frame, 2:3 and 4:5 at mobile size and inspect actual target surfaces. Player controls are a separate overlay issue; avoid assuming thumbnail crop geometry covers them.
