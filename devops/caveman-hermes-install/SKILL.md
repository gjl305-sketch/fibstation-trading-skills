---
name: caveman-hermes-install
description: Install Caveman token compression for Hermes.
version: 0.1.0
author: Hermes
platforms: [macos, linux, windows]
metadata:
  hermes:
    tags: [Caveman, TokenCompression, OutputOptimization, SkillInstall]
---

# Install Caveman Token-Saving Skills for Hermes Agent

Caveman (by JuliusBrussee) makes AI agents talk in caveman-speak, cutting ~65% of output tokens while keeping code, commands, and errors byte-for-byte exact. This skill covers installing the 7 native Hermes skills (`caveman`, `caveman-commit`, `caveman-review`, `caveman-help`, `caveman-stats`, `caveman-compress`, `cavecrew`) into the Hermes Agent skills directory so they load on every session.

## When to Use

- User says "install caveman" or "caveman mode" for Hermes Agent
- User asks about token compression or output optimization
- User wants to reduce AI response verbosity without losing technical accuracy
- User references the "caveman" project by JuliusBrussee
- User runs the command `npx -y github:JuliusBrussee/caveman -- --only hermes`

## Prerequisites

- **Node.js >= 18** — verify with `node --version` via the `terminal` tool
- **Hermes Agent** installed and on PATH (the installer detects via `command:hermes`)
- **npm/npx** available (ship with Node.js)
- **~30 seconds** install time

## How to Run

The canonical install command (works on macOS, Linux, and Windows Git Bash):

```bash
npx -y github:JuliusBrussee/caveman -- --only hermes
```

Run this through the `terminal` tool. The `-y` flag auto-accepts the npx prompt. The `--` separates npx args from the package args. `--only hermes` scopes the install to Hermes Agent only.

## What Gets Installed

The installer copies 7 skill directories into `~/.hermes/skills/productivity/` (or `$HERMES_HOME/skills/productivity/`):

| Skill | Purpose |
|-------|---------|
| `caveman` | Core caveman mode — compresses agent output to caveman-speak |
| `caveman-commit` | Generates conventional commit messages (≤50-char subject) |
| `caveman-review` | One-line PR comments with severity tags |
| `caveman-help` | Help and documentation about caveman commands |
| `caveman-stats` | Session token usage, lifetime savings, and cost estimates |
| `caveman-compress` | Rewrite memory/config files into caveman-speak for lasting input compression |
| `cavecrew` | Subagent definitions (investigator, builder, reviewer) in caveman mode |

All 7 are native Hermes skills — they auto-activate on load, no `/caveman` command needed in-session.

## Quick Reference

```bash
# Install for Hermes only (canonical)
npx -y github:JuliusBrussee/caveman -- --only hermes

# Install from a local clone (fallback if npx path fails)
git clone https://github.com/JuliusBrussee/caveman
cd caveman
node bin/install.js --only hermes

# Dry run — preview without writing
npx -y github:JuliusBrussee/caveman -- --dry-run --only hermes

# Install for all detected agents
npx -y github:JuliusBrussee/caveman

# List all supported agent slugs
npx -y github:JuliusBrussee/caveman -- --list

# Uninstall
npx -y github:JuliusBrussee/caveman -- --uninstall

# Install with per-repo rule files too
npx -y github:JuliusBrussee/caveman -- --only hermes --with-init

# Pin to a specific release tag (default: v1.9.1)
CAVEMAN_REF=v1.9.1 npx -y github:JuliusBrussee/caveman -- --only hermes
```

## Procedure

### Step 1: Verify Node version

Invoke through the `terminal` tool:

```bash
node --version
```

Must be >= 18. The installer checks this internally.

### Step 2: Run the installer

```bash
npx -y github:JuliusBrussee/caveman -- --only hermes
```

The installer:
1. Detects Hermes Agent on PATH
2. Finds the caveman skills in the cached package
3. Creates `~/.hermes/skills/productivity/` if needed
4. Copies the 7 skill directories
5. Reports success

### Step 3: Verify installation

Check the Hermes skills directory:

```bash
ls ~/.hermes/skills/productivity/
```

Expected output (7 directories): `caveman` `caveman-commit` `caveman-review` `caveman-help` `caveman-stats` `caveman-compress` `cavecrew`

Or list skills within Hermes:

```bash
hermes skills list | grep -i caveman
```

### Step 4: Use in session

Caveman is auto-activated for Hermes. It compresses every reply. To change the compression level, say in-session:
- "caveman mode" or "talk like caveman" — activates default (`full` level)
- "lite" — milder compression
- "ultra" — max compression
- "wenyan" — classical Chinese compression
- "normal mode" — deactivates caveman, returns to normal speech

To see token savings during a session, say "run /caveman-stats" (the `/caveman-stats` skill generates a session token report).

### Step 5: Wire into every profile's prefill_boot.md

Caveman auto-loads from the `productivity/` skills directory, but every profile's bootstrap must explicitly `skill_view(name)` it. Find all `prefill_boot.md` files and add caveman to the Skills section in each.

Locate all bootstraps via `terminal`:

```bash
find ~/.hermes -name 'prefill_boot.md'
```

For each, use the `patch` tool to insert `- caveman (productivity) — compress agent output ~65%; keeps code/errors exact` right after the headroom-context-compression line. This mirrors the dual-compression architecture: Headroom compresses input/context, caveman compresses output.

All 4 known locations:
- `~/.hermes/prefill_boot.md` (default profile)
- `~/.hermes/shared/universal/prefill_boot.md` (shared across ALL profiles)
- `~/.hermes/profiles/hermes-trading/prefill_boot.md`
- `~/.hermes/profiles/cloudforge/prefill_boot.md`

Verify with:

```bash
grep -n "caveman" ~/.hermes/prefill_boot.md ~/.hermes/shared/universal/prefill_boot.md ~/.hermes/profiles/*/prefill_boot.md
```

Each should show caveman right after headroom.

### Step 6 (optional): Run `/caveman-compress` on memory files

The `caveman-compress` skill can rewrite `CLAUDE.md`, `AGENTS.md`, or any memory/context file into caveman-speak, reducing input tokens by ~46% on every future session. Say: "compress my memory file with caveman" and point it at the file.

## Pitfalls

- **npx fails on Hermes-specific install**: The installer checks for a valid repo root (detects `src/hooks`, `agents`, `skills` dirs). If npx extracts into a directory without the full skill tree, it warns "Hermes native install requires a local clone." Fall back to the git clone + local install path.
- **Hermes desktop app vs CLI**: The local skills path under `~/.hermes/skills/productivity/` is read by the Hermes CLI and desktop app. Installation affects all profiles that load from the global skills directory. Verify with `hermes skills list` after install.
- **Windows Git Bash**: `npx -y github:JuliusBrussee/caveman` works in Git Bash (MSYS2). In PowerShell, use the same command — npx handles platform resolution.
- **No telemetry**: Caveman is zero-network after install. No accounts, no callbacks. The installer itself phones home only to download from GitHub (and the per-agent CLI registries it shells out to).
- **Output tokens only**: Caveman compresses output tokens only. Input tokens from the skill itself add ~1-1.5K per turn. Net savings are smaller on already-terse workloads. The real win is readability and speed.
- **Release tags**: The installer pins to the latest GitHub release tag (e.g. `v1.9.1`). Override with `CAVEMAN_REF=main` for the bleeding edge (not recommended).

## Verification

List the installed skills to confirm they loaded:

```bash
hermes skills list | grep -i caveman
```

Expected: 7 skills listed (caveman, caveman-commit, caveman-review, caveman-help, caveman-stats, caveman-compress, cavecrew). Or check the filesystem directly:

```bash
ls ~/.hermes/skills/productivity/ | grep caveman
```
