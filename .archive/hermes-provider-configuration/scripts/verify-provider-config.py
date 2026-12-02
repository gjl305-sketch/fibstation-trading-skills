#!/usr/bin/env python3
"""
Verify Hermes provider configuration across all profiles.

Usage:
    python verify-provider-config.py [--profile default] [--provider omniroute]
"""

import argparse
import os
import sys
import yaml

def load_profile_config(profile_name):
    """Load and parse a Hermes profile config.yaml"""
    config_path = os.path.expanduser(
        f"~/.hermes/profiles/{profile_name}/config.yaml"
    )
    if not os.path.exists(config_path):
        return None, f"Config not found: {config_path}"
    
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f), None
    except yaml.YAMLError as e:
        return None, f"YAML parse error: {e}"

def check_model_catalog(config, provider_id):
    """Check if provider exists in model_catalog"""
    catalog = config.get('model_catalog', {})
    if not catalog.get('enabled', False):
        return False, "model_catalog.enabled is false"
    
    providers = catalog.get('providers', {})
    if provider_id not in providers:
        return False, f"Provider '{provider_id}' not in model_catalog.providers"
    
    provider = providers[provider_id]
    required = ['name', 'base_url', 'models']
    for field in required:
        if field not in provider:
            return False, f"Missing required field: {field}"
    
    return True, f"OK: {provider['name']} at {provider['base_url']}"

def check_active_model(config):
    """Check active model configuration"""
    model = config.get('model', {})
    return {
        'provider': model.get('provider'),
        'base_url': model.get('base_url'),
        'default': model.get('default')
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', default='default', help='Profile name')
    parser.add_argument('--provider', default='omniroute', help='Provider ID to check')
    parser.add_argument('--all-profiles', action='store_true', help='Check all profiles')
    args = parser.parse_args()
    
    profiles = [args.profile]
    if args.all_profiles:
        base = os.path.expanduser("~/.hermes/profiles/")
        profiles = [d for d in os.listdir(base) 
                   if os.path.isdir(os.path.join(base, d))]
    
    all_ok = True
    for profile in profiles:
        print(f"\n=== Profile: {profile} ===")
        config, err = load_profile_config(profile)
        if err:
            print(f"  ❌ {err}")
            all_ok = False
            continue
        
        # Check model_catalog
        ok, msg = check_model_catalog(config, args.provider)
        status = "✅" if ok else "❌"
        print(f"  {status} model_catalog.{args.provider}: {msg}")
        if not ok:
            all_ok = False
        
        # Show active model config
        active = check_active_model(config)
        print(f"  Active model: provider={active['provider']}, base_url={active['base_url'] or '(default)'}, default={active['default']}")
    
    if args.all_profiles:
        print(f"\n{'All checks passed' if all_ok else 'Some checks failed'}")
    
    return 0 if all_ok else 1

if __name__ == '__main__':
    sys.exit(main())