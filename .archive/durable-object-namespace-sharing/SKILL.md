---
name: durable-object-namespace-sharing
description: "CF token lacks Scripts Write scope; share DO namespaces."
category: devops
---

# Durable Object Namespace Sharing (Session 2026-07-31)

## Problem
CF API token with Scripts Edit but not Scripts Write scope causes:
- Error 10061 ("Cannot create binding for class X...")
- Error 10405 ("Method not allowed for this authentication scheme")

Token works for `wrangler deploy` (uploads script) but fails on `wrangler migrate deploy` (applies DO migrations).

## Fix: Share an Existing DO Namespace
Reference another Worker's DO class via `script_name` binding in `wrangler.jsonc`:

```json
{
  "durable_objects": {
    "bindings": [
      {
        "name": "SHARED_AGENT",
        "class_name": "MoomooThinkAgent",
        "script_name": "moomoo-agent"
      }
    ]
  }
}
```

Then update your worker's `Env` interface to declare it as `SHARED_AGENT: DurableObjectNamespace`.

## Account: `b81f9a757027f0df00c6826eced73c8c`
Existing Workers: `fibstation`, `hermes-trading-2-0`, `jprofit-quantum-nexus`, `moomoo-agent`
Shared DO class: `moomoo-agent_MoomooThinkAgent`
