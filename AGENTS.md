# AGENTS.md

## Project Overview

`agentlint` is a zero-dependency Python 3.11+ CLI, security auditor, auto-fixer, and MCP stdio server for AI coding agent configs (AGENTS.md, CLAUDE.md, SKILL.md, Cursor `.mdc` rules, Codex TOML, Claude settings, and MCP JSON).

## Commands

- Run tests: `python -m unittest discover -s tests -v`
- Run self-check: `python -m agentlint check . --fail-on warning`
- Run demo audit: `python -m agentlint check examples/vulnerable_repo --fail-on never`
- Install editable: `pip install -e .`

## Architecture

- `src/agentlint/models.py`: Core dataclasses (`Finding`, `Severity`, `FileKind`, `Rule`, `ScanResult`, `ScanConfig`).
- `src/agentlint/rules.py`: Canonical registry of all 27 built-in rules.
- `src/agentlint/discovery.py`: Repository walker discovering instructions, skills, Cursor rules, Claude settings, Codex TOML, and MCP configs.
- `src/agentlint/analyzers/`: Modular analyzers (`security.py`, `frontmatter.py`, `permissions.py`, `tokens.py`, `references.py`, `mcp.py`, `drift.py`).
- `src/agentlint/fixer.py`: Safe Unicode stripping (`fix`) and canonical `AGENTS.md` wrapper generation (`sync`).
- `src/agentlint/mcp_server.py`: Zero-dependency JSON-RPC 2.0 MCP stdio server (`agentlint mcp`).
- `src/agentlint/reporters.py`: Output formatters (`terminal`, `json`, `sarif`, `markdown`, `github`).
- `src/agentlint/cli.py`: Command-line interface (`check`, `fix`, `sync`, `stats`, `rules`, `init`, `mcp`).

## Conventions

- Keep zero external runtime dependencies (Python 3.11+ stdlib only).
- Every rule must be registered in `src/agentlint/rules.py`, documented in `docs/rules.md`, and tested in `tests/`.
- Never commit real secret-prefix literals in `tests/` or `examples/` so GitHub push protection is not triggered.
