#!/usr/bin/env python3
"""Plan and orchestrate deterministic project bootstrap stages."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from approve_config import ApprovalError, require_approval

ROOT = Path(__file__).resolve().parents[4]
SCRIPT_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Stage:
    name: str
    command: list[str] | None
    cwd: Path
    execute: bool = True


def run(command: list[str], cwd: Path = ROOT) -> int:
    print("+", " ".join(command), flush=True)
    return subprocess.run(command, cwd=cwd, check=False).returncode


def load_config(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def frontend_check_command(package_manager: str) -> list[str]:
    if package_manager == "npm":
        return ["npm", "ls", "--depth=0"]
    if package_manager == "yarn":
        return ["yarn", "list", "--depth=0"]
    return ["pnpm", "list", "--depth", "0"]


def plan(
    config: dict, mode: str, config_path: Path, force: bool = False
) -> list[Stage]:
    package_manager = config["frontend"]["package_manager"]
    python_version = config["backend"]["python_version"]
    apply_mode = mode == "apply"
    check_mode = mode == "check"
    planned_apply = mode in {"apply", "dry-run"}
    generator_args = [f"--{mode}", "--config", str(config_path)]
    if apply_mode and force:
        generator_args.append("--force")

    stages = [
        Stage(
            "1-project-structure",
            [sys.executable, str(SCRIPT_DIR / "init_structure.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "2-toolchain-manifests",
            [sys.executable, str(SCRIPT_DIR / "init_manifests.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "2-repository-contracts",
            [sys.executable, str(SCRIPT_DIR / "init_repository.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "2-frontend-configuration",
            [sys.executable, str(SCRIPT_DIR / "init_frontend.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "2-backend-configuration",
            [sys.executable, str(SCRIPT_DIR / "init_backend.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "2-environment-contract",
            [sys.executable, str(SCRIPT_DIR / "init_environment.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "2-persistence-configuration",
            [sys.executable, str(SCRIPT_DIR / "init_persistence.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "2-backend-python",
            ["uv", "python", "pin", python_version]
            if planned_apply
            else ["uv", "python", "find", python_version],
            ROOT / "backend",
            apply_mode or check_mode,
        ),
        Stage(
            "2-backend-sync",
            ["uv", "sync"] if planned_apply else ["uv", "lock", "--check"],
            ROOT / "backend",
            apply_mode or check_mode,
        ),
        Stage(
            "3-frontend-sync",
            [package_manager, "install"]
            if planned_apply
            else frontend_check_command(package_manager),
            ROOT / "frontend",
            apply_mode or check_mode,
        ),
        Stage(
            "5-health-slice",
            [sys.executable, str(SCRIPT_DIR / "init_health_slice.py"), *generator_args],
            ROOT,
        ),
        Stage(
            "5-container-configuration",
            [sys.executable, str(SCRIPT_DIR / "init_containers.py"), *generator_args],
            ROOT,
        ),
    ]

    migration_tool = config["persistence"]["migration_tool"]
    if migration_tool == "alembic":
        migration_command = (
            ["uv", "run", "alembic", "upgrade", "head"]
            if planned_apply
            else ["uv", "run", "--locked", "--no-sync", "alembic", "current"]
        )
        stages.append(
            Stage(
                "6-migrations",
                migration_command,
                ROOT / "backend",
                apply_mode or check_mode,
            )
        )
    elif migration_tool != "none":
        stages.append(Stage("6-migrations", None, ROOT / "backend"))

    if config["quality"]["lint"]:
        backend_lint = ["uv", "run", "ruff", "check", "."]
        if check_mode:
            backend_lint = ["uv", "run", "--locked", "--no-sync", "ruff", "check", "."]
        stages.extend(
            [
                Stage(
                    "7-backend-lint",
                    backend_lint,
                    ROOT / "backend",
                    apply_mode or check_mode,
                ),
                Stage(
                    "7-frontend-lint",
                    [package_manager, "run", "lint"],
                    ROOT / "frontend",
                    apply_mode or check_mode,
                ),
            ]
        )
    if config["quality"]["type_check"]:
        backend_type_check = ["uv", "run", "mypy", "src"]
        if check_mode:
            backend_type_check = ["uv", "run", "--locked", "--no-sync", "mypy", "src"]
        stages.extend(
            [
                Stage(
                    "7-backend-type-check",
                    backend_type_check,
                    ROOT / "backend",
                    apply_mode or check_mode,
                ),
                Stage(
                    "7-frontend-type-check",
                    [package_manager, "run", "typecheck"],
                    ROOT / "frontend",
                    apply_mode or check_mode,
                ),
            ]
        )
    if config["quality"]["unit_test"] or config["quality"]["integration_test"]:
        backend_test = ["uv", "run", "pytest"]
        if check_mode:
            backend_test = ["uv", "run", "--locked", "--no-sync", "pytest"]
        stages.extend(
            [
                Stage(
                    "7-backend-test",
                    backend_test,
                    ROOT / "backend",
                    apply_mode or check_mode,
                ),
                Stage(
                    "7-frontend-test",
                    [package_manager, "run", "test"],
                    ROOT / "frontend",
                    apply_mode or check_mode,
                ),
            ]
        )
    if config["container"]["enabled"]:
        stages.append(
            Stage(
                "8-containers",
                ["docker", "compose", "config", "--quiet"],
                ROOT,
                apply_mode or check_mode,
            )
        )
    verify_command = [
        sys.executable,
        str(SCRIPT_DIR / "verify.py"),
        "--config",
        str(config_path),
    ]
    if planned_apply:
        verify_command.extend(["--report", ".bootstrap/bootstrap-report.json"])
    stages.append(
        Stage(
            "9-final-verification",
            verify_command,
            ROOT,
            execute=apply_mode or check_mode,
        )
    )
    return stages


def main() -> int:
    parser = argparse.ArgumentParser()
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument("--check", action="store_true")
    mode_group.add_argument("--dry-run", action="store_true")
    mode_group.add_argument("--apply", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--config", default="project.config.toml")
    args = parser.parse_args()
    selected = "apply" if args.apply else "dry-run" if args.dry_run else "check"

    if selected == "apply" and not args.force:
        print("ERROR: --apply requires --force after --dry-run has been reviewed")
        return 2

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT / config_path
    print("PREFLIGHT: validating project decisions", flush=True)
    validation = run(
        [sys.executable, str(SCRIPT_DIR / "validate_config.py"), str(config_path)]
    )
    if validation:
        return validation

    if selected == "apply":
        try:
            require_approval(ROOT, config_path)
        except ApprovalError as exc:
            print(f"ERROR: {exc}")
            return 4

    stages = plan(load_config(config_path), selected, config_path, args.force)
    print(f"MODE: {selected}", flush=True)
    if selected == "check":
        print(
            "SCOPE: exact pre-feature bootstrap baseline; after business development "
            "use spec-workflow setup check plus project verify scripts",
            flush=True,
        )
    for stage in stages:
        if stage.command is None:
            print(f"MANUAL-GATE: {stage.name}", flush=True)
            print(f"ERROR: unresolved manual gate: {stage.name}")
            return 3
        label = "STAGE" if stage.execute else "WOULD-RUN"
        location = stage.cwd.relative_to(ROOT) or "."
        print(
            f"{label}: {stage.name} ({location}) :: {' '.join(stage.command)}",
            flush=True,
        )
        if not stage.execute:
            continue
        result = run(stage.command, stage.cwd)
        if result:
            print(f"ERROR: stage failed: {stage.name}")
            return result
    return 0


if __name__ == "__main__":
    sys.exit(main())
