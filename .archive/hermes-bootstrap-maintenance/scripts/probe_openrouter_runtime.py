#!/usr/bin/env python3
"""Probe Hermes runtime resolution for OpenRouter (run from repo root or any cwd)."""
import os
import sys

HERMES_HOME = os.environ.get("HERMES_HOME") or os.path.expanduser("~/AppData/Local/hermes")
AGENT = os.path.join(HERMES_HOME, "hermes-agent")
sys.path.insert(0, AGENT)

from dotenv import load_dotenv

load_dotenv(os.path.join(HERMES_HOME, ".env"), override=False)

def main():
    from hermes_cli.runtime_provider import resolve_runtime_provider

    for requested in ("openai", "openrouter", "openai-api"):
        try:
            rt = resolve_runtime_provider(requested=requested, target_model="deepseek/deepseek-v4-flash")
            key = (rt.get("api_key") or "")[:8]
            print(f"{requested} -> {rt.get('provider')} {rt.get('base_url', '')[:48]} key={key}")
        except Exception as e:
            print(f"{requested} ERR {type(e).__name__}: {e}")

    try:
        from agent.auxiliary_client import resolve_provider_client
        import asyncio

        async def smoke():
            c = await resolve_provider_client("openrouter")
            if not c:
                print("chat client missing")
                return
            r = await c.chat.completions.create(
                model="deepseek/deepseek-v4-flash",
                messages=[{"role": "user", "content": "reply OK"}],
                max_tokens=8,
            )
            print("OR_OK", (r.choices[0].message.content or "")[:40])

        asyncio.run(smoke())
    except Exception as e:
        print("chat ERR", type(e).__name__, e)

if __name__ == "__main__":
    main()