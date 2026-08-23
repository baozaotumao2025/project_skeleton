#!/usr/bin/env python3
"""Generate the minimal backend/frontend health-check slice."""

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


def files(config: dict) -> dict[Path, str]:
    prefix = config["api"]["prefix"]
    language = config["frontend"]["language"]
    extension = "ts" if language == "typescript" else "js"
    health_frontend = f"""const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const API_PREFIX = "{prefix}";

export async function getHealth() {{
  const response = await fetch(`${{API_BASE_URL}}${{API_PREFIX}}/health`);
  if (!response.ok) throw new Error(`Health request failed: ${{response.status}}`);
  return response.json();
}}
"""
    if extension == "ts":
        health_frontend = health_frontend.replace(
            "export async function getHealth() {",
            "export type HealthStatus = { status: string };\n\nexport async function getHealth(): Promise<HealthStatus> {",
        )
    frontend_test = """import { describe, expect, it, vi } from "vitest";
import { getHealth } from "../../src/services/health";

describe("getHealth", () => {
  it("returns backend health status", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: true, json: async () => ({ status: "ok" }) }));
    await expect(getHealth()).resolves.toEqual({ status: "ok" });
    vi.unstubAllGlobals();
  });
});
"""
    return {
        ROOT / "backend/src/app/api/__init__.py": "# API package.\n",
        ROOT / "backend/src/app/api/v1/__init__.py": "# Versioned API package.\n",
        ROOT
        / "backend/src/app/api/v1/endpoints/__init__.py": "# Versioned API endpoint package.\n",
        ROOT
        / "backend/src/app/api/v1/endpoints/health.py": """from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
""",
        ROOT / "backend/src/app/api/router.py": f"""from fastapi import APIRouter

from app.api.v1.endpoints.health import router as health_router

api_router = APIRouter(prefix="{prefix}")
api_router.include_router(health_router)
""",
        ROOT / "backend/src/app/main.py": """from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.handlers.exception_handlers import register_exception_handlers
from app.logging.config import configure_logging

settings = get_settings()
configure_logging(settings.log_level)
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)
app.include_router(api_router)
""",
        ROOT
        / "backend/test/integration/test_health.py": """from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
""".replace("/api/v1", prefix),
        ROOT / f"frontend/src/services/health.{extension}": health_frontend,
        ROOT / f"frontend/test/integration/health.test.{extension}": frontend_test,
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
        expected = files(load_config(config_path))
    except (OSError, KeyError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to build health slice: {exc}")
        return 2

    return process_files(expected, ROOT, selected, args.force)


if __name__ == "__main__":
    sys.exit(main())
