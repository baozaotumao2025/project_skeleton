#!/usr/bin/env python3
"""Record human approval for the current bootstrap configuration."""

from __future__ import annotations

import hashlib
import hmac
import os
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CONFIG = "project.config.toml"
APPROVAL = ".bootstrap/approvals/project-config.sha256"


class ApprovalError(RuntimeError):
    pass


def config_digest(root: Path, config_path: Path | None = None) -> str:
    path = config_path or root / CONFIG
    if not path.is_file():
        raise ApprovalError(f"missing {CONFIG}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_approval(root: Path) -> str:
    digest = config_digest(root)
    target = root / APPROVAL
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(digest + "\n", encoding="utf-8")
    return digest


def require_approval(root: Path, config_path: Path | None = None) -> None:
    target = root / APPROVAL
    approved = target.read_text(encoding="utf-8").strip() if target.is_file() else ""
    if not hmac.compare_digest(approved, config_digest(root, config_path)):
        raise ApprovalError(
            f"human approval is missing or stale; review {CONFIG}, then run "
            ".agents/skills/bootstrap-project/scripts/approve_config.py yourself"
        )


def show_config(path: Path) -> bytes | None:
    pager = os.environ.get("PAGER", "less -R")
    try:
        data = path.read_bytes()
        result = subprocess.run(
            shlex.split(pager),
            input=f"--- {path} ---\n" + data.decode("utf-8"),
            text=True,
            check=False,
        )
        return data if result.returncode == 0 else None
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        print(f"ERROR: cannot display {path}: {exc}", file=sys.stderr)
        return None


def edit_config(path: Path) -> bool:
    editor = os.environ.get("EDITOR", "vi")
    try:
        return subprocess.run(
            [*shlex.split(editor), str(path)], check=False
        ).returncode == 0
    except (OSError, ValueError) as exc:
        print(f"ERROR: cannot start editor {editor!r}: {exc}", file=sys.stderr)
        print("Retry with a temporary editor:", file=sys.stderr)
        print(
            "  EDITOR=vi python3 "
            ".agents/skills/bootstrap-project/scripts/approve_config.py",
            file=sys.stderr,
        )
        return False


def main() -> int:
    if not sys.stdin.isatty():
        print("ERROR: approval requires an interactive human terminal", file=sys.stderr)
        return 1
    path = ROOT / CONFIG
    while True:
        print(f"Reviewing file 1/1: {CONFIG}")
        shown = show_config(path)
        if shown is None:
            return 1
        choice = input("[a] Approve this file  [e] Edit this file  [r] Review again  [q] Quit: ").strip().lower()
        if choice in {"a", "approve", "y", "yes"}:
            break
        if choice in {"e", "edit"}:
            if not edit_config(path):
                return 1
            continue
        if choice in {"r", "review"}:
            continue
        print("ERROR: approval cancelled", file=sys.stderr)
        return 1
    digest = hashlib.sha256(shown).hexdigest()
    if not hmac.compare_digest(digest, config_digest(ROOT)):
        print("ERROR: configuration changed during review; review it again", file=sys.stderr)
        return 1
    target = ROOT / APPROVAL
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(digest + "\n", encoding="utf-8")
    print(f"APPROVED: {CONFIG} ({digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
