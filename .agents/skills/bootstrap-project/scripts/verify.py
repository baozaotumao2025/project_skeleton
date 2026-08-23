#!/usr/bin/env python3
"""Verify generated contracts and optionally write a machine-readable readiness report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SCRIPT_DIR = Path(__file__).resolve().parent


def command_check(name: str, command: list[str]) -> dict:
    result = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, check=False
    )
    return {
        "name": name,
        "passed": result.returncode == 0,
        "returncode": result.returncode,
        "output": (result.stdout + result.stderr)[-4000:],
    }


def file_check(name: str, passed: bool, output: str = "") -> dict:
    return {
        "name": name,
        "passed": passed,
        "returncode": 0 if passed else 1,
        "output": output,
    }


def env_is_safe(path: Path) -> bool:
    if not path.exists():
        return True
    lines = [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return all(line.startswith("#") for line in lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="project.config.toml")
    parser.add_argument("--report")
    args = parser.parse_args()
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT / config_path
    try:
        with config_path.open("rb") as handle:
            config = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to load configuration: {exc}")
        return 2

    scripts = [
        "init_structure.py",
        "init_manifests.py",
        "init_repository.py",
        "init_frontend.py",
        "init_backend.py",
        "init_environment.py",
        "init_persistence.py",
        "init_health_slice.py",
    ]
    if config["container"]["enabled"]:
        scripts.append("init_containers.py")
    checks = [
        command_check(
            "configuration",
            [sys.executable, str(SCRIPT_DIR / "validate_config.py"), str(config_path)],
        )
    ]
    checks.extend(
        command_check(
            script.removeprefix("init_").removesuffix(".py").replace("_", " "),
            [
                sys.executable,
                str(SCRIPT_DIR / script),
                "--check",
                "--config",
                str(config_path),
            ],
        )
        for script in scripts
    )
    package_manager = config["frontend"]["package_manager"]
    frontend_lock = {
        "pnpm": "pnpm-lock.yaml",
        "npm": "package-lock.json",
        "yarn": "yarn.lock",
    }[package_manager]
    checks.extend(
        [
            file_check("backend lock", (ROOT / "backend/uv.lock").is_file()),
            file_check("frontend lock", (ROOT / f"frontend/{frontend_lock}").is_file()),
            file_check("frontend real env absent", env_is_safe(ROOT / "frontend/.env")),
            file_check("backend real env absent", env_is_safe(ROOT / "backend/.env")),
        ]
    )

    ready = all(check["passed"] for check in checks)
    report = {"ready_for_first_feature": ready, "checks": checks}
    for check in checks:
        print(f"{'PASS' if check['passed'] else 'FAIL'}: {check['name']}")
    if args.report:
        report_path = Path(args.report)
        if not report_path.is_absolute():
            report_path = ROOT / report_path
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"REPORT: {report_path}")
    print(f"READY_FOR_FIRST_FEATURE={'true' if ready else 'false'}")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
