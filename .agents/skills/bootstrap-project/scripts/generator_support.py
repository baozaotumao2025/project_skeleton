"""Shared deterministic file-generator behavior."""

from __future__ import annotations

from pathlib import Path

PLACEHOLDER_MARKER = "bootstrap-project:placeholder"
JSON_PLACEHOLDER_KEY = "_bootstrap_project_placeholder"


def is_placeholder(path: Path, text: str) -> bool:
    if path.suffix == ".json":
        try:
            import json

            value = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return False
        return (
            isinstance(value, dict)
            and set(value) == {JSON_PLACEHOLDER_KEY}
            and isinstance(value[JSON_PLACEHOLDER_KEY], str)
        )
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not any(PLACEHOLDER_MARKER in line for line in lines):
        return False
    if path.suffix in {".html", ".md"}:
        markers = ("<!--", "-->")
    elif path.suffix == ".css":
        markers = ("/*", "*", "*/")
    elif path.suffix in {".js", ".jsx", ".ts", ".tsx"}:
        markers = ("//", "/*", "*", "*/")
    else:
        markers = ("#", ";", "--")
    return all(line.startswith(markers) for line in lines)


def validate_files(expected: dict[Path, str], root: Path) -> bool:
    failed = False
    for path, content in expected.items():
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            print(f"VALIDATION-ERROR: missing or stale {path.relative_to(root)}")
            failed = True
    print("VALIDATION: FAILED" if failed else "VALIDATION: PASSED")
    return not failed


def process_files(
    expected: dict[Path, str], root: Path, mode: str, force: bool = False
) -> int:
    failed = False
    for path, content in expected.items():
        current = path.read_text(encoding="utf-8") if path.is_file() else None
        if current == content:
            print(f"OK: unchanged {path.relative_to(root)}")
            continue
        if mode == "check":
            print(f"ERROR: missing or stale {path.relative_to(root)}")
            failed = True
        elif mode == "dry-run":
            print(f"WOULD-WRITE: {path.relative_to(root)}")
        elif current is not None and not is_placeholder(path, current) and not force:
            print(
                f"ERROR: refusing to overwrite non-placeholder {path.relative_to(root)}"
            )
            failed = True
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"OK: wrote {path.relative_to(root)}")
    if failed:
        return 1
    if mode == "apply" and not validate_files(expected, root):
        return 1
    return 0
