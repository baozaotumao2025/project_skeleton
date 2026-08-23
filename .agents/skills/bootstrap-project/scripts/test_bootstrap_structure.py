#!/usr/bin/env python3
"""Focused regression checks for the bootstrap structure stage."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import bootstrap
import approve_config
import generator_support
import init_repository
import init_structure
import validate_config


def config(*, containers: bool = True) -> dict:
    return {
        "project": {"name": "demo"},
        "frontend": {
            "framework": "react",
            "framework_version": "19.1.0",
            "vite_version": "7.1.0",
            "language": "typescript",
            "package_manager": "pnpm",
            "node_version": "22",
        },
        "backend": {"python_version": "3.12"},
        "api": {"prefix": "/api/v1"},
        "persistence": {
            "adapter": "sqlite",
            "mode": "async",
            "migration_tool": "alembic",
            "provisioning": "application",
        },
        "quality": {
            "lint": True,
            "type_check": True,
            "unit_test": True,
            "integration_test": True,
        },
        "container": {"enabled": containers},
    }


class PlaceholderTests(unittest.TestCase):
    def test_only_explicit_markers_are_placeholders(self) -> None:
        python_path = Path("example.py")
        self.assertFalse(
            generator_support.is_placeholder(python_path, "# ordinary comment\n")
        )
        self.assertTrue(
            generator_support.is_placeholder(
                python_path,
                "# bootstrap-project:placeholder\n# Purpose: example.\n",
            )
        )
        self.assertFalse(
            generator_support.is_placeholder(
                python_path,
                'value = "bootstrap-project:placeholder"\n',
            )
        )

    def test_json_placeholder_is_valid_and_recognized(self) -> None:
        content = init_structure.placeholder_content(
            Path("frontend/package.json"), "Frontend dependency manifest."
        )
        self.assertEqual(
            json.loads(content),
            {"_bootstrap_project_placeholder": "Frontend dependency manifest."},
        )
        self.assertTrue(
            generator_support.is_placeholder(Path("frontend/package.json"), content)
        )


class StructurePlanTests(unittest.TestCase):
    def test_frontend_manifest_uses_approved_framework_versions(self) -> None:
        configuration = config()
        configuration["frontend"]["framework_version"] = "19.2.3"
        configuration["frontend"]["vite_version"] = "7.4.5"
        package = json.loads(
            next(
                content
                for path, content in init_structure.manifest_files(configuration).items()
                if path.name == "package.json"
            )
        )
        self.assertEqual(package["dependencies"]["react"], "^19.2.3")
        self.assertEqual(package["dependencies"]["react-dom"], "^19.2.3")
        self.assertEqual(package["devDependencies"]["vite"], "^7.4.5")

    def test_frontend_versions_require_semver(self) -> None:
        configuration = config()
        configuration["frontend"]["framework_version"] = "latest"
        self.assertIn(
            "frontend.framework_version must be a semantic version such as 19.1.0",
            validate_config.validate(configuration),
        )

    def test_approval_shows_config_and_defaults_to_rejection(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / approve_config.CONFIG).write_text(
                'name = "visible"\n', encoding="utf-8"
            )
            output = io.StringIO()
            with (
                mock.patch.object(approve_config, "ROOT", root),
                mock.patch.object(approve_config.sys.stdin, "isatty", return_value=True),
                mock.patch("builtins.input", return_value=""),
                mock.patch.object(
                    approve_config, "show_config", side_effect=lambda path: path.read_bytes()
                ),
                redirect_stdout(output),
            ):
                self.assertEqual(approve_config.main(), 1)
            self.assertIn("Reviewing file 1/1", output.getvalue())
            self.assertFalse((root / approve_config.APPROVAL).exists())

            with (
                mock.patch.object(approve_config, "ROOT", root),
                mock.patch.object(approve_config.sys.stdin, "isatty", return_value=True),
                mock.patch("builtins.input", return_value="y"),
                mock.patch.object(
                    approve_config, "show_config", side_effect=lambda path: path.read_bytes()
                ),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(approve_config.main(), 0)
            approve_config.require_approval(root)

    def test_bootstrap_approval_is_bound_to_config_content(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / approve_config.CONFIG
            config_path.write_text("version = 1\n", encoding="utf-8")
            with self.assertRaises(approve_config.ApprovalError):
                approve_config.require_approval(root)
            approve_config.write_approval(root)
            approve_config.require_approval(root)
            config_path.write_text("version = 2\n", encoding="utf-8")
            with self.assertRaises(approve_config.ApprovalError):
                approve_config.require_approval(root)

    def test_bootstrap_approval_can_edit_then_review_latest_content(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config_path = root / approve_config.CONFIG
            config_path.write_text('name = "before"\n', encoding="utf-8")

            def edit(_path: Path) -> bool:
                config_path.write_text('name = "after"\n', encoding="utf-8")
                return True

            output = io.StringIO()
            with (
                mock.patch.object(approve_config, "ROOT", root),
                mock.patch.object(approve_config.sys.stdin, "isatty", return_value=True),
                mock.patch.object(approve_config, "edit_config", side_effect=edit),
                mock.patch.object(
                    approve_config, "show_config", side_effect=lambda path: path.read_bytes()
                ),
                mock.patch("builtins.input", side_effect=["e", "a"]),
                redirect_stdout(output),
            ):
                self.assertEqual(approve_config.main(), 0)
            self.assertEqual(output.getvalue().count("Reviewing file 1/1"), 2)
            approve_config.require_approval(root)

    def test_unavailable_editor_prints_retry_command(self) -> None:
        error = io.StringIO()
        with (
            mock.patch.dict(approve_config.os.environ, {"EDITOR": "missing-editor --wait"}),
            mock.patch.object(approve_config.subprocess, "run", side_effect=FileNotFoundError("missing")),
            redirect_stderr(error),
        ):
            self.assertFalse(approve_config.edit_config(Path("project.config.toml")))
        self.assertIn(
            "EDITOR=vi python3 .agents/skills/bootstrap-project/scripts/approve_config.py",
            error.getvalue(),
        )

    def test_repository_guide_preserves_managed_extensions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            guide_path = root / "AGENTS.md"
            baseline = init_repository.files(config(), root=root)[guide_path]
            extended = baseline + "\n<!-- MANAGED -->\nextra rules\n"
            guide_path.write_text(extended, encoding="utf-8")

            self.assertEqual(
                init_repository.files(config(), root=root)[guide_path], extended
            )

    def test_container_targets_follow_configuration(self) -> None:
        enabled = init_structure.structure_plan(config(containers=True))
        disabled = init_structure.structure_plan(config(containers=False))
        container_paths = {
            Path("compose.yaml"),
            Path("backend/Dockerfile"),
            Path("backend/.dockerignore"),
            Path("frontend/Dockerfile"),
            Path("frontend/.dockerignore"),
            Path("frontend/nginx.conf"),
        }
        self.assertTrue(container_paths <= set(enabled.files))
        self.assertTrue(container_paths.isdisjoint(disabled.files))

    def test_apply_creates_placeholders_and_preserves_existing_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            existing = root / "backend/src/app/main.py"
            existing.parent.mkdir(parents=True)
            existing.write_text("# user content\n", encoding="utf-8")

            plan = init_structure.structure_plan(config(), root=root)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(init_structure.process_plan(plan, root, "check"), 1)
                result = init_structure.process_plan(plan, root, "apply")
                self.assertEqual(init_structure.process_plan(plan, root, "check"), 0)
            self.assertEqual(result, 0)
            self.assertEqual(existing.read_text(encoding="utf-8"), "# user content\n")
            compose = root / "compose.yaml"
            self.assertTrue(compose.is_file())
            self.assertIn(
                generator_support.PLACEHOLDER_MARKER,
                compose.read_text(encoding="utf-8"),
            )

    def test_all_generators_replace_their_placeholders_without_force(self) -> None:
        configuration = config()
        generators = (
            init_structure.manifest_files,
            init_structure.frontend_files,
            init_structure.backend_files,
            init_structure.environment_files,
            init_structure.persistence_files,
            init_structure.repository_files,
            init_structure.health_files,
            init_structure.container_files,
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            plan = init_structure.structure_plan(configuration, root=root)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(init_structure.process_plan(plan, root, "apply"), 0)
                for generator in generators:
                    expected = {
                        root / path.relative_to(init_structure.ROOT): content
                        for path, content in generator(configuration).items()
                    }
                    self.assertEqual(
                        generator_support.process_files(expected, root, "apply"), 0
                    )
            for relative in plan.files:
                content = (root / relative).read_text(encoding="utf-8")
                self.assertFalse(
                    generator_support.is_placeholder(relative, content), relative
                )

    def test_bootstrap_runs_structure_before_content_generators(self) -> None:
        stages = bootstrap.plan(config(), "dry-run", Path("project.config.toml"))
        self.assertEqual(stages[0].name, "1-project-structure")
        self.assertIn("init_structure.py", " ".join(stages[0].command or []))

    def test_bootstrap_check_explains_pre_feature_scope(self) -> None:
        output = io.StringIO()
        stage = bootstrap.Stage("expected-stop", ["check"], bootstrap.ROOT)
        with (
            mock.patch.object(sys, "argv", ["bootstrap.py", "--check"]),
            mock.patch.object(bootstrap, "run", side_effect=[0, 1]),
            mock.patch.object(bootstrap, "load_config", return_value=config()),
            mock.patch.object(bootstrap, "plan", return_value=[stage]),
            redirect_stdout(output),
        ):
            self.assertEqual(bootstrap.main(), 1)
        self.assertIn("exact pre-feature bootstrap baseline", output.getvalue())
        self.assertIn("project verify scripts", output.getvalue())


if __name__ == "__main__":
    unittest.main()
