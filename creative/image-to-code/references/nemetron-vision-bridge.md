# Nemetron 3 Omni Vision Bridge

When the active model is text-only (e.g. deepseek/deepseek-v4-flash) but the
image-to-code workflow requires "deep analysis" of generated images, use
**nemetron 3 omni** (available for free on OpenRouter) as a vision analysis
fallback.

## Usage Pattern

```
1. Generate design images         ← using image_generate tool
       ↓
2. Upload to vision_analyze       ← passes to nemetron 3 omni
       ↓
3. Extract design tokens           ← colors, typography, spacing, radius, components
       ↓
4. Apply extracted CSS values      ← update the frontend CSS/HTML
```

## What the Bridge Provides

| Capability | Detail |
|-----------|--------|
| **Color extraction** | Exact hex values, opacity levels, gradient colors |
| **Typography extraction** | Font families, weights, sizes, letter-spacing, line-count |
| **Spacing analysis** | Padding, gap, margins, section spacing (px estimates) |
| **Component patterns** | Button shapes, card radius, badge styles, table structure |
| **Layout structure** | Grid columns, alignment, responsive behavior inferred |
| **Design language consistency** | Cross-section comparison for brand coherence |

## Workflow Steps

### Step 1: Generate Images
Use `image_generate` with section-specific prompts. One image per section
(hero, features, pricing, etc.) — matching the image-to-code skill's
rule of not compressing multiple sections into one small image.

### Step 2: Analyze with Nemetron
```python
# The vision_analyze tool sends the generated image to nemetron 3 omni
# via OpenRouter. Craft your analysis prompt to extract specific values:

vision_analyze(
    image_url="<path to generated.png>",
    question="Extract the exact design system: "
             "list hex colors, font sizes, border radius values, "
             "spacing between elements, and component patterns."
)
```

### Step 3: Design Token Extraction
The analysis returns structured design tokens:
```css
/* Example extracted design system */
:root {
  --bg: #0B0E14;              /* deep charcoal */
  --surface: #151A23;          /* dark slate */
  --accent: #3B82F6;           /* blue */
  --radius-lg: 16px;           /* card corners */
  --radius-full: 9999px;       /* pill badges */
  --font-family: 'Inter', ...;
}
```

### Step 4: Implementation
Apply extracted tokens to the frontend. The analysis gives you specific
values — use them directly, don't reinterpret.

## Why This Matters for Text-Only Models

The image-to-code skill mandates "generate images first, deeply analyze
second, implement third." Models without native vision (like deepseek-v4-flash)
cannot "see" their own generated images. Nemetron 3 omni bridges this gap:

- **Free tier** on OpenRouter — no additional cost
- **Vision-capable** — reads generated images and returns structured text
- **Local file support** — path references to cached images work directly
- **Section-by-section analysis** — feeds the skill's multi-section workflow

## Limitations

- Nemetron provides **descriptive analysis**, not pixel-perfect OCR
- Spacing estimates are approximate (visual inference, not DOM measurement)
- Cross-section consistency requires asking about it explicitly in the prompt
- Complex multi-image analysis may need separate calls per section