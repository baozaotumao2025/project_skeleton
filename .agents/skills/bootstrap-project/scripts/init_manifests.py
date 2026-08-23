#!/usr/bin/env python3
"""Generate deterministic backend and frontend dependency manifests."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

from generator_support import process_files

ROOT = Path(__file__).resolve().parents[4]


def load_config(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def normalized_name(value: str) -> str:
    name = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return name or "app"


def backend_manifest(config: dict) -> str:
    name = normalized_name(config["project"]["name"])
    python_version = config["backend"]["python_version"]
    persistence = config["persistence"]
    dependencies = [
        '"fastapi>=0.116,<1"',
        '"pydantic-settings>=2.10,<3"',
        '"uvicorn[standard]>=0.35,<1"',
    ]
    adapter = persistence["adapter"]
    mode = persistence["mode"]
    relational_adapters = {"sqlite", "postgres", "postgresql", "mysql", "mariadb"}
    if adapter in relational_adapters:
        dependencies.append('"sqlalchemy>=2.0,<3"')
    if adapter == "sqlite" and mode == "async":
        dependencies.append('"aiosqlite>=0.21,<1"')
    elif adapter in {"postgres", "postgresql"}:
        dependencies.append(
            '"asyncpg>=0.30,<1"' if mode == "async" else '"psycopg[binary]>=3.2,<4"'
        )
    elif adapter in {"mysql", "mariadb"}:
        dependencies.append(
            '"asyncmy>=0.2,<1"' if mode == "async" else '"pymysql>=1.1,<2"'
        )
    elif adapter == "mongodb":
        dependencies.append('"pymongo>=4.14,<5"')
    if persistence["migration_tool"] == "alembic":
        dependencies.append('"alembic>=1.16,<2"')
    dependency_lines = "\n".join(f"    {item}," for item in dependencies)
    return f'''[project]
name = "{name}-backend"
version = "0.1.0"
description = "Backend service for {name}"
requires-python = ">={python_version}"
dependencies = [
{dependency_lines}
]

[dependency-groups]
dev = [
    "httpx>=0.28,<1",
    "mypy>=1.17,<2",
    "pytest>=8.4,<9",
    "pytest-asyncio>=1.1,<2",
    "ruff>=0.12,<1",
]

[build-system]
requires = ["hatchling>=1.27,<2"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/app"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["test"]

[tool.ruff]
target-version = "py{python_version.replace(".", "")}"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.mypy]
python_version = "{python_version}"
strict = true
mypy_path = "src"
'''


def frontend_manifest(config: dict) -> str:
    name = normalized_name(config["project"]["name"])
    frontend = config["frontend"]
    language = frontend["language"]
    framework_version = frontend["framework_version"]
    vite_version = frontend["vite_version"]
    quality = config["quality"]
    scripts = {
        "dev": "vite",
        "build": "vite build",
        "preview": "vite preview",
        "lint": "eslint .",
        "test": "vitest run",
        "test:watch": "vitest",
    }
    if quality["type_check"]:
        scripts["typecheck"] = (
            "tsc --noEmit"
            if language == "typescript"
            else "tsc --noEmit -p jsconfig.json"
        )
    package = {
        "name": f"{name}-frontend",
        "private": True,
        "version": "0.1.0",
        "type": "module",
        "engines": {"node": f">={frontend['node_version']}"},
        "scripts": scripts,
        "dependencies": {
            "@tailwindcss/vite": "^4.1.0",
            "react": f"^{framework_version}",
            "react-dom": f"^{framework_version}",
            "tailwindcss": "^4.1.0",
        },
        "devDependencies": {
            "@eslint/js": "^9.33.0",
            "@testing-library/jest-dom": "^6.6.0",
            "@testing-library/react": "^16.3.0",
            "@types/node": "^24.3.0",
            "@types/react": f"^{framework_version}",
            "@types/react-dom": f"^{framework_version}",
            "@vitejs/plugin-react": "^5.0.0",
            "eslint": "^9.33.0",
            "eslint-plugin-react-hooks": "^5.2.0",
            "eslint-plugin-react-refresh": "^0.4.0",
            "globals": "^16.3.0",
            "jsdom": "^26.1.0",
            "typescript": "^5.9.0",
            "typescript-eslint": "^8.40.0",
            "vite": f"^{vite_version}",
            "vitest": "^3.2.0",
        },
    }
    return json.dumps(package, indent=2, ensure_ascii=False) + "\n"


def manifests(config: dict) -> dict[Path, str]:
    return {
        ROOT / "backend/pyproject.toml": backend_manifest(config),
        ROOT / "frontend/package.json": frontend_manifest(config),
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
        expected = manifests(load_config(config_path))
    except (OSError, KeyError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to build manifests: {exc}")
        return 2

    return process_files(expected, ROOT, selected, args.force)


if __name__ == "__main__":
    sys.exit(main())
