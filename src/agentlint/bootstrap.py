"""Stack-aware smart bootstrapper and secret ignore shield helpers."""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_JS_FRAMEWORK_MAP: list[tuple[str, str]] = [
    ("next", "Next.js"),
    ("react", "React"),
    ("vite", "Vite"),
    ("vue", "Vue"),
    ("svelte", "Svelte"),
    ("tailwindcss", "Tailwind CSS"),
    ("@supabase/supabase-js", "Supabase"),
    ("prisma", "Prisma"),
    ("@prisma/client", "Prisma"),
    ("drizzle-orm", "Drizzle ORM"),
    ("vitest", "Vitest"),
    ("jest", "Jest"),
    ("@playwright/test", "Playwright"),
    ("eslint", "ESLint"),
    ("@biomejs/biome", "Biome"),
]

_PY_FRAMEWORK_MAP: list[tuple[str, str]] = [
    ("fastapi", "FastAPI"),
    ("django", "Django"),
    ("flask", "Flask"),
    ("pydantic", "Pydantic"),
    ("pytest", "Pytest"),
    ("ruff", "Ruff"),
    ("mypy", "Mypy"),
]

_CODE_DIRS = [
    "app",
    "src",
    "components",
    "lib",
    "api",
    "server",
    "tests",
    "test",
    "docs",
    "scripts",
    "supabase",
    "prisma",
]

_GITIGNORE_SHIELD_LINES = [
    ".env",
    ".env.*",
    "!.env.example",
    "*.pem",
    "*.key",
]

_AI_IGNORE_SHIELD_LINES = [
    ".env",
    ".env.*",
    "!.env.example",
    "*.pem",
    "*.key",
    "id_rsa",
    "id_ed25519",
    ".git/",
    "node_modules/",
    ".venv/",
]


@dataclass
class StackProfile:
    languages: list[str] = field(default_factory=list)
    frameworks: list[str] = field(default_factory=list)
    package_manager: str | None = None
    commands: dict[str, str] = field(default_factory=dict)
    directories: list[str] = field(default_factory=list)


def _add_unique(items: list[str], value: str) -> None:
    if value not in items:
        items.append(value)


def _read_package_json(root: Path) -> dict[str, Any] | None:
    pkg_path = root / "package.json"
    if not pkg_path.is_file():
        return None
    try:
        data = json.loads(pkg_path.read_text(encoding="utf-8", errors="replace"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def _detect_node_pm(root: Path) -> str:
    if (root / "pnpm-lock.yaml").is_file():
        return "pnpm"
    if (root / "bun.lock").is_file() or (root / "bun.lockb").is_file():
        return "bun"
    if (root / "yarn.lock").is_file():
        return "yarn"
    return "npm"


def _read_pyproject(root: Path) -> dict[str, Any] | None:
    pyproj = root / "pyproject.toml"
    if not pyproj.is_file():
        return None
    try:
        data = tomllib.loads(pyproj.read_text(encoding="utf-8", errors="replace"))
        return data if isinstance(data, dict) else None
    except (OSError, tomllib.TOMLDecodeError):
        return None


def detect_stack(root: Path) -> StackProfile:
    """Detect languages, frameworks, package managers, verified scripts, and directories."""
    root = root.resolve()
    profile = StackProfile()

    # 1. Node / TypeScript
    pkg = _read_package_json(root)
    if pkg is not None:
        pm = _detect_node_pm(root)
        profile.package_manager = pm
        deps: dict[str, Any] = {}
        for section in ("dependencies", "devDependencies", "peerDependencies"):
            sec = pkg.get(section)
            if isinstance(sec, dict):
                deps.update(sec)

        if (root / "tsconfig.json").is_file() or "typescript" in deps:
            _add_unique(profile.languages, "TypeScript")
        else:
            _add_unique(profile.languages, "JavaScript")

        for pkg_name, label in _JS_FRAMEWORK_MAP:
            if pkg_name in deps:
                _add_unique(profile.frameworks, label)

        scripts = pkg.get("scripts")
        if isinstance(scripts, dict):
            for key in ("dev", "build", "test", "lint", "typecheck"):
                if key in scripts and isinstance(scripts[key], str):
                    profile.commands[key] = f"{pm} run {key}"

    # 2. Python
    pyproject = _read_pyproject(root)
    req_txt = root / "requirements.txt"
    if pyproject is not None or req_txt.is_file():
        _add_unique(profile.languages, "Python")
        if (root / "uv.lock").is_file():
            py_runner = "uv run"
            if profile.package_manager is None:
                profile.package_manager = "uv"
        elif (root / "poetry.lock").is_file():
            py_runner = "poetry run"
            if profile.package_manager is None:
                profile.package_manager = "poetry"
        else:
            py_runner = "python -m"
            if profile.package_manager is None:
                profile.package_manager = "pip"

        py_deps_blob = ""
        if pyproject is not None:
            py_deps_blob += json.dumps(pyproject).lower()
        if req_txt.is_file():
            try:
                py_deps_blob += "\n" + req_txt.read_text(encoding="utf-8", errors="replace").lower()
            except OSError:
                pass

        for dep_name, label in _PY_FRAMEWORK_MAP:
            if dep_name in py_deps_blob:
                _add_unique(profile.frameworks, label)

        if "test" not in profile.commands:
            if "pytest" in py_deps_blob:
                profile.commands["test"] = f"{py_runner} pytest"
            elif (root / "tests").is_dir():
                profile.commands["test"] = "python -m unittest discover -s tests"
        if "lint" not in profile.commands and "ruff" in py_deps_blob:
            profile.commands["lint"] = f"{py_runner} ruff check ."

    # 3. Go & Rust
    if (root / "go.mod").is_file():
        _add_unique(profile.languages, "Go")
        if "test" not in profile.commands:
            profile.commands["test"] = "go test ./..."
        if "build" not in profile.commands:
            profile.commands["build"] = "go build ./..."

    if (root / "Cargo.toml").is_file():
        _add_unique(profile.languages, "Rust")
        if "test" not in profile.commands:
            profile.commands["test"] = "cargo test"
        if "lint" not in profile.commands:
            profile.commands["lint"] = "cargo clippy"

    # 4. Existing code directories
    for d in _CODE_DIRS:
        if (root / d).is_dir():
            profile.directories.append(f"{d}/")

    return profile


def render_smart_agents_md(root: Path, profile: StackProfile | None = None) -> str:
    """Render a stack-accurate AGENTS.md tailored to the detected project."""
    root = root.resolve()
    prof = profile or detect_stack(root)
    project_name = root.name or "Project"

    stack_parts = prof.languages + prof.frameworks
    stack_summary = ", ".join(stack_parts) if stack_parts else "General software project"

    lines = [
        "# AGENTS.md",
        "",
        "## Project Overview",
        "",
        f"- **Repository**: `{project_name}`",
        f"- **Detected Stack**: {stack_summary}",
    ]
    if prof.package_manager:
        lines.append(f"- **Package Manager**: `{prof.package_manager}`")

    lines.extend(["", "## Verified Commands", ""])
    if prof.commands:
        for label, cmd in prof.commands.items():
            lines.append(f"- **{label}**: `{cmd}`")
    else:
        lines.append("- Add your verified build and test commands here.")

    if prof.directories:
        lines.extend(["", "## Repository Structure", ""])
        for d in prof.directories:
            lines.append(f"- `{d}`")

    lines.extend(
        [
            "",
            "## Coding & Security Guardrails",
            "",
            "- Keep changes small, focused, and verified with the project test command above.",
            "- Never commit or read `.env` files, API keys, tokens, or private keys into prompts or configs.",
            "- Do not weaken sandbox, approval, or permission settings in repository config files.",
            "- Run `agentlint check .` before finishing edits to agent instructions or MCP configs.",
            "",
        ]
    )
    return "\n".join(lines)


def _merge_ignore_lines(
    path: Path, required_lines: list[str], dry_run: bool
) -> int:
    existing_lines: list[str] = []
    if path.is_file():
        try:
            existing_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            existing_lines = []

    existing_set = {line.strip() for line in existing_lines if line.strip()}
    missing = [line for line in required_lines if line not in existing_set]
    if not missing:
        return 0

    if not dry_run:
        new_lines = list(existing_lines)
        if new_lines and new_lines[-1].strip():
            new_lines.append("")
        if "# agentlint secret shield" not in existing_set:
            new_lines.append("# agentlint secret shield")
        new_lines.extend(missing)
        path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")

    return len(missing)


def ensure_ignore_shields(
    root: Path, dry_run: bool = False
) -> list[tuple[str, int]]:
    """Idempotently ensure .gitignore, .cursorignore, and .claudeignore shield secrets."""
    root = root.resolve()
    targets: list[tuple[str, list[str]]] = [
        (".gitignore", _GITIGNORE_SHIELD_LINES),
        (".cursorignore", _AI_IGNORE_SHIELD_LINES),
        (".claudeignore", _AI_IGNORE_SHIELD_LINES),
    ]
    results: list[tuple[str, int]] = []
    for rel_name, required in targets:
        added = _merge_ignore_lines(root / rel_name, required, dry_run=dry_run)
        results.append((rel_name, added))
    return results
