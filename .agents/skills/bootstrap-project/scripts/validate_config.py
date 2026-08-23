#!/usr/bin/env python3
"""Validate the bootstrap configuration without changing the repository."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import tomllib

ALLOWED = {
    "frontend.framework": {"react"},
    "frontend.language": {"javascript", "typescript"},
    "frontend.package_manager": {"npm", "pnpm", "yarn"},
    "backend.dependency_manager": {"uv"},
    "persistence.mode": {"sync", "async", "not-applicable"},
    "persistence.provisioning": {"embedded", "compose", "external", "none"},
}

REQUIRED = {
    "project": ("name",),
    "frontend": (
        "framework",
        "framework_version",
        "vite_version",
        "language",
        "package_manager",
        "node_version",
    ),
    "backend": ("python_version", "dependency_manager"),
    "api": ("prefix",),
    "persistence": ("adapter", "mode", "migration_tool", "provisioning"),
    "quality": ("lint", "type_check", "unit_test", "integration_test"),
    "container": ("enabled",),
}


def load(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def validate(config: dict) -> list[str]:
    errors: list[str] = []
    for section, keys in REQUIRED.items():
        value = config.get(section)
        if not isinstance(value, dict):
            errors.append(f"missing table [{section}]")
            continue
        for key in keys:
            if key not in value or value[key] in (None, ""):
                errors.append(f"missing value {section}.{key}")

    for dotted, allowed in ALLOWED.items():
        section, key = dotted.split(".", 1)
        value = config.get(section, {}).get(key)
        if value is not None and value not in allowed:
            errors.append(f"{dotted} must be one of: {', '.join(sorted(allowed))}")

    name = config.get("project", {}).get("name")
    if name == "replace-me":
        errors.append("project.name must replace the example value")

    for key in ("framework_version", "vite_version"):
        value = config.get("frontend", {}).get(key)
        if isinstance(value, str) and not re.fullmatch(
            r"[0-9]+\.[0-9]+\.[0-9]+", value
        ):
            errors.append(f"frontend.{key} must be a semantic version such as 19.1.0")

    prefix = config.get("api", {}).get("prefix")
    if isinstance(prefix, str) and not prefix.startswith("/"):
        errors.append("api.prefix must start with '/'")
    for side in ("frontend", "backend"):
        if "api_prefix" in config.get(side, {}):
            errors.append(f"legacy {side}.api_prefix is not allowed; use api.prefix")

    persistence = config.get("persistence", {})
    for key in ("adapter", "migration_tool"):
        value = persistence.get(key)
        if value == "replace-me":
            errors.append(f"persistence.{key} must be selected explicitly")
        elif isinstance(value, str) and not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value):
            errors.append(f"persistence.{key} must be a lowercase identifier")
    if persistence.get("mode") == "replace-me":
        errors.append("persistence.mode must be selected explicitly")
    if persistence.get("adapter") == "none":
        if persistence.get("migration_tool") != "none":
            errors.append(
                "persistence.migration_tool must be 'none' when adapter is 'none'"
            )
        if persistence.get("mode") != "not-applicable":
            errors.append(
                "persistence.mode must be 'not-applicable' when adapter is 'none'"
            )
        if persistence.get("provisioning") != "none":
            errors.append(
                "persistence.provisioning must be 'none' when adapter is 'none'"
            )
    elif (
        persistence.get("adapter") == "sqlite"
        and persistence.get("provisioning") != "embedded"
    ):
        errors.append("sqlite requires persistence.provisioning = 'embedded'")
    elif persistence.get("provisioning") == "none":
        errors.append("non-none adapters cannot use persistence.provisioning = 'none'")
    if persistence.get("migration_tool") == "alembic" and persistence.get(
        "adapter"
    ) not in {
        "sqlite",
        "postgres",
        "postgresql",
        "mysql",
        "mariadb",
    }:
        errors.append("alembic requires a supported relational persistence adapter")

    for section in ("quality", "container"):
        for key, value in config.get(section, {}).items():
            if not isinstance(value, bool):
                errors.append(f"{section}.{key} must be a boolean")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("config", nargs="?", default="project.config.toml")
    args = parser.parse_args()
    path = Path(args.config)
    if not path.is_file():
        print(f"ERROR: configuration not found: {path}")
        return 2
    try:
        config = load(path)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to read configuration: {exc}")
        return 2
    errors = validate(config)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK: {path} is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
