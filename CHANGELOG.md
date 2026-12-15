# Changelog

All notable changes to `agentlint` will be documented in this file.

## [0.4.0] - 2026-12-16

### Added
- **Incremental CI Baselines (`--write-baseline` / `--baseline`)**: Record existing findings to `.agentlint-baseline.json` using stable line-independent fingerprints `(rule_id, file, message)` so existing repositories can adopt `agentlint` immediately without failing CI on legacy tech debt.
- **Expanded Auto-Fix (`agentlint fix --frontmatter` / `--all`)**: Automatically inserts valid `agentskills.io` YAML frontmatter stubs (`SKL001`) using sanitized parent directory names and scoped Cursor `.mdc` headers (`CUR001`), alongside invisible Unicode stripping and `--shield-env`.
- **Typed Public Python API (`py.typed`)**: Exports `scan_path`, `run_doctor`, `fix_path`, `sync_wrappers`, `detect_stack`, `write_baseline`, `load_baseline`, `filter_with_baseline`, `install_shield`, `shield_status`, `uninstall_shield`, `RULES`, and core models directly from `agentlint`.
- **PyPI Package Identity & Maintenance Hygiene**: Renamed distribution metadata to `agentlint-cli` (avoiding collision on PyPI while preserving the `agentlint` CLI command and module), added `.github/dependabot.yml`, and published `docs/LAUNCH.md`.

## [0.3.0] - 2026-12-15

### Added
- **Vibe Readiness Doctor (`agentlint doctor`)**: Computes a 0–100 score and letter grade (`A`–`F`) across 4 weighted pillars (`Security & Secret Shield`, `Context Hygiene & Anti-Rot`, `Agent & Skill Config Integrity`, `Git & CI Safety Net`), with Terminal/JSON/Markdown outputs, `--badge` Shields.io generator, `--fail-under` CI gate, and automatic ASCII fallback for non-UTF-8 consoles.
- **Vibe-Coding Hygiene Rules (`VIB001–VIB003`)** (bringing total built-in rules to 31):
  - `VIB001`: Flags `.env`, `.env.*`, `*.pem`, `*.key`, `id_rsa`, `id_ed25519`, `.npmrc`, `.pypirc` not excluded by `.gitignore` (with `!` negation support and safe template exclusions).
  - `VIB002`: Flags sensitive `.env` / key files unshielded by `.cursorignore` or `.claudeignore`.
  - `VIB003`: Flags `npm`/`pnpm`/`yarn`/`bun` scripts referenced in root instruction files that do not exist in `package.json`.
- **Stack-Aware Smart Bootstrapper (`agentlint init --smart`)**: Inspects Node/TypeScript, Python, Go, and Rust manifests to generate a tailored `AGENTS.md` with verified commands and directory maps, plus idempotent `.gitignore`, `.cursorignore`, and `.claudeignore` secret shields.
- **One-Command Local Git Shield (`agentlint shield install|status|uninstall`)**: Installs a clean POSIX `pre-commit` hook blocking commits with `agentlint` errors while safely protecting pre-existing user hooks.
- **Expanded Auto-Fix & MCP Server**: Added `agentlint fix --shield-env` and two new MCP tools (`agentlint_doctor`, `agentlint_init_preview`) for a total of 5 tools.
- **Visual Showcase & GitHub Pages**: Added `docs/assets/demo-doctor.svg`, static dark-mode landing & docs page (`docs/index.html`), and `.github/workflows/pages.yml`.

## [0.2.0] - 2026-12-15

### Added
- **Agent Skills (`SKILL.md`) spec validator (`SKL001–SKL004`)** following the official `agentskills.io` YAML frontmatter specification (`name` format/length/directory match, `description` <= 1,024 chars).
- **Cursor `.mdc` rule validator (`CUR001–CUR002`)** checking `.cursor/rules/*.mdc` frontmatter and flagging oversized `alwaysApply: true` rules.
- **Dangerous Permission & Sandbox auditor (`PRM001–PRM004`)** auditing `.codex/config.toml` (`sandbox_mode = "danger-full-access"`, `approval_policy = "never"`, including named profiles) and `.claude/settings.json` (`bypassPermissions`, `dontAsk`, wildcard `Bash(*)` allowlists).
- **Personal path portability rule (`SEC006`)** catching hardcoded `/Users/<name>/`, `/home/<name>/`, and `C:\Users\<name>\` paths.
- **`agentlint fix`** command (`--dry-run`) to safely strip hidden/bidirectional/Tag Unicode characters (`SEC001`).
- **`agentlint sync`** command (`--targets claude,gemini,cursor,copilot`, `--dry-run`, `--force`) to generate lightweight wrappers pointing to canonical `AGENTS.md`.
- **`agentlint mcp`** zero-dependency Model Context Protocol (MCP) JSON-RPC 2.0 stdio server exposing `agentlint_check`, `agentlint_stats`, and `agentlint_explain_rule`.
- **`--select` / `--ignore`** CLI rule filtering and `agentlint rules <RULE_ID>` detailed rule inspection.
- **`.pre-commit-hooks.yaml`**, **PyPI Trusted Publishing release workflow**, GitHub issue/PR templates, `CODE_OF_CONDUCT.md`, `docs/rules.md`, and `examples/vulnerable_repo/` demo fixture.

## [0.1.0] - 2026-12-15

### Added
- Discovery engine for `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `.cursorrules`, `.cursor/rules/*.mdc`, `.github/copilot-instructions.md`, `.codex/config.toml`, `mcp.json`, and `.mcp.json`.
- Security analyzer (`SEC001–SEC005`), token-budget analyzer (`TOK001–TOK004`), reference analyzer (`REF001`), MCP config validator (`MCP001–MCP005`), and cross-agent drift detector (`DRF001–DRF002`).
- CLI commands (`check`, `init`, `stats`, `rules`), output reporters (`terminal`, `json`, `sarif`, `markdown`, `github`), reusable GitHub Action (`action.yml`), and `.agentlint.toml` config support.
