#!/usr/bin/env python3
"""Generate safe frontend and backend environment contracts."""

from __future__ import annotations

import argparse
import sys
import tomllib
from pathlib import Path

from generator_support import process_files

ROOT = Path(__file__).resolve().parents[4]


def load_config(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def contracts(config: dict) -> dict[Path, str]:
    adapter = config["persistence"]["adapter"]
    mode = config["persistence"]["mode"]
    provisioning = config["persistence"]["provisioning"]
    frontend = """# Public frontend environment contract; never place server secrets here.
VITE_API_BASE_URL=http://localhost:8000
"""
    backend_lines = [
        "# Backend environment contract; real secrets belong in the uncommitted .env file.",
        "APP_ENV=development",
        "HOST=0.0.0.0",
        "PORT=8000",
        "LOG_LEVEL=INFO",
        "CORS_ORIGINS=http://localhost:5173",
        f"PERSISTENCE_ADAPTER={adapter}",
        f"PERSISTENCE_PROVISIONING={provisioning}",
    ]
    if adapter == "sqlite":
        driver = "sqlite+aiosqlite" if mode == "async" else "sqlite"
        backend_lines.append(f"DATABASE_URL={driver}:///./data/app.db")
    elif adapter != "none":
        backend_lines.extend(
            [
                "# Set a driver-specific connection URL in backend/.env.",
                "DATABASE_URL=",
            ]
        )
    return {
        ROOT / ".env.example": """# Docker Compose host settings; copy to .env for local overrides.
FRONTEND_PORT=8080
BACKEND_PORT=8000
APP_ENV=production
VITE_API_BASE_URL=
PERSISTENCE_ADAPTER=sqlite
DATABASE_URL=sqlite:///./data/app.db
""",
        ROOT / "frontend/.env.example": frontend,
        ROOT / "backend/.env.example": "\n".join(backend_lines) + "\n",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--config", default="project.config.toml")
    args = parser.parse_args()
    selected = "apply" if args.apply else "dry-run" if args.dry_run else "check"
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT / config_path
    try:
        expected = contracts(load_config(config_path))
    except (OSError, KeyError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to build environment contract: {exc}")
        return 2

    return process_files(expected, ROOT, selected, args.force)


if __name__ == "__main__":
    sys.exit(main())
