#!/usr/bin/env python3
"""Interactive and idempotent project.config.toml editor."""

from __future__ import annotations

import argparse
import curses
import importlib.util
import json
import sys
import textwrap
from copy import deepcopy
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parents[4]
SKILL_DIR = Path(__file__).resolve().parents[1]
DEFAULTS = SKILL_DIR / "assets/project.config.example.toml"
RECOMMENDED = SKILL_DIR / "assets/project.config.recommended.toml"
GUIDANCE = SKILL_DIR / "assets/project.config.guidance.json"
VALIDATOR = SKILL_DIR / "scripts/validate_config.py"
SECTION_ORDER = (
    "project",
    "frontend",
    "backend",
    "api",
    "persistence",
    "quality",
    "container",
)
FIELDS = (
    ("project.name", "Project name"),
    ("frontend.framework", "Frontend framework"),
    ("frontend.framework_version", "Framework version"),
    ("frontend.vite_version", "Vite version"),
    ("frontend.language", "Frontend language"),
    ("frontend.package_manager", "Frontend package manager"),
    ("frontend.node_version", "Node.js version"),
    ("backend.python_version", "Python version"),
    ("backend.dependency_manager", "Backend dependency manager"),
    ("api.prefix", "Shared API prefix"),
    ("persistence.adapter", "Persistence adapter"),
    ("persistence.mode", "Persistence access mode"),
    ("persistence.migration_tool", "Migration tool"),
    ("persistence.provisioning", "Persistence provisioning"),
    ("quality.lint", "Enable lint"),
    ("quality.type_check", "Enable type check"),
    ("quality.unit_test", "Enable unit tests"),
    ("quality.integration_test", "Enable integration tests"),
    ("container.enabled", "Enable containers"),
)


def load_toml(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def load_guidance(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise TypeError("field guidance must be a JSON object")
    expected = {dotted for dotted, _ in FIELDS}
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        raise ValueError(f"field guidance mismatch; missing={missing}, extra={extra}")
    return value


def migrate_legacy_api_prefix(config: dict) -> dict:
    """Normalize the former duplicated frontend/backend prefixes in memory."""
    normalized = deepcopy(config)
    frontend_prefix = normalized.get("frontend", {}).pop("api_prefix", None)
    backend_prefix = normalized.get("backend", {}).pop("api_prefix", None)
    if frontend_prefix and backend_prefix and frontend_prefix != backend_prefix:
        raise ValueError("legacy frontend.api_prefix and backend.api_prefix conflict")
    legacy = backend_prefix or frontend_prefix
    if "api" not in normalized and legacy:
        normalized["api"] = {"prefix": legacy}
    return normalized


def load_validator():
    spec = importlib.util.spec_from_file_location("bootstrap_validator", VALIDATOR)
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load configuration validator")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def get_value(config: dict, dotted: str):
    section, key = dotted.split(".", 1)
    return config[section][key]


def set_value(config: dict, dotted: str, value) -> None:
    section, key = dotted.split(".", 1)
    config[section][key] = value


def parse_value(raw: str):
    lowered = raw.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    return raw


def apply_override(config: dict, expression: str) -> None:
    if "=" not in expression or "." not in expression.split("=", 1)[0]:
        raise ValueError(f"invalid override: {expression}; expected section.key=value")
    dotted, raw = expression.split("=", 1)
    section, key = dotted.split(".", 1)
    if (
        section not in config
        or not isinstance(config[section], dict)
        or key not in config[section]
    ):
        raise ValueError(f"unknown configuration key: {dotted}")
    config[section][key] = parse_value(raw)


def quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render(config: dict) -> str:
    lines: list[str] = []
    for section in SECTION_ORDER:
        lines.append(f"[{section}]")
        for key, value in config[section].items():
            if isinstance(value, bool):
                rendered = "true" if value else "false"
            elif isinstance(value, str):
                rendered = quote(value)
            else:
                raise TypeError(f"unsupported value type for {section}.{key}")
            lines.append(f"{key} = {rendered}")
        lines.append("")
    return "\n".join(lines)


def changed_keys(before: dict | None, after: dict) -> list[str]:
    if before is None:
        return [dotted for dotted, _ in FIELDS]
    return [
        dotted
        for dotted, _ in FIELDS
        if get_value(before, dotted) != get_value(after, dotted)
    ]


def safe_add(stdscr, row: int, col: int, text: str, attr: int = 0) -> None:
    height, width = stdscr.getmaxyx()
    if 0 <= row < height and col < width:
        try:
            stdscr.addnstr(row, col, text, max(0, width - col - 1), attr)
        except curses.error:
            pass


def safe_add_bounded(
    stdscr, row: int, col: int, text: str, limit: int, attr: int = 0
) -> None:
    height, width = stdscr.getmaxyx()
    if 0 <= row < height and col < width and limit > 0:
        try:
            stdscr.addnstr(row, col, text, min(limit, max(0, width - col - 1)), attr)
        except curses.error:
            pass


def prompt_text(stdscr, label: str, current) -> str | bool:
    height, width = stdscr.getmaxyx()
    if isinstance(current, bool):
        return not current
    curses.echo()
    curses.curs_set(1)
    safe_add(stdscr, height - 2, 0, " " * max(1, width - 1))
    safe_add(stdscr, height - 2, 0, f"{label} [{current}]: ", curses.A_BOLD)
    stdscr.refresh()
    try:
        raw = (
            stdscr.getstr(
                height - 2,
                min(width - 2, len(label) + len(str(current)) + 5),
                max(1, width // 2),
            )
            .decode("utf-8")
            .strip()
        )
    except (UnicodeDecodeError, curses.error):
        raw = ""
    finally:
        curses.noecho()
        curses.curs_set(0)
    return parse_value(raw) if raw else current


def confirm(stdscr, message: str) -> bool:
    height, width = stdscr.getmaxyx()
    safe_add(stdscr, height - 2, 0, " " * max(1, width - 1))
    safe_add(stdscr, height - 2, 0, f"{message} [y/N] ", curses.A_BOLD)
    stdscr.refresh()
    return stdscr.getch() in (ord("y"), ord("Y"))


def run_tui(
    stdscr,
    config: dict,
    defaults: dict,
    recommended: dict,
    guidance: dict,
    existing: dict | None,
    output: Path,
    validator,
) -> int:
    curses.curs_set(0)
    stdscr.keypad(True)
    selected = 0
    status = (
        "Existing settings override versioned defaults."
        if existing is not None
        else "Versioned defaults loaded; no configuration file exists yet."
    )
    while True:
        stdscr.erase()
        height, width = stdscr.getmaxyx()
        show_panel = width >= 76
        split = min(58, max(42, int(width * 0.60))) if show_panel else width
        left_limit = max(1, split - 1)
        safe_add(stdscr, 0, 0, "Project Configuration", curses.A_BOLD)
        safe_add(stdscr, 1, 0, status)
        safe_add(
            stdscr,
            2,
            0,
            "Enter: edit  r/d: default field/all  R/D: recommended field/all  s: save  q: quit",
        )
        safe_add_bounded(
            stdscr, 3, 0, f"  {'Field':<28} Current", left_limit, curses.A_BOLD
        )
        visible = max(1, height - 7)
        start = min(max(0, selected - visible + 1), max(0, len(FIELDS) - visible))
        for row, (dotted, label) in enumerate(FIELDS[start : start + visible], start=4):
            index = start + row - 4
            value = get_value(config, dotted)
            marker = ">" if index == selected else " "
            attr = curses.A_REVERSE if index == selected else 0
            suffix = (
                str(value)
                if show_panel
                else f"{value} [recommended: {get_value(recommended, dotted)}]"
            )
            safe_add_bounded(
                stdscr, row, 0, f"{marker} {label:<28} {suffix}", left_limit, attr
            )

        selected_dotted, selected_label = FIELDS[selected]
        if show_panel:
            for panel_row in range(3, max(3, height - 2)):
                safe_add_bounded(stdscr, panel_row, split, "|", 1)
            panel_col = split + 2
            panel_width = max(10, width - panel_col - 1)
            item = guidance[selected_dotted]
            panel_lines = [
                ("Recommendation", curses.A_BOLD),
                (selected_label, curses.A_UNDERLINE),
                ("", 0),
                (f"Current: {get_value(config, selected_dotted)}", 0),
                (f"Default: {get_value(defaults, selected_dotted)}", 0),
                (
                    f"Recommended: {get_value(recommended, selected_dotted)}",
                    curses.A_BOLD,
                ),
                ("", 0),
                ("Why", curses.A_BOLD),
            ]
            panel_lines.extend(
                (line, 0)
                for line in textwrap.wrap(item["description"], panel_width) or [""]
            )
            panel_lines.extend([("", 0), ("Allowed / examples", curses.A_BOLD)])
            panel_lines.extend(
                (line, 0)
                for line in textwrap.wrap(item["examples"], panel_width) or [""]
            )
            panel_lines.extend(
                [("", 0), ("Press R to use recommendation.", curses.A_DIM)]
            )
            for panel_row, (line, line_attr) in enumerate(panel_lines, start=3):
                if panel_row >= height - 2:
                    break
                safe_add_bounded(
                    stdscr, panel_row, panel_col, line, panel_width, line_attr
                )
        stdscr.refresh()
        key = stdscr.getch()
        if key in (curses.KEY_UP, ord("k")):
            selected = (selected - 1) % len(FIELDS)
        elif key in (curses.KEY_DOWN, ord("j")):
            selected = (selected + 1) % len(FIELDS)
        elif key in (curses.KEY_ENTER, 10, 13, ord(" ")):
            dotted, label = FIELDS[selected]
            set_value(
                config, dotted, prompt_text(stdscr, label, get_value(config, dotted))
            )
            status = f"Edited {dotted}; not saved yet."
        elif key == ord("r"):
            dotted, _ = FIELDS[selected]
            set_value(config, dotted, deepcopy(get_value(defaults, dotted)))
            status = f"Reset {dotted} to its versioned default; not saved yet."
        elif key == ord("R"):
            dotted, _ = FIELDS[selected]
            set_value(config, dotted, deepcopy(get_value(recommended, dotted)))
            status = f"Set {dotted} to its recommended value; not saved yet."
        elif key == ord("d"):
            if confirm(stdscr, "Reset every field to versioned defaults?"):
                config.clear()
                config.update(deepcopy(defaults))
                status = "All fields reset to versioned defaults; not saved yet."
        elif key == ord("D"):
            if confirm(stdscr, "Set every field to versioned recommendations?"):
                config.clear()
                config.update(deepcopy(recommended))
                status = "All fields set to versioned recommendations; not saved yet."
        elif key == ord("s"):
            errors = validator.validate(config)
            if errors:
                status = "Validation failed: " + "; ".join(errors)
                continue
            changes = changed_keys(existing, config)
            if not changes:
                status = "No semantic changes. File was left untouched."
                continue
            summary = ", ".join(changes[:3]) + (
                f" (+{len(changes) - 3} more)" if len(changes) > 3 else ""
            )
            action = (
                "Overwrite existing configuration"
                if existing is not None
                else "Create configuration"
            )
            if confirm(stdscr, f"{action}; changed: {summary}?"):
                output.write_text(render(config), encoding="utf-8")
                persisted = load_toml(output)
                post_errors = validator.validate(persisted)
                if post_errors or persisted != config:
                    status = "Post-write validation failed: " + "; ".join(post_errors)
                    continue
                existing = deepcopy(config)
                status = f"Saved and validated {output}. Existing settings now override defaults."
        elif key in (ord("q"), 27):
            if changed_keys(existing, config) and not confirm(
                stdscr, "Discard unsaved changes?"
            ):
                continue
            return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tui", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    parser.add_argument("--set", action="append", default=[], dest="overrides")
    parser.add_argument("--output", default="project.config.toml")
    parser.add_argument("--reset-defaults", action="store_true")
    parser.add_argument("--use-recommended", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    try:
        defaults = migrate_legacy_api_prefix(load_toml(DEFAULTS))
        recommended = migrate_legacy_api_prefix(load_toml(RECOMMENDED))
        guidance = load_guidance(GUIDANCE)
        existing = (
            migrate_legacy_api_prefix(load_toml(output)) if output.is_file() else None
        )
        if args.reset_defaults and args.use_recommended:
            raise ValueError(
                "--reset-defaults and --use-recommended cannot be combined"
            )
        base = (
            recommended
            if args.use_recommended
            else defaults
            if existing is None or args.reset_defaults
            else existing
        )
        config = deepcopy(base)
        for expression in args.overrides:
            apply_override(config, expression)
        validator = load_validator()
        errors = validator.validate(config)
    except (
        OSError,
        tomllib.TOMLDecodeError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
        print(f"ERROR: {exc}")
        return 2

    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1

    interactive = args.tui or not (args.check or args.dry_run or args.apply)
    if interactive:
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            print(
                "ERROR: TUI requires an interactive terminal; use --dry-run or --apply for automation"
            )
            return 2
        return curses.wrapper(
            run_tui,
            config,
            defaults,
            recommended,
            guidance,
            existing,
            output,
            validator,
        )

    if existing is not None:
        print(
            "INFO: existing project.config.toml loaded; current settings override versioned defaults"
        )

    if args.check:
        if existing is None:
            print(f"ERROR: configuration not found: {output}")
            return 1
        print(f"OK: {output} is valid")
        return 0

    if args.dry_run:
        print(render(config), end="")
        return 0

    changes = changed_keys(existing, config)
    if not changes:
        print(f"OK: no semantic changes; {output} was left untouched")
        return 0
    if existing is not None and not args.force:
        print("ERROR: requested settings differ from the existing configuration")
        print("INFO: existing settings currently override versioned defaults")
        print(
            "INFO: use the TUI to review and confirm, or repeat with --force for non-interactive replacement"
        )
        print("CHANGED: " + ", ".join(changes))
        return 3
    output.write_text(render(config), encoding="utf-8")
    print(f"OK: wrote {output}")
    persisted = load_toml(output)
    post_errors = validator.validate(persisted)
    if post_errors or persisted != config:
        print("VALIDATION: FAILED")
        return 1
    print("VALIDATION: PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
