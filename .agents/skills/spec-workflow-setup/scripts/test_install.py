#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name("install.py")
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location("spec_workflow_install", SCRIPT)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "backend").mkdir()
        (self.root / "frontend").mkdir()
        (self.root / "openspec").mkdir()
        (self.root / "openspec/config.yaml").write_text("schema: spec-driven\n")
        (self.root / "compose.yaml").write_text("services: {}\n")
        for skill in module.REQUIRED_SKILLS:
            path = self.root / ".agents/skills" / skill
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text(f"---\nname: {skill}\ndescription: test\n---\n")
        module.init_config(self.root)
        import approve_config

        self.approval = approve_config
        self.approval.write_approval(self.root)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_apply_is_idempotent_and_preserves_project_scripts(self) -> None:
        config = module.load_config(self.root)
        module.validate_project_facts(self.root, config)
        module.install(self.root, config, dry_run=False, force=False)
        custom = self.root / "scripts/verify.sh"
        custom.write_text("#!/usr/bin/env bash\necho custom\n")
        module.install(self.root, config, dry_run=False, force=False)
        self.assertEqual(custom.read_text(), "#!/usr/bin/env bash\necho custom\n")
        agents = (self.root / "AGENTS.md").read_text()
        self.assertEqual(agents.count(module.START), 1)
        self.assertEqual(agents.count(module.END), 1)

    def test_documentation_skill_is_required_and_routed_before_verification(self) -> None:
        self.assertIn("project-documentation", module.REQUIRED_SKILLS)
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        agents = (self.root / "AGENTS.md").read_text()
        self.assertLess(
            agents.index("$project-documentation"),
            agents.index("$delivery-verification"),
        )

    def test_secret_delivery_skill_and_gate_are_installed(self) -> None:
        self.assertIn("secret-delivery-safety", module.REQUIRED_SKILLS)
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)

        gate = self.root / "scripts/verify-secrets.sh"
        self.assertTrue(gate.is_file())
        self.assertTrue(gate.stat().st_mode & 0o111)
        self.assertIn("./scripts/verify-secrets.sh", (self.root / "scripts/verify.sh").read_text())
        agents = (self.root / "AGENTS.md").read_text()
        self.assertIn("$secret-delivery-safety", agents)

    def test_secret_gate_rejects_tracked_env_without_printing_value(self) -> None:
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.invalid"],
            cwd=self.root,
            check=True,
        )
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.root, check=True)
        (self.root / ".env.example").write_text("APP_ENV=production\n")
        subprocess.run(
            ["git", "add", ".env.example", "scripts/verify-secrets.sh"],
            cwd=self.root,
            check=True,
        )
        gate = subprocess.run(
            [str(self.root / "scripts/verify-secrets.sh")],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(gate.returncode, 0, gate.stderr)

        secret_value = "must-not-appear-in-output"
        (self.root / ".env.production").write_text(f"API_KEY={secret_value}\n")
        subprocess.run(["git", "add", "-f", ".env.production"], cwd=self.root, check=True)
        gate = subprocess.run(
            [str(self.root / "scripts/verify-secrets.sh")],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(gate.returncode, 1)
        self.assertIn("tracked-sensitive-file: .env.production", gate.stderr)
        self.assertNotIn(secret_value, gate.stderr)

    def test_secret_gate_rejects_frontend_build_and_example_leaks(self) -> None:
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        gate_path = self.root / "scripts/verify-secrets.sh"

        cases = (
            (
                self.root / "frontend/src/config.ts",
                'export const VITE_' + 'API_KEY = "placeholder";\n',
                "browser-visible-sensitive-name: frontend/src/config.ts",
            ),
            (
                self.root / "backend/Dockerfile",
                "FROM python:3.12-slim\nARG API_KEY\n",
                "docker-build-sensitive-input: backend/Dockerfile",
            ),
            (
                self.root / "backend/.env.example",
                "API_KEY=must-not-appear-in-output\n",
                "nonempty-sensitive-example: backend/.env.example",
            ),
        )
        for path, content, expected in cases:
            with self.subTest(path=path):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content)
                result = subprocess.run(
                    [str(gate_path)],
                    cwd=self.root,
                    text=True,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 1)
                self.assertIn(expected, result.stderr)
                self.assertNotIn("must-not-appear-in-output", result.stderr)
                path.unlink()

    @unittest.skipUnless(shutil.which("gitleaks"), "Gitleaks is not installed")
    def test_secret_gate_runs_gitleaks_and_redacts_detected_value(self) -> None:
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.invalid"],
            cwd=self.root,
            check=True,
        )
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.root, check=True)
        probe = "AKIA" + "ABCDEFGHIJKLMNOP"
        source = self.root / "probe.txt"
        source.write_text(f"credential={probe}\n")
        subprocess.run(["git", "add", "probe.txt"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-qm", "probe"], cwd=self.root, check=True)

        result = subprocess.run(
            [str(self.root / "scripts/verify-secrets.sh")],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("gitleaks-detected-or-failed: repository history", result.stderr)
        self.assertNotIn(probe, result.stderr)

    def test_safe_archive_sync_policy_is_installed(self) -> None:
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        agents = (self.root / "AGENTS.md").read_text()
        self.assertIn("automatically sync all delta specs", agents)
        self.assertIn("do not ask for confirmation in that safe case", agents)
        self.assertIn("any REMOVED requirement", agents)
        self.assertIn("an ambiguous RENAMED requirement", agents)
        self.assertIn("incomplete verification", agents)

    def test_apply_requires_current_human_approval(self) -> None:
        config = module.load_config(self.root)
        (self.root / self.approval.APPROVAL).unlink()
        with self.assertRaises(module.InstallError):
            module.install(self.root, config, dry_run=False, force=False)
        module.install(self.root, config, dry_run=True, force=False)
        self.approval.write_approval(self.root)
        (self.root / "openspec/config.yaml").write_text("schema: changed\n")
        with self.assertRaises(module.InstallError):
            module.install(self.root, config, dry_run=False, force=False)

    def test_approval_shows_both_configs_and_defaults_to_rejection(self) -> None:
        (self.root / self.approval.APPROVAL).unlink()
        output = io.StringIO()
        shown = mock.Mock(side_effect=lambda path: path.read_bytes())
        with (
            mock.patch.object(self.approval, "ROOT", self.root),
            mock.patch.object(self.approval.sys.stdin, "isatty", return_value=True),
            mock.patch("builtins.input", return_value=""),
            mock.patch.object(self.approval, "show_config", shown),
            redirect_stdout(output),
        ):
            self.assertEqual(self.approval.main(), 1)
        rendered = output.getvalue()
        self.assertIn("Reviewing file 1/2", rendered)
        shown.assert_called_once_with(self.root / "spec-workflow.config.toml")
        self.assertFalse((self.root / self.approval.APPROVAL).exists())

        with (
            mock.patch.object(self.approval, "ROOT", self.root),
            mock.patch.object(self.approval.sys.stdin, "isatty", return_value=True),
            mock.patch("builtins.input", return_value="yes"),
            mock.patch.object(
                self.approval, "show_config", side_effect=lambda path: path.read_bytes()
            ),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(self.approval.main(), 0)
        self.approval.require_approval(self.root)

    def test_config_approval_can_edit_then_review_latest_content(self) -> None:
        def edit(path: Path) -> bool:
            path.write_text("schema: edited\n")
            return True

        output = io.StringIO()
        with (
            mock.patch.object(self.approval, "ROOT", self.root),
            mock.patch.object(self.approval.sys.stdin, "isatty", return_value=True),
            mock.patch.object(self.approval, "edit_config", side_effect=edit),
            mock.patch.object(
                self.approval, "show_config", side_effect=lambda path: path.read_bytes()
            ),
            mock.patch("builtins.input", side_effect=["a", "e", "a"]),
            redirect_stdout(output),
        ):
            self.assertEqual(self.approval.main(), 0)
        self.assertIn("Reviewing file 2/2", output.getvalue())
        self.approval.require_approval(self.root)

    def test_unavailable_editor_prints_retry_command(self) -> None:
        error = io.StringIO()
        with (
            mock.patch.dict(self.approval.os.environ, {"EDITOR": "missing-editor --wait"}),
            mock.patch.object(
                self.approval.subprocess,
                "run",
                side_effect=FileNotFoundError("missing"),
            ),
            redirect_stderr(error),
        ):
            self.assertFalse(self.approval.edit_config(Path("openspec/config.yaml")))
        self.assertIn(
            "EDITOR=vi python3 .agents/skills/spec-workflow-setup/scripts/approve_config.py",
            error.getvalue(),
        )

    def test_force_replaces_scripts(self) -> None:
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        target = self.root / "scripts/verify.sh"
        target.write_text("custom")
        module.install(self.root, config, dry_run=False, force=True)
        self.assertIn("openspec validate --specs --strict", target.read_text())

    def test_check_validates_shell_and_permissions(self) -> None:
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        module.check(self.root, config)

    def load_generated_approval(self):
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        script = self.root / "scripts/spec-approval.py"
        approval_spec = importlib.util.spec_from_file_location(
            "generated_spec_approval", script
        )
        assert approval_spec and approval_spec.loader
        approval = importlib.util.module_from_spec(approval_spec)
        approval_spec.loader.exec_module(approval)
        return approval

    def test_source_approval_is_human_content_bound_and_path_specific(self) -> None:
        approval = self.load_generated_approval()
        source = self.root / "docs/product"
        source.mkdir(parents=True)
        (source / "README.md").write_text("# Visible requirement\n")

        output = io.StringIO()
        with (
            mock.patch.object(approval.sys.stdin, "isatty", return_value=True),
            mock.patch.object(approval, "show_file", side_effect=lambda path: path.read_bytes()),
            mock.patch("builtins.input", return_value=""),
            redirect_stdout(output),
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(approval.main(["approve-source", "docs/product"]), 1)
        self.assertIn("Reviewing file 1/1", output.getvalue())
        with redirect_stderr(io.StringIO()):
            self.assertEqual(approval.main(["check-source", "docs/product"]), 1)

        def change_during_review(_prompt: str) -> str:
            (source / "README.md").write_text("# Changed during review\n")
            return "y"

        with (
            mock.patch.object(approval.sys.stdin, "isatty", return_value=True),
            mock.patch.object(approval, "show_file", side_effect=lambda path: path.read_bytes()),
            mock.patch("builtins.input", side_effect=change_during_review),
            redirect_stdout(io.StringIO()),
            redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(approval.main(["approve-source", "docs/product"]), 1)

        (source / "README.md").write_text("# Visible requirement\n")
        with (
            mock.patch.object(approval.sys.stdin, "isatty", return_value=True),
            mock.patch.object(approval, "show_file", side_effect=lambda path: path.read_bytes()),
            mock.patch("builtins.input", return_value="y"),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(approval.main(["approve-source", "docs/product"]), 0)
        self.assertEqual(approval.main(["check-source", "docs/product"]), 0)

        (source / "README.md").write_text("# Changed requirement\n")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(approval.main(["check-source", "docs/product"]), 1)

        (source / "linked.md").symlink_to(source / "README.md")
        with self.assertRaises(approval.ApprovalError):
            approval.source_target("docs/product")
        (source / "linked.md").unlink()

        bug = self.root / "docs/bugs/bug-1.md"
        bug.parent.mkdir(parents=True)
        bug.write_text("# Bug source\n")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(approval.main(["check-source", "docs/bugs/bug-1.md"]), 1)

    def test_change_approval_ignores_execution_state_but_binds_planning(self) -> None:
        approval = self.load_generated_approval()
        change = self.root / "openspec/changes/add-item"
        change.mkdir(parents=True)
        (change / "proposal.md").write_text("# Proposal\n")
        (change / "tasks.md").write_text("- [ ] implement\n")
        contracts = change / "contracts"
        contracts.mkdir()
        (contracts / "api.yaml").write_text("openapi: 3.1.0\n")

        with (
            mock.patch.object(approval.sys.stdin, "isatty", return_value=True),
            mock.patch.object(approval, "show_file", side_effect=lambda path: path.read_bytes()),
            mock.patch("builtins.input", return_value="y"),
            redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(approval.main(["approve-change", "add-item"]), 0)
        self.assertEqual(approval.main(["check-change", "add-item"]), 0)

        (change / "tasks.md").write_text("- [x] implement\n")
        (change / "verification-report.md").write_text("Final status: PASS\n")
        self.assertEqual(approval.main(["check-change", "add-item"]), 0)

        (contracts / "api.yaml").write_text("openapi: 3.1.1\n")
        with redirect_stderr(io.StringIO()):
            self.assertEqual(approval.main(["check-change", "add-item"]), 1)

    def test_source_approval_edits_only_current_file_then_reviews_again(self) -> None:
        approval = self.load_generated_approval()
        source = self.root / "docs/product"
        source.mkdir(parents=True)
        requirement = source / "README.md"
        requirement.write_text("# Before\n")

        def edit(path: Path) -> bool:
            self.assertEqual(path.name, "README.md")
            path.write_text("# After\n")
            return True

        output = io.StringIO()
        with (
            mock.patch.object(approval.sys.stdin, "isatty", return_value=True),
            mock.patch.object(approval, "edit_file", side_effect=edit),
            mock.patch.object(approval, "show_file", side_effect=lambda path: path.read_bytes()),
            mock.patch("builtins.input", side_effect=["e", "a"]),
            redirect_stdout(output),
        ):
            self.assertEqual(approval.main(["approve-source", "docs/product"]), 0)
        self.assertEqual(output.getvalue().count("Reviewing file 1/1"), 2)
        self.assertEqual(approval.main(["check-source", "docs/product"]), 0)

    def test_file_review_uses_configured_pager(self) -> None:
        approval = self.load_generated_approval()
        source = approval.REPO_ROOT / "docs/product/README.md"
        source.parent.mkdir(parents=True)
        source.write_text("# Long requirement\n")
        completed = mock.Mock(returncode=0)

        with (
            mock.patch.dict(approval.os.environ, {"PAGER": "less -R"}),
            mock.patch.object(approval.subprocess, "run", return_value=completed) as run,
        ):
            self.assertEqual(approval.show_file(source), source.read_bytes())
        args, kwargs = run.call_args
        self.assertEqual(args[0], ["less", "-R"])
        self.assertIn("# Long requirement", kwargs["input"])
        self.assertTrue(kwargs["text"])

    def test_check_rejects_stale_managed_agents_block(self) -> None:
        config = module.load_config(self.root)
        module.install(self.root, config, dry_run=False, force=False)
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text().replace("Before Explore", "Before thinking"))
        with self.assertRaises(module.InstallError):
            module.check(self.root, config)

    def test_malformed_agents_markers_are_rejected(self) -> None:
        with self.assertRaises(module.InstallError):
            module.managed_agents(module.START + "\n")

    def test_global_engineering_skills_are_accepted(self) -> None:
        for skill in module.REQUIRED_SKILLS:
            local = self.root / ".agents/skills" / skill / "SKILL.md"
            local.unlink()
            global_skill = self.root / "global-skills" / "skills" / skill
            global_skill.mkdir(parents=True)
            (global_skill / "SKILL.md").write_text("---\nname: test\ndescription: test\n---\n")
        config = module.load_config(self.root)
        with mock.patch.dict("os.environ", {"CODEX_HOME": str(self.root / "global-skills")}):
            module.validate_project_facts(self.root, config)


if __name__ == "__main__":
    unittest.main()
