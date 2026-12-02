---
name: i-have-adhd
description: 'ADHD productivity: dopamine-first workflows, body doubling.'
category: productivity
---

# ADHD Productivity Skill

## Core Principles
- **Dopamine-first**: Start with what's interesting, not what's "important"
- **Body doubling**: Work alongside another person (or agent) for accountability
- **Externalize working memory**: Write everything down immediately
- **Lower activation energy**: Make starting stupidly easy
- **Embrace novelty**: Rotate contexts, tools, environments

## Workflows

### 1. Task Initiation (The "Just 5 Minutes" Protocol)
When stuck on starting:
1. Pick the smallest possible slice (open file, write one line, read one paragraph)
2. Set timer for 5 minutes
3. Permission to stop after 5 minutes (rarely do)
4. If still stuck, switch to a different task entirely

### 2. Body Doubling with Agent
- Spawn a subagent with goal: "Sit with me while I work on X"
- Agent provides silent presence + periodic check-ins
- Use `delegate_task` with `continuity=true`

### 3. Dopamine Menu
Maintain a rotating menu of:
- **High dopamine**: New tech exploration, creative coding, learning
- **Medium dopamine**: Refactoring, testing, documentation
- **Low dopamine**: Email, admin, cleanup
Rotate based on energy level.

### 4. Context Switching Management
- **Parking lot**: Dump intrusive thoughts into a file (`context-notes.md`) instantly
- **Transition ritual**: 30-second buffer between tasks (stretch, water, breathe)
- **Single-tab rule**: One browser tab, one editor window at a time

### 5. Hyperfocus Protection
- Set hard external timers (not mental)
- Pre-commit to stop conditions ("stop when test passes", "stop at 3pm")
- Use `cronjob` with `deliver=telegram` for hard interrupts

## Hermes-Specific Integrations

### Cron Jobs for ADHD Support
```yaml
# Every 90min: energy check-in
- name: "adhd-energy-check"
  schedule: "every 90m"
  prompt: "Check current energy/focus level. Suggest next micro-task from dopamine menu."
  deliver: "telegram"

# Daily: dopamine menu refresh
- name: "adhd-dopamine-refresh"
  schedule: "0 8 * * *"
  prompt: "Generate today's dopamine menu based on current projects and energy."
  deliver: "telegram"

# Transition buffer
- name: "adhd-transition"
  schedule: "every 2h"
  prompt: "Time for a 5-min transition break. Stretch, hydrate, note next task."
  deliver: "telegram"
```

### Skills to Load for ADHD Work
- `caveman-compress` — reduce context overload
- `shared-notes` — externalize working memory
- `self-improving-agent` — learn your patterns
- `planning-with-files` — persistent visual plans
- `ce-plan` — structured bite-sized tasks

## Quick Commands (Mental Shortcuts)
- `adhd-start <task>` → delegate_task with 5-min timer
- `adhd-dump` → append to context-notes.md instantly
- `adhd-switch` → park current, pick from dopamine menu
- `adhd-body-double` → spawn silent companion agent

## Environment Tweaks
- **Notifications**: Only Telegram (async), no desktop popups
- **Visual**: Dark theme, minimal UI, single monitor focus
- **Audio**: Brown noise or video game soundtracks (no lyrics)
- **Physical**: Standing desk position changes every 45min

## Emergency Protocols

### Paralysis Spiral
1. Acknowledge: "I'm in a spiral"
2. Physical reset: Stand, cold water on face, 10 jumping jacks
2. Micro-commitment: "I will write ONE sentence"
3. If still stuck: Switch to purely physical task (dishes, walk)

### Overcommitment Crash
1. Cancel 50% of non-essential commitments immediately
2. Declare "bankruptcy" on low-priority items
3. Protect sleep above all else

## Memory Patterns
Save to `memories/MEMORY.md`:
- What dopamine sources work THIS week
- Which body-doubling setups helped
- Time-of-day energy patterns
- Transition rituals that stuck

## Anti-Patterns to Avoid
- ❌ "Just do it" self-talk
- ❌ Complex planning systems (bullet journals, Notion databases)
- ❌ Waiting for motivation
- ❌ Perfectionism disguised as "quality"
- ❌ Comparing to neurotypical productivity

## Verification
- Track: tasks started vs completed (not hours worked)
- Track: spiral frequency/duration
- Track: dopamine menu rotation effectiveness
- Weekly review: what actually got done vs what felt productive