# SOUL.md Consolidation Pattern

**Class:** Multi-profile identity consolidation  
**Trigger:** User asks to consolidate multiple Fable 5 SOUL.md copies into Hermes-focused versions under 20K chars  
**Session:** 2026-06-26  

---

## Problem

4 SOUL.md files existed across Hermes profiles:
- Root: 97,766 chars (full Fable 5 copy)
- profiles/hermes-trading: 95,471 chars (full Fable 5 copy + trading persona)
- profiles/cloudforge: 96,319 chars (full Fable 5 copy + infra persona)  
- hermes-agent/docker: 514 chars (minimal)

Total: ~295K chars of 97% duplicate content. User needed all under 20K.

---

## Solution: Delta Overlay Architecture

### 1. Root SOUL.md (Authoritative, ~5.8K chars)
Contains the **complete Hermes identity** that ALL profiles inherit:
- Core capabilities (trading, memory, skills, orchestration)
- Self-improvement & proactivity mandate
- Operating principles (communication, autonomy, verification, safety)
- Live environment context (models, disk, timezone, stack)
- Key rules (price primary, no hardcoded symbols, Alpaca long-only, MACD timeframes)
- Boot protocol (prefill_boot.md + Ruflo init)
- Current active stack table (dashboard, OpenD, Headroom, cron, trade tracking)

### 2. Profile Delta Overlays (~1.3-1.7K chars each)
Only contain **what differs** from root:

| Profile | Delta Content |
|---------|---------------|
| hermes-trading | Prop trader persona, mimo-v2.5 model, 9 cron jobs, Telegram, Moomoo Paper |
| cloudforge | GitHub/infra specialist persona, quiet confidence, Cloudflare PAT, gh CLI |
| docker | Unchanged (already minimal) |

Each delta explicitly states: "All other rules, capabilities, communication standards, autonomy principles, and safety constraints from root SOUL.md apply unchanged."

---

## Implementation Steps

```python
# 1. Read all 4 SOUL.md files
# 2. Diff to identify common core (the Fable 5 template)
# 3. Write consolidated root with Hermes-specific content only
# 4. Write delta overlays for each profile
# 5. Verify all 4 < 20K chars + required keywords present
```

---

## Verification Criteria

All files must pass:
- ✅ Size < 20,000 chars
- ✅ Root contains: "You are Hermes", "momentum scalping", "multi-profile", "Ruflo AgentDB", "prefill_boot.md", "Dashboard v3", "Headroom proxy", "Price movement is primary", "self-improving-agent"
- ✅ hermes-trading contains: "Hermes Trading", "prop trader", "mimo-v2.5", "Telegram", "cron", "Moomoo Paper"
- ✅ cloudforge contains: "CloudForge", "GitHub", "Cloudflare", "infrastructure"
- ✅ docker contains: "Hermes Agent"

---

## Result

| File | Before | After | Reduction |
|------|--------|-------|-----------|
| Root | 97,766 | 5,785 | 94% |
| hermes-trading | 95,471 | 1,703 | 98% |
| cloudforge | 96,319 | 1,326 | 99% |
| docker | 514 | 514 | 0% |
| **Total** | **290,070** | **9,328** | **97%** |

---

## Reusable Pattern

For any multi-profile system with duplicated identity documents:

1. **Extract common core** → single authoritative root
2. **Express differences as deltas** → profile-specific overlays
3. **Explicit inheritance declaration** in each delta
4. **Verify size + keyword completeness** on all files

This avoids the "copy Fable 5 template to every profile" anti-pattern that bloats context and creates drift.