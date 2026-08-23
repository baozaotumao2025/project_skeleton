#!/usr/bin/env python3
"""Generate the small repository contracts needed before feature work."""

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


def files(config: dict, root: Path = ROOT) -> dict[Path, str]:
    name = config["project"]["name"]
    guide_path = root / "AGENTS.md"
    guide = """# Repository guide\n\n- Keep frontend code under `frontend/src/` and backend code under `backend/src/app/`.\n- Keep API routes under `backend/src/app/api/v1/endpoints/`; put business logic in services and persistence code in `db/` or repositories.\n- Do not commit real `.env` files, dependency directories, runtime data, logs, or build output.\n- Run the configured lint, type-check, and test commands before changing generated contracts.\n"""
    if guide_path.is_file():
        current_guide = guide_path.read_text(encoding="utf-8")
        if current_guide.startswith(guide):
            guide = current_guide
    return {
        root / ".gitignore": """# Python\nbackend/.venv/\nbackend/__pycache__/\nbackend/.mypy_cache/\nbackend/.pytest_cache/\n\n# Node.js\nfrontend/node_modules/\nfrontend/dist/\n\n# Local configuration and runtime data\n.env\nfrontend/.env\nbackend/.env\nbackend/data/*.db\nbackend/logs/\nbackend/tmp/\n.bootstrap/\n""",
        guide_path: guide,
        root / "docs/architecture.md": f"""# Architecture\n\n{name} is a React frontend and FastAPI backend. The frontend calls the versioned API configured in `project.config.toml`; the backend owns application configuration, API routes, persistence, and migrations.\n\n## Boundaries\n\n- `frontend/`: browser UI and HTTP client code\n- `backend/`: API, application code, persistence, and Alembic migrations\n- `compose.yaml`: local container orchestration\n""",
        root / "docs/development.md": """# Development\n\n## Verify\n\nRun the project checks from the repository root:\n\n```bash\npython .agents/skills/bootstrap-project/scripts/verify.py --config project.config.toml\n```\n\nFor focused work, use `uv run pytest` in `backend/` and `pnpm run test` in `frontend/`.\n\n## Environment\n\nCopy only the relevant `.env.example` file to a local `.env` when needed. Do not commit local environment files.\n""",
        root / "docs/project-structure.md": """# Project structure\n\n```text\nfrontend/        React application, tests, and static assets\nbackend/         FastAPI application, migrations, and tests\ndocs/            Project architecture and development guidance\n.agents/         Repository automation skills\n```\n\nBackend layers: API endpoints handle HTTP, services hold use cases, and repositories or `db/` own persistence.\n""",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--apply", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--config", default="project.config.toml")
    args = parser.parse_args()
    mode = "apply" if args.apply else "dry-run" if args.dry_run else "check"
    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = ROOT / config_path
    try:
        expected = files(load_config(config_path))
    except (OSError, KeyError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to build repository contracts: {exc}")
        return 2
    return process_files(expected, ROOT, mode, args.force)


if __name__ == "__main__":
    sys.exit(main())
