#!/usr/bin/env python3
"""Generate runnable React, Vite, Tailwind, ESLint, and Vitest configuration."""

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
    typescript = config["frontend"]["language"] == "typescript"
    code = "ts" if typescript else "js"
    component = "tsx" if typescript else "jsx"
    config_file = "tsconfig.json" if typescript else "jsconfig.json"
    compiler = {
        "compilerOptions": {
            "target": "ES2022",
            "useDefineForClassFields": True,
            "lib": ["ES2022", "DOM", "DOM.Iterable"],
            "allowJs": not typescript,
            "checkJs": not typescript,
            "skipLibCheck": True,
            "esModuleInterop": True,
            "allowSyntheticDefaultImports": True,
            "strict": True,
            "forceConsistentCasingInFileNames": True,
            "module": "ESNext",
            "moduleResolution": "Bundler",
            "resolveJsonModule": True,
            "isolatedModules": True,
            "noEmit": True,
            "jsx": "react-jsx",
            "types": ["vite/client"],
            "baseUrl": ".",
            "paths": {"@/*": ["src/*"]},
        },
        "include": ["src", "test", "vite.config.*"],
    }
    import json

    vite = f"""import path from "node:path";
import {{ fileURLToPath }} from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import {{ defineConfig }} from "vitest/config";

const rootDir = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({{
  plugins: [react(), tailwindcss()],
  resolve: {{ alias: {{ "@": path.resolve(rootDir, "src") }} }},
  test: {{ environment: "jsdom", setupFiles: "./test/setup.{code}" }},
}});
"""
    eslint = """import js from "@eslint/js";
import globals from "globals";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";

export default [
  { ignores: ["dist"] },
  { files: ["**/*.{js,jsx}"], languageOptions: { ecmaVersion: 2022, globals: globals.browser, parserOptions: { ecmaFeatures: { jsx: true }, sourceType: "module" } }, plugins: { "react-hooks": reactHooks, "react-refresh": reactRefresh }, rules: { ...js.configs.recommended.rules, ...reactHooks.configs.recommended.rules, "react-refresh/only-export-components": ["warn", { allowConstantExport: true }] } },
];
"""
    if typescript:
        eslint = """import js from "@eslint/js";
import globals from "globals";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist"] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  { files: ["**/*.{ts,tsx}"], languageOptions: { globals: globals.browser }, plugins: { "react-hooks": reactHooks, "react-refresh": reactRefresh }, rules: { ...reactHooks.configs.recommended.rules, "react-refresh/only-export-components": ["warn", { allowConstantExport: true }] } },
);
"""
    main = f"""import React from "react";
import ReactDOM from "react-dom/client";
import App from "./app/App";
import "./ui/styles.css";

const root = document.getElementById("root");
if (!root) throw new Error("Missing root element");

ReactDOM.createRoot(root).render(
  React.createElement(React.StrictMode, null, React.createElement(App)),
);
"""
    return {
        **(
            {
                ROOT / "frontend/pnpm-workspace.yaml": "allowBuilds:\n  esbuild: true\n"
            }
            if config["frontend"]["package_manager"] == "pnpm"
            else {}
        ),
        ROOT / "frontend/index.html": """<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width=device-width, initial-scale=1.0" /><title>App</title></head><body><div id="root"></div><script type="module" src="/src/main."""
        + component
        + """"></script></body></html>
""",
        ROOT / f"frontend/vite.config.{code}": vite,
        ROOT / "frontend/eslint.config.js": eslint,
        ROOT / f"frontend/{config_file}": json.dumps(compiler, indent=2) + "\n",
        ROOT / f"frontend/src/main.{component}": main,
        ROOT / f"frontend/src/app/App.{component}": """export default function App() {
  return <main className="min-h-screen bg-slate-950 p-8 text-slate-100"><h1 className="text-3xl font-semibold">Project ready</h1></main>;
}
""",
        ROOT / "frontend/src/ui/styles.css": '@import "tailwindcss";\n',
        ROOT
        / f"frontend/test/setup.{code}": 'import "@testing-library/jest-dom/vitest";\n',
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
        print(f"ERROR: unable to build frontend configuration: {exc}")
        return 2
    return process_files(expected, ROOT, mode, args.force)


if __name__ == "__main__":
    sys.exit(main())
