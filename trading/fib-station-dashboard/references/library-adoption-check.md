# Adopting a frontend library into a project that may not be able to load it

Trigger: someone links a UI framework, component library, generative-UI or 3D
framework and asks "what can we use to improve the current UI".

## Step 1 — establish what the project can actually load

Do this before naming or rejecting anything:

- Is there a `package.json`? `node_modules`? A bundler config (vite/next/astro)?
  Or is the app served as static files from a Python static server?
- What is the runtime: React, Svelte, vanilla, or a hand-rolled template engine?
- How large is the entry template, and how many bindings does it carry?

If there is no JS toolchain, every framework-dependent library is
**unavailable, not merely unconfigured**. React-, Svelte- and Tailwind-based
libraries are all affected. Recommending one is proposing a rewrite of a live
application — and it must be priced that way, never as a quick phase-1 install.

## Step 2 — classify each candidate into exactly one bucket

| Bucket | Meaning | Verdict wording |
|---|---|---|
| **Rejected** | Wrong language, wrong platform, or needs a migration | "Cannot be added without converting the app" |
| **Viable but costly** | Real benefit, real migration price | Name the benefit, name the cost, still no |
| **Portable idea, no dependency** | Transferable lesson reimplemented natively | "No library; the lesson is X" |

The third bucket is usually the right answer and ships the same day. Ask what the
tool's *hard* problem was, then solve that problem with native platform features
or a few lines.

Concrete transfers that recur: deterministic fixed-timestep animation in place
of a physics engine; a design-token spacing scale in place of a component kit;
a declarative component catalog with schema validation in place of a generative-UI
framework.

## Step 3 — check whether the project already solved it

Before recommending anything, look for partial support of the same concept — a
hand-rolled component catalog, an established spacing scale, a failure latch, a
delegated event pattern. Extend that rather than adopting a library to replace
it, and state plainly how complete the existing version already is. Overwriting
a working 90-line function with a framework to get the same behaviour is a net
loss.

## Step 4 — report the strategic fork, then stop

When the candidates cluster behind one expensive prerequisite (a build step, a
framework migration), that prerequisite IS the decision. Present the fork, state
which branch you recommend and why, and end with the single question that
unblocks it. Do not start migrating a live app on a library question.

