---
name: fly-sprites
description: Use when deploying code to or connecting a Fly.io Sprite.
---

# Fly.io Sprites

Persistent Linux VMs for agent workloads (`*.sprites.app`). Use when Germ wants code deployed to a Sprite or a Sprite wired to GitHub.

## Procedure

1. **CLI (Windows)**: download `sprite-windows-amd64.zip` from `https://sprites-binaries.t3.storage.dev/client/<version-tag>/` (check docs.sprites.dev/cli/installation for the current tag), extract to `~/bin`, invoke as `~/bin/sprite.exe`. Auth is shared with the existing flyctl login — `sprite list` usually works with no extra step.
2. **Select the Sprite**: `sprite list`, then `sprite use <name>` for the session. The active selection does NOT carry into background commands — see pitfalls.
3. **Run commands**: `sprite exec -- bash -c "..."`. The VM sleeps when idle; the first call after idle may be slow — don't read a slow response as a hang, don't spawn parallel probes.
4. **Clean GitHub handoff**: if the local checkout is a fork/clone of an upstream repo, first verify `git status -sb` (no ahead/behind) and that local HEAD exists upstream (`gh api repos/UPSTREAM/commits/<sha>`). If it matches, fork upstream (`gh repo fork`) instead of pushing — a broken shallow/partial local object store (missing packs, `.git/shallow`) silently fails pushes and forking is instant, full-history, and junk-free by construction. Only push from local when the tree contains unique commits.
5. **Install on the Sprite**: clone (`--depth 1` for lean), then `uv sync` — it fetches the correct Python version itself; don't trust the preinstalled `python3` version. Verify with `uv run python -c 'import <entry_module>'` plus `cli.py --help` — CLIs built as interactive TUIs often have no `--version` flag.
6. **GitHub access inside the Sprite**: use the org's Sprites GitHub connector (`https://api.sprites.dev/v1/gateway/github/<connection_id>/...`) — test it with `curl .../user` and `curl .../repos/OWNER/REPO` from INSIDE the sprite (gateway auth rejects calls from outside). Never place a raw token in the Sprite.

## Fly app "suspended" triage

`fly apps list` STATUS `suspended` usually just means the backing machine is `stopped` — diagnose before assuming suspension:

1. `fly machines list -a <app>` then `fly machine status <id> -a <app>`: a machine `stopped` with last-update seconds after its created/launch event, logs ending at "Configuring firecracker" with no boot lines and HostStatus `ok` = a deploy left it stopped, NOT a crash/OOM/billing hold.
2. Revive with `fly machine start <id> -a <app>`, confirm state flips to `started` in `fly machines list`, then curl the public URL to verify serving.
3. flyctl syntax: positional app names fail on several commands (`fly status <app>`, `fly releases list <app>`) — pass `-a <app>` everywhere.
4. Sprite-side idle suspend is by design (auto-wakes on exec or HTTP) — never confuse it with a stopped Fly *app* machine, which stays down until started.

## Pitfalls

- Pass `-s <sprite-name>` explicitly on every `sprite exec` that runs in a background terminal — background shells don't see the `sprite use` selection and fail with "sprite name required".
- Native-path rule applies to `sprite.exe`: run it with `~/bin/sprite.exe` from bash, pass remote paths verbatim; sprite-side paths are Linux.
- `gh repo fork` fails with "Name already exists" if an empty placeholder repo occupies the name, and renaming needs `gh api -X PATCH repos/OWNER/REPO -f name=NEW` (some gh versions lack `--rename`); deleting a repo needs the `delete_repo` scope via interactive `gh auth refresh` — prefer rename-aside + fork now, delete later.

## User preferences

- No logs, caches, worktrees, duplicate, or stale code in anything pushed to GitHub — verify the tree is clean before any push; fork instead of pushing when content is identical to upstream.
- Germ's fork org: `gjl305-sketch`.
