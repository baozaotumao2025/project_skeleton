#!/usr/bin/env python3
"""Create the configured directory tree and purpose-labelled placeholder files."""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from generator_support import JSON_PLACEHOLDER_KEY, PLACEHOLDER_MARKER
from init_backend import files as backend_files
from init_containers import files as container_files
from init_environment import contracts as environment_files
from init_frontend import files as frontend_files
from init_health_slice import files as health_files
from init_manifests import manifests as manifest_files
from init_persistence import files as persistence_files
from init_repository import files as repository_files

ROOT = Path(__file__).resolve().parents[4]

BASE_DIRECTORIES = {
    "frontend/src/app",
    "frontend/src/ui",
    "frontend/src/features",
    "frontend/src/pages",
    "frontend/src/services/http",
    "frontend/src/services/storage",
    "frontend/src/data",
    "frontend/src/shared/errors",
    "frontend/src/shared/logging",
    "frontend/src/shared/hooks",
    "frontend/src/shared/types",
    "frontend/src/shared/constants",
    "frontend/src/shared/utils",
    "frontend/src/assets",
    "frontend/public",
    "frontend/src/tmp",
    "frontend/test/unit",
    "frontend/test/integration",
    "frontend/test/e2e",
    "frontend/test/fixtures",
    "backend/src/app/api/v1/endpoints",
    "backend/src/app/services",
    "backend/src/app/repositories",
    "backend/src/app/models",
    "backend/src/app/schemas",
    "backend/src/app/db",
    "backend/src/app/domain",
    "backend/src/app/middleware",
    "backend/src/app/exceptions",
    "backend/src/app/handlers",
    "backend/src/app/logging",
    "backend/src/app/core",
    "backend/data",
    "backend/logs",
    "backend/tmp",
    "backend/test/unit",
    "backend/test/integration",
    "backend/test/fixtures",
}

PURPOSES = {
    "compose.yaml": "编排前端、后端、持久化服务和数据卷。",
    "backend/Dockerfile": "构建并运行后端生产镜像。",
    "backend/.dockerignore": "排除后端镜像构建上下文中的本地配置、缓存和运行数据。",
    "frontend/Dockerfile": "构建前端静态资源，并通过 Nginx 生产镜像发布。",
    "frontend/.dockerignore": "排除前端镜像构建上下文中的依赖、缓存和构建产物。",
    "frontend/nginx.conf": "发布前端静态资源，并将 API 请求代理到后端服务。",
    "backend/pyproject.toml": "声明后端项目、依赖和 Python 工具配置。",
    "frontend/package.json": "声明前端依赖和开发、测试、构建命令。",
    "frontend/.env.example": "声明可公开的前端环境变量契约。",
    "backend/.env.example": "声明后端环境变量名称和安全示例。",
    "backend/src/app/main.py": "创建 FastAPI 应用并装配全局能力。",
    "backend/src/app/api/router.py": "汇总版本化后端 API 路由。",
    "backend/src/app/core/config.py": "读取并校验后端运行配置。",
    "backend/src/app/logging/config.py": "配置后端日志系统。",
    "backend/src/app/handlers/exception_handlers.py": "将应用异常转换为 HTTP 响应。",
    "backend/src/app/exceptions/base.py": "定义应用异常基类。",
    "backend/src/app/db/base.py": "提供关系数据库元数据统一入口。",
    "backend/src/app/db/session.py": "创建数据库引擎和会话工厂。",
    "backend/src/app/db/client.py": "创建非关系数据库客户端。",
    "backend/alembic.ini": "配置 Alembic 迁移入口。",
    "backend/alembic/env.py": "连接应用配置、数据库和迁移元数据。",
    "backend/alembic/script.py.mako": "定义 Alembic 迁移脚本模板。",
    "backend/test/integration/test_health.py": "验证后端健康检查接口。",
    "frontend/index.html": "提供前端应用的 HTML 入口。",
    "frontend/eslint.config.js": "配置前端静态检查规则。",
    "frontend/src/ui/styles.css": "提供 Tailwind CSS 全局样式入口。",
}


@dataclass(frozen=True)
class StructurePlan:
    directories: tuple[Path, ...]
    files: dict[Path, str]


def load_config(path: Path) -> dict:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def generated_targets(config: dict) -> set[Path]:
    groups = (
        manifest_files(config),
        frontend_files(config),
        backend_files(config),
        environment_files(config),
        persistence_files(config),
        repository_files(config),
        health_files(config),
        container_files(config),
    )
    return {
        path.relative_to(ROOT)
        for group in groups
        for path in group
    }


def purpose_for(path: Path) -> str:
    relative = path.as_posix()
    if relative in PURPOSES:
        return PURPOSES[relative]
    if path.name == "__init__.py":
        return f"声明 {path.parent.as_posix()} 为 Python 包。"
    if path.name.startswith(("tsconfig", "jsconfig")):
        return "配置前端类型检查、模块解析和路径别名。"
    if path.name.startswith("vite.config"):
        return "配置 Vite、React、Tailwind、测试和构建行为。"
    if path.name.startswith("pnpm-workspace"):
        return "配置 pnpm 工作区和依赖构建许可。"
    if path.name.startswith("main.") and "frontend/src" in relative:
        return "创建 React 根节点并启动前端应用。"
    if path.name.startswith("App."):
        return "组合前端应用的全局布局和功能入口。"
    if path.name.startswith("setup."):
        return "初始化前端测试运行环境。"
    if path.name.startswith("health.test."):
        return "验证前端能够调用并处理后端健康接口。"
    if path.name.startswith("health.") and "frontend/src" in relative:
        return "提供前端健康检查 API 客户端。"
    if path.name == "health.py":
        return "提供后端健康检查端点。"
    return f"承载 {relative} 对应的项目配置或源码。"


def placeholder_content(path: Path, purpose: str) -> str:
    if path.suffix == ".json":
        return json.dumps({JSON_PLACEHOLDER_KEY: purpose}, ensure_ascii=False, indent=2) + "\n"
    if path.suffix in {".html", ".md"}:
        return f"<!-- {PLACEHOLDER_MARKER} -->\n<!-- 用途：{purpose} -->\n"
    if path.suffix == ".css":
        return f"/* {PLACEHOLDER_MARKER} */\n/* 用途：{purpose} */\n"
    if path.suffix in {".js", ".jsx", ".ts", ".tsx"}:
        return f"// {PLACEHOLDER_MARKER}\n// 用途：{purpose}\n"
    if path.suffix == ".mako":
        return f"## {PLACEHOLDER_MARKER}\n## 用途：{purpose}\n"
    return f"# {PLACEHOLDER_MARKER}\n# 用途：{purpose}\n"


def structure_plan(config: dict, root: Path = ROOT) -> StructurePlan:
    targets = generated_targets(config)
    directories = {Path(item) for item in BASE_DIRECTORIES}
    directories.update(path.parent for path in targets if path.parent != Path("."))
    files = {path: placeholder_content(path, purpose_for(path)) for path in sorted(targets)}
    return StructurePlan(tuple(sorted(directories)), files)


def process_plan(plan: StructurePlan, root: Path, mode: str) -> int:
    failed = False
    for relative in plan.directories:
        path = root / relative
        if path.is_dir():
            print(f"OK: directory {relative}")
        elif path.exists():
            print(f"ERROR: expected directory but found file: {relative}")
            failed = True
        elif mode == "check":
            print(f"ERROR: missing directory {relative}")
            failed = True
        elif mode == "dry-run":
            print(f"WOULD-MKDIR: {relative}")
        else:
            path.mkdir(parents=True, exist_ok=True)
            print(f"OK: created directory {relative}")

    for relative, content in plan.files.items():
        path = root / relative
        if path.is_file():
            print(f"OK: existing file {relative}")
        elif path.exists():
            print(f"ERROR: expected file but found directory: {relative}")
            failed = True
        elif mode == "check":
            print(f"ERROR: missing file {relative}")
            failed = True
        elif mode == "dry-run":
            print(f"WOULD-WRITE-PLACEHOLDER: {relative}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"OK: created placeholder {relative}")

    if mode == "apply":
        missing = [
            relative
            for relative in plan.directories
            if not (root / relative).is_dir()
        ] + [relative for relative in plan.files if not (root / relative).is_file()]
        if missing:
            for relative in missing:
                print(f"VALIDATION-ERROR: missing structure path {relative}")
            failed = True
        print("VALIDATION: FAILED" if failed else "VALIDATION: PASSED")
    return 1 if failed else 0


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
        plan = structure_plan(load_config(config_path))
    except (OSError, KeyError, ValueError, tomllib.TOMLDecodeError) as exc:
        print(f"ERROR: unable to build project structure: {exc}")
        return 2
    return process_plan(plan, ROOT, mode)


if __name__ == "__main__":
    sys.exit(main())
