#!/usr/bin/env python3
"""Install or verify project-local OpenSpec workflow entrypoints."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from approve_config import ApprovalError, require_approval

SKILL_DIR = Path(__file__).resolve().parents[1]
ASSETS = SKILL_DIR / "assets"
CONFIG_NAME = "spec-workflow.config.toml"
START = "<!-- SPEC_WORKFLOW_SETUP_START -->"
END = "<!-- SPEC_WORKFLOW_SETUP_END -->"
SCRIPT_TEMPLATES = {
    "scripts/spec-approval.py": "spec-approval.py.tmpl",
    "scripts/verify.sh": "verify.sh.tmpl",
    "scripts/verify-secrets.sh": "verify-secrets.sh.tmpl",
    "scripts/verify-delivery.sh": "verify-delivery.sh.tmpl",
    "scripts/archive-check.sh": "archive-check.sh.tmpl",
}
REQUIRED_SKILLS = (
    "spec-to-api-contract",
    "spec-to-environment-contract",
    "secret-delivery-safety",
    "tdd-engineering-workflow",
    "project-documentation",
    "delivery-verification",
)


class InstallError(RuntimeError):
    pass


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_config(root: Path) -> dict:
    path = root / CONFIG_NAME
    if not path.is_file():
        raise InstallError(f"missing {CONFIG_NAME}; run --init-config and review it")
    try:
        config = tomllib.loads(read_text(path))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise InstallError(f"invalid {CONFIG_NAME}: {exc}") from exc

    expected = {
        "version": int,
        "paths": dict,
        "commands": dict,
        "delivery": dict,
    }
    if set(config) != set(expected):
        raise InstallError(f"{CONFIG_NAME} sections must be exactly {sorted(expected)}")
    for key, kind in expected.items():
        if not isinstance(config[key], kind):
            raise InstallError(f"{key} must be {kind.__name__}")
    if config["version"] != 1:
        raise InstallError("unsupported workflow config version; expected 1")

    required = {
        "paths": {"backend", "frontend"},
        "commands": {
            "backend_test",
            "backend_lint",
            "backend_typecheck",
            "frontend_test",
            "frontend_lint",
            "frontend_typecheck",
            "frontend_build",
        },
        "delivery": {
            "compose_file",
            "backend_service",
            "frontend_url",
            "health_path",
            "health_key",
            "health_value",
        },
    }
    for section, keys in required.items():
        actual = set(config[section])
        if actual != keys:
            raise InstallError(
                f"[{section}] keys mismatch; missing={sorted(keys - actual)}, "
                f"extra={sorted(actual - keys)}"
            )
        for key, value in config[section].items():
            if not isinstance(value, str) or not value.strip() or "\n" in value or "\0" in value:
                raise InstallError(f"{section}.{key} must be a non-empty single-line string")

    for key in ("backend", "frontend"):
        validate_relative(config["paths"][key], f"paths.{key}")
    validate_relative(config["delivery"]["compose_file"], "delivery.compose_file")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", config["delivery"]["backend_service"]):
        raise InstallError("delivery.backend_service contains unsupported characters")
    if not re.fullmatch(r"https?://[a-zA-Z0-9.:-]+", config["delivery"]["frontend_url"]):
        raise InstallError("delivery.frontend_url must be a simple http(s) origin")
    if not re.fullmatch(r"/[a-zA-Z0-9_./-]*", config["delivery"]["health_path"]):
        raise InstallError("delivery.health_path must be an absolute URL path")
    for key in ("health_key", "health_value"):
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+", config["delivery"][key]):
            raise InstallError(f"delivery.{key} contains unsupported characters")
    return config


def validate_relative(value: str, name: str) -> None:
    path = Path(value)
    if path.is_absolute() or ".." in path.parts or value in ("", "."):
        raise InstallError(f"{name} must be a project-relative path without '..'")
    if not re.fullmatch(r"[a-zA-Z0-9_./-]+", value):
        raise InstallError(f"{name} contains unsupported characters")


def replacements(config: dict) -> dict[str, str]:
    paths = config["paths"]
    commands = config["commands"]
    delivery = config["delivery"]
    return {
        "@@BACKEND_DIR@@": paths["backend"],
        "@@FRONTEND_DIR@@": paths["frontend"],
        "@@BACKEND_TEST@@": commands["backend_test"],
        "@@BACKEND_LINT@@": commands["backend_lint"],
        "@@BACKEND_TYPECHECK@@": commands["backend_typecheck"],
        "@@FRONTEND_TEST@@": commands["frontend_test"],
        "@@FRONTEND_LINT@@": commands["frontend_lint"],
        "@@FRONTEND_TYPECHECK@@": commands["frontend_typecheck"],
        "@@FRONTEND_BUILD@@": commands["frontend_build"],
        "@@COMPOSE_FILE@@": delivery["compose_file"],
        "@@BACKEND_SERVICE@@": delivery["backend_service"],
        "@@FRONTEND_URL@@": delivery["frontend_url"],
        "@@HEALTH_PATH@@": delivery["health_path"],
        "@@HEALTH_KEY@@": delivery["health_key"],
        "@@HEALTH_VALUE@@": delivery["health_value"],
    }


def render(template: Path, values: dict[str, str]) -> str:
    content = read_text(template)
    for token, value in values.items():
        content = content.replace(token, value)
    if "@@" in content:
        raise InstallError(f"unresolved template token in {template.name}")
    return content


def managed_agents(existing: str) -> str:
    block = read_text(ASSETS / "agents-block.md").rstrip() + "\n"
    start_count = existing.count(START)
    end_count = existing.count(END)
    if start_count != end_count or start_count > 1:
        raise InstallError("AGENTS.md has malformed spec-workflow managed markers")
    if start_count == 1:
        before, rest = existing.split(START, 1)
        _, after = rest.split(END, 1)
        prefix = before.rstrip()
        return (prefix + "\n\n" if prefix else "") + block + after.lstrip("\n")
    prefix = existing.rstrip()
    return (prefix + "\n\n" if prefix else "") + block


def validate_project_facts(root: Path, config: dict) -> None:
    for key in ("backend", "frontend"):
        path = root / config["paths"][key]
        if not path.is_dir():
            raise InstallError(f"configured directory does not exist: {path}")
    compose = root / config["delivery"]["compose_file"]
    if not compose.is_file():
        raise InstallError(f"configured Compose file does not exist: {compose}")
    if not (root / "openspec/config.yaml").is_file():
        raise InstallError("missing openspec/config.yaml; initialize OpenSpec first")
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    for skill in REQUIRED_SKILLS:
        candidates = (
            root / ".agents/skills" / skill / "SKILL.md",
            root / ".codex/skills" / skill / "SKILL.md",
            Path.home() / ".agents/skills" / skill / "SKILL.md",
            codex_home / "skills" / skill / "SKILL.md",
        )
        if not any(path.is_file() for path in candidates):
            raise InstallError(f"required engineering Skill is missing: {skill}")


def install(root: Path, config: dict, *, dry_run: bool, force: bool) -> None:
    if not dry_run:
        try:
            require_approval(root)
        except ApprovalError as exc:
            raise InstallError(str(exc)) from exc
    values = replacements(config)
    for relative, template_name in SCRIPT_TEMPLATES.items():
        target = root / relative
        content = render(ASSETS / template_name, values)
        if target.exists() and not force:
            print(f"PRESERVE {relative}")
            continue
        action = "REPLACE" if target.exists() else "CREATE"
        print(f"{action} {relative}")
        if not dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            target.chmod(target.stat().st_mode | 0o111)

    agents = root / "AGENTS.md"
    existing = read_text(agents) if agents.is_file() else ""
    updated = managed_agents(existing)
    if updated == existing:
        print("UNCHANGED AGENTS.md managed block")
    else:
        print("UPDATE AGENTS.md managed block")
        if not dry_run:
            agents.write_text(updated, encoding="utf-8")


def check(root: Path, config: dict) -> None:
    validate_project_facts(root, config)
    agents = root / "AGENTS.md"
    if not agents.is_file() or read_text(agents).count(START) != 1 or read_text(agents).count(END) != 1:
        raise InstallError("AGENTS.md managed routing block is missing or malformed")
    if managed_agents(read_text(agents)) != read_text(agents):
        raise InstallError("AGENTS.md managed routing block is stale")
    for relative in SCRIPT_TEMPLATES:
        path = root / relative
        if not path.is_file():
            raise InstallError(f"missing project entrypoint: {relative}")
        if not os.access(path, os.X_OK):
            raise InstallError(f"project entrypoint is not executable: {relative}")
    shell_scripts = [path for path in SCRIPT_TEMPLATES if path.endswith(".sh")]
    result = subprocess.run(
        ["bash", "-n", *shell_scripts],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode:
        raise InstallError(f"shell syntax failed: {result.stderr.strip()}")
    for relative in SCRIPT_TEMPLATES:
        if relative.endswith(".py"):
            try:
                compile(read_text(root / relative), relative, "exec")
            except SyntaxError as exc:
                raise InstallError(f"Python syntax failed: {exc}") from exc
    print("OK: spec workflow installation is valid")


def init_config(root: Path) -> None:
    target = root / CONFIG_NAME
    if target.exists():
        raise InstallError(f"refusing to overwrite existing {CONFIG_NAME}")
    shutil.copyfile(ASSETS / "spec-workflow.config.example.toml", target)
    print(f"CREATED {target}; review every value before --apply")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", default=".")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--init-config", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    root = Path(args.project_root).resolve()
    try:
        if args.init_config:
            if args.force:
                raise InstallError("--force cannot be used with --init-config")
            init_config(root)
            return 0
        config = load_config(root)
        validate_project_facts(root, config)
        if args.check:
            check(root, config)
        else:
            install(root, config, dry_run=args.dry_run, force=args.force)
        return 0
    except InstallError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
