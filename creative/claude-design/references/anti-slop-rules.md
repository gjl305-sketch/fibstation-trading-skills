# Anti-Slop Reference — Condensed from Design Taste Skills

Quick-reference for what makes AI output recognizable. Use as a pre-ship checklist.

## The Testable Tells

| Pattern | Why it's a tell | Fix |
|---|---|---|
| Inter font as default | The single most common AI font choice | Geist, Satoshi, Cabinet Grotesk, system fonts |
| Centered H1 + dark gradient mesh | Every AI hero looks the same | Split-screen, left-aligned, asymmetric |
| 3 equal-width feature cards | Zero hierarchy = zero design | Vary sizes, break grid, use bento |
| Purple/blue gradient accents | "AI purple" is now a genre | Warm accent: burnt sienna, emerald, electric blue |
| Serif headlines (default) | "Creative = serif" is the #1 AI tell | Sans display unless brief explicitly calls for serif |
| Glassmorphism everywhere | Backdrop-blur on every card | Opt-in only, max 8 blurred panels |
| `py-24` on every section | Equal spacing = no rhythm | Vary section heights intentionally |
| Em-dashes as design flourish | Overuse is an AI signature | Use periods or parentheses instead |
| Eyebrow above every section | "SMALL CAPS LABEL" on everything | Max 1 eyebrow per 3 sections |

## Font Bans (as defaults)

- Inter, Roboto, Open Sans, Arial, Helvetica — too generic
- Fraunces, Instrument Serif — the two LLM-favorite display serifs
- Any serif when the brief doesn't explicitly call for one

## Palette Bans

- AI purple/blue glow as default accent
- Premium-consumer warm beige (#f5f1ea) + brass (#b08947) + espresso (#1a1714)
- Rainbow or multi-accent palettes
- Pure #000000 backgrounds (use #0a0a0a or #121212 minimum)

## Layout Rules

- Hero: max 4 text elements, max 2 lines headline, max 20 words subtext
- Hero top padding: max pt-24 (≈6rem) at desktop
- Nav: single line on desktop, max 80px height
- CTA text: must fit on one line at desktop (3 words max primary)
- Two CTAs with same intent on one page = fail (pick ONE label per intent)
- Bento cell count: exactly as many cells as content items (no empty tiles)
- Section padding: never less than py-16, vary between py-20 and py-32

## Color Consistency Lock

Once an accent color is chosen for a page, it is used on the WHOLE page. A warm-grey site does not get a blue CTA in section 7.

## Shape Consistency Lock

Pick ONE corner-radius scale for the page: all-sharp (0), all-soft (12-16px), or all-pill (full). Mixed systems only with documented rules.

## Motion Rules

- No linear or ease-in-out transitions (use cubic-bezier)
- Respect prefers-reduced-motion
- No infinite loops on informational sections
- Marquee: max 1 per page
- Motion must be motivated: hierarchy, storytelling, feedback, or state transition
