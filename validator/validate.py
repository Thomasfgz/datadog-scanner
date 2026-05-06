"""
Datadog Scanner — post-generation validator.
Checks generated files against the standards defined in config/standards.yaml.
Run before any PR is created. Returns 0 on pass, 1 on failure.

Usage:
  python validator/validate.py path/to/service.datadog.yaml
  python validator/validate.py --env-vars DD_SERVICE=my-service DD_ENV=prod ...
"""
import re
import sys
import yaml
from pathlib import Path

CONFIG_DIR = Path(__file__).parent.parent / "config"


def load_standards() -> dict:
    with open(CONFIG_DIR / "standards.yaml") as f:
        return yaml.safe_load(f)


def check_value(value: str, rules: dict, field_name: str) -> list[str]:
    errors = []
    if not value:
        if rules.get("required"):
            errors.append(f"  MISSING: {field_name} is required but not set")
        return errors

    # Reject unfilled placeholders
    if re.search(r"<[^>]+>|TODO|FIXME|PLACEHOLDER", value):
        errors.append(f"  PLACEHOLDER: {field_name}='{value}' contains an unfilled placeholder")
        return errors

    if "allowed" in rules and rules["allowed"]:
        if value not in rules["allowed"]:
            errors.append(f"  INVALID: {field_name}='{value}' not in allowed values: {rules['allowed']}")

    if "pattern" in rules and rules["pattern"]:
        if not re.match(rules["pattern"], value):
            errors.append(f"  PATTERN: {field_name}='{value}' does not match required pattern: {rules['pattern']}")

    if "prefix" in rules and rules["prefix"]:
        if not value.startswith(rules["prefix"]):
            errors.append(f"  PREFIX: {field_name}='{value}' must start with '{rules['prefix']}'")

    return errors


def validate_service_catalog(catalog: dict, standards: dict) -> list[str]:
    errors = []
    tags_config = standards.get("tags", {})

    # Check dd-service
    service = catalog.get("dd-service", "")
    service_rules = tags_config.get("service", {})
    errors += check_value(service, service_rules, "dd-service")

    # Check team
    team = catalog.get("team", "")
    team_rules = tags_config.get("team", {})
    errors += check_value(team, team_rules, "team")

    # Check catalog tags list
    raw_tags = catalog.get("tags", []) or []
    tag_map = {}
    for t in raw_tags:
        if ":" in t:
            k, v = t.split(":", 1)
            tag_map[k.strip()] = v.strip()

    # Required tags must appear in the tags list
    for tag_name, rules in tags_config.items():
        if not rules.get("required"):
            continue
        if tag_name in ("service",):
            continue  # checked via dd-service field above
        val = tag_map.get(tag_name, "")
        errors += check_value(val, rules, f"tags.{tag_name}")

    return errors


def validate_env_vars(env_vars: dict, standards: dict) -> list[str]:
    errors = []
    tags_config = standards.get("tags", {})
    prefix = tags_config.get("service", {}).get("prefix", "")

    if "DD_SERVICE" in env_vars:
        val = env_vars["DD_SERVICE"]
        if not val.startswith("$"):  # allow CI variable references
            errors += check_value(val, tags_config.get("service", {}), "DD_SERVICE")

    if "DD_ENV" in env_vars:
        val = env_vars["DD_ENV"]
        if not val.startswith("$"):
            errors += check_value(val, tags_config.get("env", {}), "DD_ENV")

    required_vars = ["DD_SERVICE", "DD_ENV", "DD_VERSION", "DD_TAGS"]
    for var in required_vars:
        if var not in env_vars:
            errors.append(f"  MISSING: {var} is required but not set")

    return errors


def main():
    standards = load_standards()
    errors = []
    passed = True

    if len(sys.argv) < 2:
        print("Usage: validate.py <service.datadog.yaml>")
        sys.exit(1)

    target = sys.argv[1]
    with open(target) as f:
        catalog = yaml.safe_load(f)

    errors = validate_service_catalog(catalog, standards)

    if errors:
        passed = False
        print(f"❌ Validation FAILED — {len(errors)} issue(s) in {target}:")
        for e in errors:
            print(e)
        sys.exit(1)
    else:
        print(f"✅ Validation passed — {target} meets standards")
        sys.exit(0)


if __name__ == "__main__":
    main()
