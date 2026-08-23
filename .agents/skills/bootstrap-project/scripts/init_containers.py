#!/usr/bin/env python3
"""Generate container delivery configuration from explicit provisioning choices."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import tomllib
from generator_support import process_files

ROOT = Path(__file__).resolve().parents[4]


def load_config(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def compose_database(adapter: str, mode: str) -> tuple[str, str]:
    if adapter in {"postgres", "postgresql"}:
        return (
            """  database:
    image: postgres:17-alpine
    environment:
      POSTGRES_DB: app
      POSTGRES_USER: app
      POSTGRES_PASSWORD: local-only
    volumes:
      - database-data:/var/lib/postgresql/data
""",
            ("postgresql+asyncpg" if mode == "async" else "postgresql+psycopg")
            + "://app:local-only@database:5432/app",
        )
    if adapter in {"mysql", "mariadb"}:
        return (
            """  database:
    image: mariadb:11
    environment:
      MARIADB_DATABASE: app
      MARIADB_USER: app
      MARIADB_PASSWORD: local-only
      MARIADB_ROOT_PASSWORD: local-root-only
    volumes:
      - database-data:/var/lib/mysql
""",
            ("mysql+asyncmy" if mode == "async" else "mysql+pymysql")
            + "://app:local-only@database:3306/app",
        )
    if adapter == "mongodb":
        return (
            """  database:
    image: mongo:8
    volumes:
      - database-data:/data/db
""",
            "mongodb://database:27017/app",
        )
    raise ValueError(f"compose provisioning is not defined for adapter: {adapter}")


def files(config: dict) -> dict[Path, str]:
    if not config["container"]["enabled"]:
        return {}
    persistence = config["persistence"]
    database_service = ""
    database_url = ""
    database_volume = ""
    dependency = ""
    if persistence["provisioning"] == "compose":
        database_service, database_url = compose_database(
            persistence["adapter"], persistence["mode"]
        )
        database_volume = "  database-data:\n"
        dependency = "    depends_on:\n      - database\n"
    elif persistence["adapter"] == "sqlite":
        database_url = "sqlite:///./data/app.db"

    compose = f'''services:
  backend:
    build: ./backend
    environment:
      APP_ENV: "${{APP_ENV:-production}}"
      DATABASE_URL: "${{DATABASE_URL:-{database_url}}}"
      PERSISTENCE_ADAPTER: "${{PERSISTENCE_ADAPTER:-{persistence["adapter"]}}}"
    ports:
      - "${{BACKEND_PORT:-8000}}:8000"
    volumes:
      - backend-data:/app/data
{dependency}  frontend:
    build:
      context: ./frontend
      args:
        VITE_API_BASE_URL: "${{VITE_API_BASE_URL:-}}"
    ports:
      - "${{FRONTEND_PORT:-8080}}:80"
    depends_on:
      - backend
{database_service}volumes:
  backend-data:
{database_volume}'''
    python_version = config["backend"]["python_version"]
    node_version = config["frontend"]["node_version"]
    package_manager = config["frontend"]["package_manager"]
    frontend_lock = {
        "pnpm": "pnpm-lock.yaml",
        "npm": "package-lock.json",
        "yarn": "yarn.lock",
    }[package_manager]
    frontend_install_files = {
        "pnpm": f"package.json {frontend_lock} pnpm-workspace.yaml",
        "npm": f"package.json {frontend_lock}",
        "yarn": f"package.json {frontend_lock}",
    }[package_manager]
    install_command = {
        "pnpm": "RUN corepack enable && pnpm install --frozen-lockfile",
        "npm": "RUN npm ci",
        "yarn": "RUN corepack enable && yarn install --immutable",
    }[package_manager]
    build_command = {
        "pnpm": "pnpm build",
        "npm": "npm run build",
        "yarn": "yarn build",
    }[package_manager]
    return {
        ROOT
        / "backend/Dockerfile": f"""FROM ghcr.io/astral-sh/uv:python{python_version}-bookworm-slim AS runtime
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONPATH=/app/src
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY src ./src
CMD ["uv", "run", "--no-sync", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
""",
        ROOT / "backend/.dockerignore": """.venv
__pycache__
.pytest_cache
.mypy_cache
.ruff_cache
.env
data
logs
tmp
""",
        ROOT / "frontend/Dockerfile": f"""FROM node:{node_version}-alpine AS build
WORKDIR /app
COPY {frontend_install_files} ./
{install_command}
COPY . .
ARG VITE_API_BASE_URL=""
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN {build_command}

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
""",
        ROOT / "frontend/nginx.conf": """server {
  listen 80;
  root /usr/share/nginx/html;
  location / { try_files $uri /index.html; }
  location /api/ { proxy_pass http://backend:8000; proxy_set_header Host $host; }
}
""",
        ROOT / "frontend/.dockerignore": """node_modules
dist
.env
test
tmp
""",
        ROOT / "compose.yaml": compose,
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
    except (OSError, KeyError, ValueError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to build container configuration: {exc}")
        return 2
    return process_files(expected, ROOT, mode, args.force)


if __name__ == "__main__":
    sys.exit(main())
