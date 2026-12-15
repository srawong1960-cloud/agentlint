# AGENTS.md

## Project Overview

`agentlint` is a zero-dependency Python 3.11+ Vibe Doctor, security auditor, auto-fixer, and MCP stdio server for AI coding agent configs (AGENTS.md, CLAUDE.md, SKILL.md, Cursor `.mdc` rules, Codex TOML, Claude settings, and MCP JSON).

## Commands

- Run tests: `python -m unittest discover -s tests -v`
- Run self-check: `python -m agentlint check . --fail-on warning`
- Run Vibe Doctor: `python -m agentlint doctor . --fail-under 90`
- Run demo audit: `python -m agentlint check examples/vulnerable_repo --fail-on never`
- Install editable: `pip install -e .`

## Architecture

- `src/agentlint/models.py`: Core dataclasses (`Finding`, `Severity`, `FileKind`, `Rule`, `ScanResult`, `ScanConfig`).
- `src/agentlint/rules.py`: Canonical registry of all 31 built-in rules.
- `src/agentlint/discovery.py`: Repository walker discovering instructions, skills, Cursor rules, Claude settings, Codex TOML, and MCP configs.
- `src/agentlint/analyzers/`: Modular analyzers (`security.py`, `frontmatter.py`, `permissions.py`, `tokens.py`, `references.py`, `mcp.py`, `drift.py`, `vibe.py`).
- `src/agentlint/doctor.py`: 4-pillar 0–100 Vibe Readiness Doctor scorecard and badge generator.
- `src/agentlint/bootstrap.py`: Stack-aware `AGENTS.md` smart generator and `.gitignore`/`.cursorignore`/`.claudeignore` secret shields.
- `src/agentlint/shield.py`: One-command local Git pre-commit shield manager.
- `src/agentlint/baseline.py`: Incremental CI baseline hashing, serialization, and filtering.
- `src/agentlint/fixer.py`: Safe Unicode stripping (`fix`), frontmatter stub insertion (`--frontmatter`), secret shielding (`--shield-env`), and canonical `AGENTS.md` wrapper generation (`sync`).
- `src/agentlint/mcp_server.py`: Zero-dependency JSON-RPC 2.0 MCP stdio server (`agentlint mcp`) exposing 5 tools.
- `src/agentlint/reporters.py`: Output formatters (`terminal`, `json`, `sarif`, `markdown`, `github`).
- `src/agentlint/cli.py`: Command-line interface (`check`, `doctor`, `shield`, `fix`, `sync`, `stats`, `rules`, `init`, `mcp`).

## Conventions

- Keep zero external runtime dependencies (Python 3.11+ stdlib only) and strictly offline execution (no network/subprocess calls).
- Every rule must be registered in `src/agentlint/rules.py`, documented in `docs/rules.md`, and tested in `tests/`.
- Never commit real secret-prefix literals or local machine paths in `tests/` or `examples/`.
