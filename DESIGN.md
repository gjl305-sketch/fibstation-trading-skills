---
name: Fib Station Trading Skills
---

## Overview

This library supplies agent instructions and documentation. Its user-facing surfaces are skill discovery, skill instructions and the explanations agents derive from them.

## Agent outputs

Use portable text structure and concise names and descriptions. State prerequisites before execution. Include provenance and versions for material sources. Use explicit units, observation times and readable status labels. Preserve the host's tool permissions and account identity.

Keep examples synthetic or public. Escalation and confirmation follow the host's authority. A skill can provide advice within the current permission. A shared skill does not authorize account access or orders.

## Development

When reviewing sample visual outputs, use the host application's current design guidance. For sanitized development design work, see the [Google Labs Stitch skill source](https://github.com/google-labs-code/stitch-skills/tree/74b8bcf98757c27ba6038f08e79ce5c901c11f71) and [DESIGN.md format](https://stitch.google.com/docs/design-md/specification). Keep development-only guidance separate from the distributable trading skill catalog.
