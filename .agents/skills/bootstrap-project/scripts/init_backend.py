#!/usr/bin/env python3
"""Generate backend framework configuration without business logic."""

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


def files(config: dict) -> dict[Path, str]:
    prefix = config["api"]["prefix"]
    persistence = config["persistence"]
    adapter = persistence["adapter"]
    database_url = ""
    if adapter == "sqlite":
        driver = "sqlite+aiosqlite" if persistence["mode"] == "async" else "sqlite"
        database_url = f"{driver}:///./data/app.db"
    return {
        ROOT / "backend/src/app/__init__.py": '"""Application package."""\n',
        ROOT
        / "backend/src/app/core/__init__.py": '"""Application core configuration."""\n',
        ROOT / "backend/src/app/core/config.py": f'''from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173"
    api_prefix: str = "{prefix}"
    persistence_adapter: str = "{adapter}"
    database_url: str = "{database_url}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
''',
        ROOT
        / "backend/src/app/logging/__init__.py": '"""Logging configuration package."""\n',
        ROOT / "backend/src/app/logging/config.py": """import logging
from logging.config import dictConfig


def configure_logging(level: str = "INFO") -> None:
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s %(levelname)s %(name)s %(message)s"
                }
            },
            "handlers": {
                "console": {"class": "logging.StreamHandler", "formatter": "default"}
            },
            "root": {"handlers": ["console"], "level": level},
        }
    )
    logging.getLogger(__name__).debug("Logging configured")
""",
        ROOT
        / "backend/src/app/exceptions/__init__.py": '"""Application exception types."""\n',
        ROOT
        / "backend/src/app/exceptions/base.py": '''class ApplicationError(Exception):
    """Base class for expected application failures."""
''',
        ROOT
        / "backend/src/app/handlers/__init__.py": '"""Transport-level handlers."""\n',
        ROOT
        / "backend/src/app/handlers/exception_handlers.py": """from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.exceptions.base import ApplicationError


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApplicationError)
    async def handle_application_error(_request: Request, exc: ApplicationError) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={"error": {"code": "application_error", "message": str(exc)}},
        )
""",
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
        print(f"ERROR: unable to build backend configuration: {exc}")
        return 2
    return process_files(expected, ROOT, mode, args.force)


if __name__ == "__main__":
    sys.exit(main())
