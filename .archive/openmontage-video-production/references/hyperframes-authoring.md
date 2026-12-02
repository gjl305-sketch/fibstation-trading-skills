# HyperFrames Authoring Reference

Compact reference for authoring HyperFrames compositions within OpenMontage. For the full HyperFrames skill, see the `hyperframes` skill (hub-installed).

## Minimal Composition Skeleton

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
    <style>
      body { margin: 0; background: #08090a; color: white; font-family: Inter, system-ui, sans-serif; }
      #root { position: relative; width: 1920px; height: 1080px; overflow: hidden; }
      .clip { position: absolute; inset: 0; display: grid; place-items: center; }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-width="1920" data-height="1080" data-duration="10" data-fps="30">
      <section id="scene-1" class="clip" data-start="0" data-duration="10" data-track-index="1">
        <h1 id="title">Hello World</h1>
      </section>
    </div>
    <script>
      window.__timelines = window.__timelines || {};
      const tl = gsap.timeline({ paused: true });
      tl.from("#title", { y: 48, opacity: 0, duration: 0.6, ease: "power3.out" }, 0.2);
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
```

## Required Root Attributes

| Attribute | Required | Notes |
|-----------|----------|-------|
| `data-composition-id` | Yes | Unique ID, must match `window.__timelines["<id>"]` |
| `data-start` | Yes | Must be `"0"` on root — lint error if missing |
| `data-width` / `data-height` | Yes | Pixel dimensions (1920x1080, 1080x1920, etc.) |
| `data-duration` | Yes | Total render duration in seconds |
| `data-fps` | No | Optional frame rate hint (24, 30, 60) |

## Clip Attributes

| Attribute | Required | Notes |
|-----------|----------|-------|
| `class="clip"` | Yes | Required on visible timed elements — without it the runtime keeps the element visible for the whole composition |
| `data-start` | Yes | Start time in seconds |
| `data-duration` | Yes (for div/img) | Duration in seconds |
| `data-track-index` | Yes | Timeline track. Same-track clips cannot overlap. |
| `id` | Yes | Stable DOM ID for linting and timeline targets |

## GSAP Timeline Contract

- One paused timeline: `gsap.timeline({ paused: true })`
- Register: `window.__timelines["<composition-id>"] = tl`
- Build synchronously (no async/await/setTimeout)
- Duration comes from `data-duration`, not timeline length
- No `repeat: -1` (breaks capture engine)
- No `Math.random()` or `Date.now()` (non-deterministic)

## Three Most Common Lint Errors

### 1. `root_composition_missing_data_start` (ERROR)

**Cause:** Root `<div data-composition-id>` is missing `data-start="0"`.

**Fix:** Add `data-start="0"` to the root element.

```diff
  <div id="root"
    data-composition-id="main"
+   data-start="0"
    data-width="1920"
    data-height="1080"
    data-duration="72"
    data-fps="30"
  >
```

### 2. `gsap_exit_missing_hard_kill` (ERROR)

**Cause:** When you fade out an element with `.to("#el", { opacity: 0, duration: 0.5 }, 3.3)`, the linter expects a matching `tl.set()` hard kill after the exit tween. Without it, non-linear seeking can land after the fade and leave stale visibility state.

**Fix:** Add `tl.set("#el", { opacity: 0 }, <end_time>)` after every exit fade.

```diff
  tl.to("#title-main", { opacity: 0, duration: 0.5, ease: "power2.in" }, 3.3)
+   .set("#title-main", { opacity: 0 }, 3.8)
    .to("#title-sub", { opacity: 0, duration: 0.5, ease: "power2.in" }, 3.3)
+   .set("#title-sub", { opacity: 0 }, 3.8);
```

### 3. `overlapping_gsap_tweens` (WARNING)

**Cause:** When a `.from()` entrance and a `.to()` state-change on the same element overlap in time (e.g. `from({ opacity: 0, duration: 0.6 })` at 7.0s and `to({ opacity: 0.85, duration: 0.4 })` at 7.3s), the linter warns about overlapping tweens.

**Fix:** Add `overwrite: "auto"` to the later tween.

```diff
- tl.to("#bubble-1", { opacity: 0.85, duration: 0.4, ease: "power2.out" }, 7.3)
+ tl.to("#bubble-1", { opacity: 0.85, duration: 0.4, ease: "power2.out", overwrite: "auto" }, 7.3)
```

## Lint → Validate → Render Workflow

```bash
# From the hyperframes workspace directory (contains index.html)
npx hyperframes lint .           # 0 errors required
npx hyperframes check .          # 0 console errors (validate is deprecated in 0.7.72+)
npx hyperframes render . -o ../renders/output.mp4 -q standard
```

### 4. `gsap_from_opacity_noop` (ERROR)

**Cause:** When an element has CSS `opacity: 0` (inline style or class) AND a `gsap.from({ opacity: 0 })`, the `from()` animates FROM 0 TO the CSS value — but since CSS is already 0, it animates 0→0 and the element never becomes visible.

**Fix:** Remove `opacity: 0` from the CSS/inline style. Let `gsap.from({ opacity: 0 })` handle the initial hidden state — it will animate FROM 0 TO the default CSS value (1).

```diff
- <div id="bubble-5" class="thought-bubble" style="opacity: 0;">
+ <div id="bubble-5" class="thought-bubble">
```

## Acceptable Warnings (no action needed)

- `timeline_track_too_dense` — track has 4+ elements. Fine for monolithic compositions with multiple scenes on the same track.
- `google_fonts_import` — the producer resolves Google Fonts at compile/render time.
- `overlapping_gsap_tweens` after adding `overwrite: "auto"` — the fix IS the `overwrite` flag.
- `composition_file_too_large` — file has 300+ lines. Fine for monolithic multi-scene compositions.

## WCAG Contrast Warnings (from `hyperframes check`)

The validator reports contrast ratios for every text element. Decorative elements like timestamps, labels, and muted subtext often fail the 4.5:1 minimum.

**Common fix:** Bump low-contrast grays to a lighter shade:
- `#484f58` (2.3:1) → `#6e7681` (4.6:1) ✅
- `#30363d` → `#6e7681`

The validator output format is: `div.timestamp.ts-driver "8:00 AM" — 2.32:1 (need 4.5:1, t=9s)` — includes the element selector, text content, ratio, and timestamp where it was checked.

## Low-Memory Render Issues

`hyperframes doctor` reports available RAM. When available < 2GB:
- Long renders (90s+ = 2700+ frames at 30fps) may get killed (exit code -15/SIGTERM)
- Retry with `--quiet` to reduce memory overhead from verbose progress output
- Close other applications before rendering
- Consider `draft` quality for iteration: `npx hyperframes render . -o output.mp4 -q draft`

## Render Output Verification

```bash
# Check the file exists and get format info
ffprobe -v error -show_format -show_streams "path/to/output.mp4"

# Key fields to verify:
# - format_name: mov,mp4,m4a,3gp,3g2,mj2
# - codec_name: h264
# - width x height: 1920x1080
# - r_frame_rate: 30/1
# - duration: matches data-duration
```
