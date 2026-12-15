# Changelog

All notable changes to `agentlint` will be documented in this file.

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
