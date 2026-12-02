---
name: repo-authority-verification
description: "Use before deploying or migrating between Git repos."
---

# Repository authority verification

## When to Use

Any time a task says which repository is authoritative, any time two repos
could contain the same app, and always before a deploy whose source is named
only in documentation. Two repos each claiming authority over the other is the
normal case, not an anomaly.

## Core rule: provenance is not authority

A hash match tells you what is *running*. The owner tells you what *should*
run. When they conflict: state the conflict in one line with the evidence, then
follow the owner's designation. Never silently substitute one for the other, and
never let a technical finding quietly override an explicit decision.

Report the evidence ONCE and then stop re-litigating it. Re-deriving the same
hash comparison after the owner has already answered is the failure mode here:
the finding is then cited as a reason to keep asking, which reads as arguing
with the decision rather than reporting on it. Once the owner has designated the
repo, the hash becomes a *deployment verification* target — compare after the
deploy to confirm the source moved — not a reason to reopen the question.

Corollary: if the evidence contradicts the owner's choice, say so in one line,
then execute. A correct technical finding delivered as a one-line caveat is
valuable; the same finding repeated across three turns becomes an obstacle.

```
curl -s https://<host>/api/health | grep -o '"<sha-field>":"[a-f0-9]*"'
python -c "import hashlib;print(hashlib.sha256(open('<entrypoint>', 'rb').read()).hexdigest())"
```

Compare that hash against **every** candidate tree — each branch, each mirror
copy. A match names the build source independent of any doc.

## The build context is the deploy source, not the Dockerfile's location

`--dockerfile` names a file; it does **not** set the build context. A `COPY`
path inside a Dockerfile resolves against the context, so running from the repo
root with `--dockerfile hub/Dockerfile.fib` transfers the whole root, ignores
the nested Dockerfile, and fails at the first `COPY` on a path that only
exists one level down. Watch for the tell-tale `ignoring .../Dockerfile, and
using .../hub/Dockerfile.fib (from <config>)` line — the config's own
`dockerfile` key is honoured while the context still points at the cwd.

Fix: `cd` into the context directory and use paths relative to it. Then write
the working command into the repo's own agent docs — the first attempt will
otherwise be repeated by the next agent.

## Classify before you migrate anything

Once the destination copy is chosen, do not bulk-copy the tree. Walk the
runtime surface and split it three ways, because a mirror tree is mostly
things that must never move:

- **Recover** — legacy-newer runtime files. Size delta is the cheap screen
  (positive = legacy is bigger), but confirm the direction with content:
  extract route strings and symbol defs from both sides and diff the sets.
  A route or function present only in legacy is the actual work item; name
  them in the report.
- **Keep** — files already newer in the destination. Migrating these would
  be a silent regression, and they are usually the majority. Report the count
  so the owner sees that a copy was NOT taken.
- **Exclude, by category** — runtime state and archives (sqlite, `state - Copy`,
  lock files, logs, zips) which would clobber production volumes; local-machine
  launchers and schedulers; one-time repair scripts that are unsafe to re-run;
  secret-adjacent config helpers; docs and tests. Excluding state is not
  tidiness, it is preventing a production data overwrite.

Resolve the import graph of the files being recovered before pushing —
recovering code whose dependencies stay behind yields an app that boots and
then 500s on first use.

## Migrated code may not run in the destination

A test or script that moved into a repo with different module semantics can
fail before it asserts anything, and a test that cannot run is worse than an
absent one — it looks like coverage. The usual trigger is `"type": "module"`
in a root `package.json` making every `require()`-based `.js` in the tree an ES
module. Rename those to `.cjs` and run the suites from the destination before
pushing, not only in the source tree where they passed.

## When to stop and ask

```bash
git ls-remote --heads origin
```

A documented branch absent from the remote makes the whole document
unactionable, and following it sends the work to the wrong tree. This is the
single highest-cost failure in repo-confusion work: it silently invalidates
every other instruction in the same file.

## Two copies of the same app

A repo can hold the app at root AND under a subdirectory that is the real
build context. Before migrating anything:

1. List both copies and look for the server entrypoint (any file-listing tool
   works — this is usually a shell session). The copy *with* it is the build
   context; the one without is frontend-only.
2. Compare surfaces, never sizes. Different byte counts usually just mean one
   side is newer:
   ```python
   import re
   def bindings(p):
       s = open(p, encoding='utf-8', errors='replace').read()
       return set(m.group(1) for m in re.finditer(r"\{\{\s*([A-Za-z_][\w.]*)", s))
   a, b = bindings('A/index.html'), bindings('B/index.html')
   print("only in A:", sorted(a - b)[:40] or "NONE")
   print("only in B:", sorted(b - a)[:40] or "NONE")
   ```
   Both `NONE` means neither side holds unique functionality and a large diff is
   just recency — overwriting is safe. Any non-empty result is real
   functionality at risk: stop and read those lines.
3. Cherry-pick into the wrong copy conflicts. `git cherry-pick --abort`, then
   delete the untracked leftovers the failed pick left (`git status --porcelain`
   → `rm` the `??` paths) so the tree is pristine `HEAD` before retrying against
   the other copy. Leave the tree exactly as found if you cannot proceed.

## When to stop and ask

Stop before the irreversible step — the merge, the push, the deploy — when the
destination is genuinely ambiguous, and present the audited facts plus the
options. A stopped turn with a decision-ready question beats a wrong deploy.
Do not stall on anything discoverable with a tool first.

## Proving a fix instead of asserting it

- **Verify the check can fail.** Reintroduce the defect, watch the assertion
  fail, restore. A gate that cannot fail is worse than no gate.
- **Read the browser's own error source.** A bare error list with no URL is not
  a diagnosis; capture the network/stack entry, which may name the cause in one
  run after two wrong guesses.
- **Isolate by stage.** Count symptoms after each step to tell a base-app defect
  from a feature defect instead of inferring from the symptom.
- **Structural vs behavioural.** A structural gate catches the shape that broke
  (a forbidden attribute, a missing teardown); a functional run proves the app
  still works. Both are needed, and each says which it is.
