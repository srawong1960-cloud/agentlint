# `agentlint` v0.3.0 — Vibe Doctor & Safety Harness Design

## 1. Intent and Why

`agentlint` v0.2.0 is a fast, zero-dependency linter and MCP server that catches bugs and security flaws in *existing* AI agent configuration files. However, most **Vibe Coders**—developers building software rapidly via natural-language prompting in Cursor, OpenAI Codex, Claude Code, Windsurf, and GitHub Copilot—hit failures *before* a linter even runs:

1. **Context Rot**: Starting a project without a stack-accurate `AGENTS.md`, or letting `AGENTS.md` drift away from real `package.json` / `pyproject.toml` scripts and folder structures, causing agents to hallucinate patterns and break working code after a few sessions.
2. **Secret Sprawl**: Leaving `.env` or private key files exposed to both Git commits (missing `.gitignore` rules) and AI context indexing (missing `.cursorignore` / `.claudeignore`), with no local pre-commit safety net to block accidental `git push` leaks.
3. **Lack of Immediate, Actionable Feedback**: Vibe coders need an at-a-glance health score (`0–100`, Grade `A–F`) with copy-paste 1-command fixes rather than raw rule IDs alone, and potential adopters on GitHub judge open-source tools in 5 seconds by visual polish, clear docs, and zero-friction onboarding.

**Goal of v0.3.0**: Transform `agentlint` into the essential **"Vibe Doctor & Safety Harness"**—an offline, zero-dependency project doctor, stack-aware bootstrapper, and local Git shield, backed by flagship-grade open-source documentation and visual presentation.

---

## 2. Goals, Non-Goals, and Anti-Goals

### Goals
1. **Vibe Readiness Doctor (`agentlint doctor`)**: Compute a deterministic 0–100 health score and letter grade (`A`–`F`) across four weighted pillars, rendered as a clean ANSI terminal scorecard (plus `json` and `markdown` formats and `--badge` shield snippet) with prioritized 1-command remediation steps.
2. **Vibe-Coding Hygiene Rules (`VIB001–VIB003`)**: Catch unignored `.env`/key files in `.gitignore` (`VIB001`), unshielded `.env`/key files exposed to AI indexing due to missing `.cursorignore`/`.claudeignore` (`VIB002`), and stale `npm`/`pnpm`/`yarn`/`bun` script commands in instruction files that do not exist in `package.json` (`VIB003`).
3. **Stack-Aware Smart Bootstrapper (`agentlint init --smart`)**: Automatically inspect local project manifests (`package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, lockfiles, directory layout) and generate a tailored `AGENTS.md` plus idempotent `.cursorignore`, `.claudeignore`, and `.gitignore` secret-protection entries.
4. **One-Command Local Git Shield (`agentlint shield`)**: Install, inspect, or remove a safe `.git/hooks/pre-commit` hook (`install`, `status`, `uninstall`) that blocks commits containing `agentlint` errors before secrets or backdoored configs ever leave the developer's machine.
5. **Expanded Auto-Fix & MCP Integration**: Extend `agentlint fix --shield-env` to auto-patch `.gitignore`/`.cursorignore`/`.claudeignore` for `.env*` protection, and add `agentlint_doctor` + `agentlint_init_preview` tools to `agentlint mcp`.
6. **Professional OSS Visual & Docs Upgrade**: Ship a crisp SVG terminal scorecard preview (`docs/assets/demo-doctor.svg`) in `README.md`, a zero-build static landing & documentation page (`docs/index.html` + GitHub Pages workflow), and complete 30-rule documentation.

### Non-Goals
- Scanning remote GitHub URLs over the network (excluded by user choice of Approach 1).
- Maintaining a separate TypeScript VS Code / Cursor extension in this repository.
- Calling external LLM APIs or requiring API keys.

### Anti-Goals (Strict Security & Maintainer Invariants)
- **Zero network, zero shell execution, zero telemetry**: Never import or call `urllib.request`, `http.client`, `socket`, `subprocess`, or `os.system`. Every feature must operate via deterministic local filesystem reads/writes using the Python 3.11+ standard library only.
- **Zero external runtime dependencies**: `dependencies = []` in `pyproject.toml` must remain untouched so `pip install agentlint` / `uvx agentlint` installs in under a second on every OS.
- **Zero PII or machine leakage**: Never embed local absolute paths, developer usernames, or real-prefix secret literals in source, docs, examples, or commits.

---

## 3. Constraints

- **Runtime**: Python 3.11+ (`3.11`, `3.12`, `3.13`, `3.14`) across Windows, macOS, and Linux.
- **Backward Compatibility**: All existing CLI subcommands (`check`, `fix`, `sync`, `stats`, `rules`, `init`, `mcp`), exit codes (`0`, `1`, `2`), config keys in `.agentlint.toml` / `[tool.agentlint]`, and all 27 v0.2.0 rule IDs remain backwards-compatible.
- **Self-Check Cleanliness**: `agentlint check . --fail-on warning` must continue passing with 0 findings on the `agentlint` repository itself.

---

## 4. Approaches Considered

1. **Approach 1: Vibe Doctor & Offline Safety Harness (Selected by user)**
   - Adds `doctor` (0–100 Vibe Score), `init --smart` (stack-aware `AGENTS.md` + ignore shields), `shield` (1-click local Git hook), `VIB001–VIB003` rules, expanded MCP tools, SVG terminal showcase, and GitHub Pages landing/docs site.
   - *Trade-offs*: 100% offline, single-language (Python stdlib), zero server cost, directly solves daily Vibe Coder pain points (Context Rot + Secret Sprawl), while keeping solo-maintainer burden very low.
2. **Approach 2: Vibe Doctor + Remote GitHub URL Scanner**
   - Adds `agentlint check https://github.com/...` on top of Approach 1.
   - *Trade-offs*: Convenient for pre-vetting third-party skills online, but introduces outbound HTTP networking, rate-limit handling, and conflicts with keeping the tool strictly offline/airgapped.
3. **Approach 3: Python CLI + TypeScript VS Code/Cursor Extension**
   - Adds real-time editor squiggles and a status-bar badge inside Cursor/VS Code.
   - *Trade-offs*: Best GUI discoverability, but splits the codebase across Python and TypeScript and doubles build/release maintenance for a solo maintainer.

---

## 5. Detailed Design

### 5.1 New Vibe-Coding Hygiene Rules (`VIB001–VIB003`)

Implemented in a new analyzer module `src/agentlint/analyzers/vibe.py` and run at the workspace level inside `scan_path()` (when `target` is a directory):

- **`VIB001` (`unignored-sensitive-file`, `ERROR`, category `vibe`)**
  - **Trigger**: A sensitive local file exists in the scanned workspace root or immediate subdirectories—matching `.env`, `.env.*` (excluding safe templates: `.env.example`, `.env.sample`, `.env.template`, `.env.dist`, `.env.test`), `*.pem`, `*.key`, `id_rsa`, `id_ed25519`, or `.npmrc` / `.pypirc`—AND `.gitignore` is either missing or lacks a pattern matching that file.
  - **Matching logic (builder's call)**: Use `fnmatch` / path-segment matching against non-comment lines in root `.gitignore` (handling leading `/`, `*`, `.env*`, `*.pem`, and `!` negation lines). Only trigger when a `.git` directory or `.gitignore` exists or when an actual `.env`/key file is present on disk, so clean repos without `.env` files never get noisy false positives.
- **`VIB002` (`ai-unshielded-secrets`, `WARNING`, category `vibe`)**
  - **Trigger**: Sensitive `.env` / private key files exist on disk (same safe-template exclusions as `VIB001`), AND neither `.cursorignore` nor `.claudeignore` exists with a pattern covering them.
  - **Remediation**: Run `agentlint fix --shield-env` or `agentlint init --smart`.
- **`VIB003` (`package-script-drift`, `WARNING`, category `vibe`)**
  - **Trigger**: `package.json` exists at repo root with a `"scripts"` object, and a root instruction file (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`) contains inline backtick or code-block commands matching `(?:npm|pnpm|yarn|bun)\s+run\s+([A-Za-z0-9_:-]+)` (or `(?:pnpm|yarn)\s+([A-Za-z0-9_:-]+)` excluding built-in lifecycle/CLI subcommands like `install`, `add`, `remove`, `dlx`, `exec`, `init`, `test`, `start`, `build` only if built-in—specifically: `test` and `start` still require a corresponding key in `package.json` `"scripts"`!), where the referenced script name is absent from `package.json["scripts"]`.

### 5.2 Vibe Readiness Doctor (`src/agentlint/doctor.py` & `agentlint doctor`)

Computes a `DoctorReport` from `ScanResult` + workspace inspection across 4 pillars totaling **100 points**:

| Pillar | Max Points | Deduction Rules |
| --- | --- | --- |
| **1. Security & Secret Shield** | 40 | `-20` per security/permission/secret `ERROR` (`SEC001–003`, `PRM001–004`, `MCP002`, `VIB001`); `-8` per security/vibe `WARNING` (`SEC004–006`, `MCP003`, `MCP005`, `VIB002`). Floor `0`. |
| **2. Context Hygiene & Anti-Rot** | 25 | `-15` if no root instruction file (`AGENTS.md` / `CLAUDE.md` / `.cursorrules`) exists; `-15` for `TOK002`; `-8` per `TOK001`, `TOK004`, `REF001`, `VIB003`; `-5` for `TOK003`. Floor `0`. |
| **3. Agent & Skill Config Integrity** | 20 | `-10` per `MCP001`, `MCP004`, `SKL001`, `SKL002`; `-5` per `SKL003`, `SKL004`, `CUR001`, `DRF002`; `-2` per `CUR002`, `DRF001`. Floor `0`. |
| **4. Git & CI Safety Net** | 15 | Full `15` pts if `.git/hooks/pre-commit` invokes `agentlint`, OR `.pre-commit-config.yaml` references `agentlint`, OR `.github/workflows/*.yml` invokes `agentlint`. `8` pts if `.gitignore` exists without `agentlint` hook/CI. `0` pts if inside a git repo with neither `.gitignore` nor hook/CI. (If not a git repo and no `.github/`, award `10` baseline pts and suggest `git init` + `agentlint shield install`.) |

- **Grading Scale**: `A` (`90–100`), `B` (`80–89`), `C` (`70–79`), `D` (`60–69`), `F` (`0–59`).
- **CLI Options**:
  - `agentlint doctor [path]`
  - `--format terminal|json|markdown` (default: `terminal` with Unicode box scorecard and ANSI progress bars; degrades cleanly with `--no-color` or ASCII fallback if stdout encoding isn't UTF-8)
  - `--badge`: Prints a ready-to-paste Shields.io Markdown badge reflecting the current score & grade (e.g., `![Vibe Score](https://img.shields.io/badge/vibe%20score-96%2F100%20(A)-brightgreen)`).
  - `--fail-under <INT>` (default `0`): Optional minimum score gate for CI (exits `1` if `score < fail_under`).

### 5.3 Stack-Aware Smart Bootstrapper (`src/agentlint/bootstrap.py` & `agentlint init --smart`)

- **Stack Detector (`detect_stack(root: Path) -> StackProfile`)** (pure file/JSON/TOML inspection):
  - **Node / TypeScript / Frontend**: Reads `package.json` (`dependencies`, `devDependencies`, `scripts`), detects package manager from lockfiles (`pnpm-lock.yaml` → `pnpm`, `bun.lock`/`bun.lockb` → `bun`, `yarn.lock` → `yarn`, default `npm`), detects frameworks/tools (`next`, `react`, `vite`, `vue`, `svelte`, `tailwindcss`, `@supabase/supabase-js`, `prisma`, `drizzle-orm`, `typescript`, `vitest`, `jest`, `@playwright/test`, `eslint`, `@biomejs/biome`).
  - **Python**: Reads `pyproject.toml` / `requirements.txt`, detects package runner (`uv.lock` → `uv run`, `poetry.lock` → `poetry run`, default `python -m`), detects frameworks/tools (`fastapi`, `django`, `flask`, `pydantic`, `pytest`, `ruff`, `mypy`).
  - **Go / Rust**: Detects `go.mod` (`go test ./...`, `go build ./...`) and `Cargo.toml` (`cargo test`, `cargo clippy`).
  - **Directory Map**: Lists existing top-level directories relevant to code (`app/`, `src/`, `components/`, `lib/`, `api/`, `server/`, `tests/`, `docs/`, `scripts/`, `supabase/`, `prisma/`).
- **Generated Artifacts when `--smart` is passed**:
  1. `AGENTS.md`: Tailored project overview, exact detected build/dev/test/lint commands (only commands proven to exist in `package.json` scripts or stack manifests!), actual directory map, and Vibe-Coding guardrails (small diffs, run tests before claiming done, never hardcode secrets or read `.env`).
  2. `.cursorignore` & `.claudeignore`: Created or idempotently updated to shield `.env`, `.env.*`, `!.env.example`, `*.pem`, `*.key`, `.git/`, `node_modules/`, `.venv/`.
  3. `.gitignore` secret entries: If `.gitignore` exists (or `--smart` creates one), ensures `.env`, `.env.*`, `!.env.example`, `*.pem`, `*.key` are present without duplicating lines.
- Backward compatibility: Plain `agentlint init` (without `--smart`) keeps its existing v0.2.0 behavior so existing tests and scripts remain unbroken; `--smart` activates stack detection + ignore shield setup.

### 5.4 One-Command Local Git Shield (`src/agentlint/shield.py` & `agentlint shield`)

- Subcommands: `agentlint shield install [path] [--force]`, `agentlint shield status [path]`, `agentlint shield uninstall [path]`.
- Hook file location: `<repo_root>/.git/hooks/pre-commit`.
- Marker comment: `# managed-by: agentlint-shield`.
- Hook script (`#!/bin/sh`):
  ```sh
  #!/bin/sh
  # managed-by: agentlint-shield
  if command -v agentlint >/dev/null 2>&1; then
    agentlint check . --fail-on error
  elif command -v python3 >/dev/null 2>&1; then
    python3 -m agentlint check . --fail-on error
  else
    python -m agentlint check . --fail-on error
  fi
  ```
- Safety rules:
  - If `.git/` does not exist, return exit code `2` with a clear message (`Not a Git repository; run git init first`).
  - If `.git/hooks/pre-commit` already exists and does **not** contain `# managed-by: agentlint-shield`, refuse to overwrite unless `--force` is specified.
  - `uninstall` only removes `.git/hooks/pre-commit` if it contains `# managed-by: agentlint-shield`.

### 5.5 Expanded `agentlint fix` & MCP Server Tools

- `agentlint fix [path] [--dry-run] [--shield-env]`:
  - Default behavior: strips dangerous hidden/bidi/Tag Unicode (`SEC001`).
  - With `--shield-env`: also idempotently ensures `.gitignore`, `.cursorignore`, and `.claudeignore` contain `.env` / private-key shield patterns (resolving `VIB001` and `VIB002`).
- `agentlint mcp` (`src/agentlint/mcp_server.py`) adds 2 tools (total 5 tools):
  - `agentlint_doctor`: Runs `doctor` on `path` and returns the full JSON scorecard (score, grade, pillars, next actions).
  - `agentlint_init_preview`: Runs `detect_stack(path)` and returns the detected stack summary + proposed `AGENTS.md` markdown text without writing to disk.

### 5.6 Professional Open-Source Visual & Docs Polish

1. **Terminal Scorecard Hero SVG (`docs/assets/demo-doctor.svg`)**: Self-contained vector terminal window illustrating `agentlint doctor` output (scorecard `96/100 Grade A` vs vulnerable repo `32/100 Grade F`), linked via relative path in `README.md`.
2. **Static Landing & Documentation Page (`docs/index.html` + `.github/workflows/pages.yml`)**: Zero-dependency responsive dark-mode landing page tailored for Vibe Coders—featuring 1-line install (`pip install agentlint` / `uvx agentlint`), 3-step Vibe workflow (`init --smart` → `shield install` → `doctor`), MCP setup tabs, and the 30-rule overview, deployed automatically via GitHub Pages.
3. **Version & Metadata Bump (`0.3.0`)**: Update `src/agentlint/__init__.py`, `pyproject.toml`, `CHANGELOG.md`, `docs/rules.md`, and `README.md`.

---

## 6. Left to the Builder

- Exact box-drawing / ASCII layout characters and color palette for the `agentlint doctor` terminal scorecard (must look sharp and degrade gracefully on non-UTF-8 Windows consoles).
- Exact wording of stack-specific `AGENTS.md` convention bullets per detected framework.
- Exact CSS layout and visual styling of `docs/index.html` and `docs/assets/demo-doctor.svg` (keep clean, dark-themed, developer-focused, zero external JS CDN dependencies).
- Internal helper decomposition across `bootstrap.py`, `doctor.py`, `shield.py`, and `analyzers/vibe.py`.
