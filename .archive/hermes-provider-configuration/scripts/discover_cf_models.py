#!/usr/bin/env python3
"""
discover_cf_models.py — List all Workers AI models available on a Cloudflare account.

Usage:
  python discover_cf_models.py [--account-id ID] [--token TOKEN] [--filter TEXT] [--chat-only]

Reads from ~/.hermes/.env by default (CLOUDFLARE_ACCOUNT_ID + CLOUDFLARE_API_TOKEN).
Filters to chat-capable models by default. Use --all to see every model.

Output: sorted list of model IDs grouped by family. Exits 0 on success, 1 on auth/curl error.
"""
import argparse, os, sys, json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ENV_PATH = Path.home() / "AppData" / "Local" / "hermes" / ".env"

def load_env():
    env = {}
    if not ENV_PATH.exists():
        return env
    for line in ENV_PATH.read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env

def fetch_models(account_id, token):
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/models/search?per_page=100"
    req = Request(url, headers={"Authorization": f"Bearer {token}"})
    with urlopen(req, timeout=15) as resp:
        return json.loads(resp.read()).get("result", [])

def is_chat_capable(model):
    name = model.get("name", "").lower()
    task = (model.get("task") or {}).get("name", "").lower()
    if "embedding" in name or "embed" in name:
        return False
    if "vision" in name and "instruct" not in name:
        return False
    if "guard" in name:
        return False
    if task in ("text-generation", "text-to-text", "chat", ""):
        return True
    return False

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--account-id", help="Cloudflare account ID (32 hex)")
    p.add_argument("--token", help="Cloudflare API token (cfat_... or 40 hex)")
    p.add_argument("--filter", help="Substring to filter model names")
    p.add_argument("--chat-only", action="store_true", default=True, help="Only chat/text models")
    p.add_argument("--all", action="store_true", help="Show all models (including embeddings)")
    args = p.parse_args()

    env = load_env()
    account_id = args.account_id or env.get("CLOUDFLARE_ACCOUNT_ID")
    token = args.token or env.get("CLOUDFLARE_API_TOKEN")
    if not account_id or not token:
        print("ERROR: CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN required (env or flags)", file=sys.stderr)
        sys.exit(1)

    try:
        models = fetch_models(account_id, token)
    except HTTPError as e:
        print(f"ERROR: HTTP {e.code}: {e.read().decode()[:200]}", file=sys.stderr)
        sys.exit(1)

    chat_only = not args.all
    if args.filter:
        models = [m for m in models if args.filter.lower() in m.get("name", "").lower()]
    if chat_only:
        models = [m for m in models if is_chat_capable(m)]

    models.sort(key=lambda m: m.get("name", ""))

    print(f"Found {len(models)} model(s) on account {account_id[:8]}...")
    if not models:
        print("(none matched filter)")
        return
    print()

    families = {}
    for m in models:
        name = m.get("name", "")
        family = name.split("/")[0] if "/" in name else "other"
        families.setdefault(family, []).append(name)

    for family, names in sorted(families.items()):
        print(f"## {family}  ({len(names)} models)")
        for n in names:
            print(f"  {n}")
        print()

if __name__ == "__main__":
    main()
