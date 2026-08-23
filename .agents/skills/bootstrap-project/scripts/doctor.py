#!/usr/bin/env python3
"""Check bootstrap prerequisites without mutating the repository."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="project.config.toml")
    args = parser.parse_args()

    checks = {
        # These paths are created (or optionally supplied) by the first
        # bootstrap stage, so they cannot be prerequisites for it.
        "repository AGENTS.md": (ROOT / "AGENTS.md").is_file(),
        "frontend directory": (ROOT / "frontend").is_dir(),
        "backend directory": (ROOT / "backend").is_dir(),
        "bootstrap config": (ROOT / args.config).is_file(),
        "Python 3": shutil.which("python3") is not None,
        "uv": shutil.which("uv") is not None,
        "Node.js": shutil.which("node") is not None,
        "Docker": shutil.which("docker") is not None,
    }
    blocking = {
        "bootstrap config",
        "Python 3",
    }
    failed = False
    for name, passed in checks.items():
        status = "OK" if passed else ("ERROR" if name in blocking else "WARN")
        print(f"{status}: {name}")
        if not passed and name in blocking:
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
