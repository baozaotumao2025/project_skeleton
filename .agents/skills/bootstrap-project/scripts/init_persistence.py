#!/usr/bin/env python3
"""Generate replaceable persistence and Alembic infrastructure."""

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
    persistence = config["persistence"]
    if persistence["adapter"] == "none":
        return {}
    adapter = persistence["adapter"]
    relational = {"sqlite", "postgres", "postgresql", "mysql", "mariadb"}
    if adapter == "mongodb":
        client_type = (
            "AsyncMongoClient" if persistence["mode"] == "async" else "MongoClient"
        )
        return {
            ROOT
            / "backend/src/app/db/__init__.py": '"""Persistence infrastructure."""\n',
            ROOT / "backend/src/app/db/client.py": f"""from pymongo import {client_type}

from app.core.config import get_settings

client = {client_type}(get_settings().database_url)
""",
        }
    if adapter not in relational:
        raise ValueError(
            f"no persistence generator is registered for adapter: {adapter}"
        )
    async_mode = persistence["mode"] == "async"
    session = """from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

engine = create_engine(get_settings().database_url)
SessionFactory = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)
"""
    if async_mode:
        session = """from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

engine = create_async_engine(get_settings().database_url)
SessionFactory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
"""
    result = {
        ROOT / "backend/src/app/db/__init__.py": '"""Persistence infrastructure."""\n',
        ROOT
        / "backend/src/app/db/base.py": '''from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative metadata entry point for the selected relational adapter."""
''',
        ROOT / "backend/src/app/db/session.py": session,
    }
    if persistence["migration_tool"] == "alembic":
        result.update(
            {
                ROOT / "backend/alembic.ini": """[alembic]
script_location = alembic
prepend_sys_path = src

[loggers]
keys = root,sqlalchemy,alembic
[handlers]
keys = console
[formatters]
keys = generic
[logger_root]
level = WARN
handlers = console
qualname =
[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine
[logger_alembic]
level = INFO
handlers =
qualname = alembic
[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic
[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
""",
                ROOT
                / "backend/alembic/env.py": """from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context
from app.core.config import get_settings
from app.db.base import Base

config = context.config
config.set_main_option("sqlalchemy.url", get_settings().database_url)
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


run_migrations_offline() if context.is_offline_mode() else run_migrations_online()
""",
                ROOT / "backend/alembic/script.py.mako": '''"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
''',
            }
        )
    return result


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
        print(f"ERROR: unable to build persistence configuration: {exc}")
        return 2
    return process_files(expected, ROOT, mode, args.force)


if __name__ == "__main__":
    sys.exit(main())
