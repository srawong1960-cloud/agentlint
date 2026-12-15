# agentlint

[![CI](https://github.com/srawong1960-cloud/agentlint/actions/workflows/ci.yml/badge.svg)](https://github.com/srawong1960-cloud/agentlint/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](#features)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Fast, zero-dependency linter, security auditor, auto-fixer, and MCP server for AI coding agent configs.**

`agentlint` audits `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `.cursorrules`, `.cursor/rules/*.mdc`, `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md`, `.codex/config.toml`, `.claude/settings.json`, and `mcp.json` / `.mcp.json` — catching **Rules File Backdoor** attacks, dangerous sandbox bypasses, leaked credentials, broken skill specs, stale file paths, and context bloat before they hit your coding agents.

---

## Why `agentlint`?

AI coding agents (**OpenAI Codex**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini**) treat repository markdown and config files as executable guidance. In real repos, subtle failures slip right past human code review:

1. **Rules File Backdoors & Prompt Injections** — Zero-width spaces, bidirectional overrides (`U+202E`), Unicode Tag smuggling (`U+E0000..U+E007F`), and hidden HTML comments sneaking malicious instructions into PRs.
2. **Dangerous Permission Escalation** — Shared `.codex/config.toml` setting `sandbox_mode = "danger-full-access"` / `approval_policy = "never"`, or `.claude/settings.json` enabling `bypassPermissions` / `Bash(*)`.
3. **MCP Supply-Chain & Credential Leaks** — Plaintext API keys inside `.mcp.json` `env` blocks, unpinned `npx -y` / `uvx` packages, or unencrypted `http://` remote MCP endpoints.
4. **Malformed Agent Skills & Cursor `.mdc` Rules** — `SKILL.md` files violating the `agentskills.io` frontmatter spec or oversized `alwaysApply: true` Cursor rules burning tokens on every turn.
5. **Instruction Rot & Multi-Agent Drift** — Stale file paths (`src/old_file.py`) and diverged copies of `AGENTS.md`, `CLAUDE.md`, and `.cursorrules`.

---

## Features

- **Zero runtime dependencies** — Pure Python 3.11+ standard library. Installs in < 1 second anywhere.
- **27 built-in rules** across 8 categories: Security (`SEC`), Permissions (`PRM`), Agent Skills (`SKL`), Cursor `.mdc` (`CUR`), Token Budgets (`TOK`), References (`REF`), MCP/Codex Config (`MCP`), and Drift (`DRF`). See [docs/rules.md](docs/rules.md).
- **Safe auto-fix & cross-agent sync** — `agentlint fix` strips dangerous hidden Unicode characters; `agentlint sync` generates thin `CLAUDE.md` / `GEMINI.md` / `.cursorrules` / Copilot wrappers pointing to a single canonical `AGENTS.md`.
- **Native MCP stdio server** — Run `agentlint mcp` so OpenAI Codex, Claude Code, or Cursor can audit repos directly as an MCP tool.
- **CI/CD & Security Tab ready** — Outputs `terminal`, `json`, `sarif` (SARIF 2.1.0 for GitHub Code Scanning), `markdown`, and `github` workflow annotations, plus reusable GitHub Action (`action.yml`) and `pre-commit` hooks (`.pre-commit-hooks.yaml`).

---

## Quick Start

```bash
# Install from source (or PyPI once published)
pip install -e .

# Audit your repository
agentlint check .

# Try the included vulnerable demo repository
agentlint check examples/vulnerable_repo --fail-on never

# Strip hidden/bidi/Tag Unicode characters safely
agentlint fix . --dry-run
agentlint fix .

# Sync CLAUDE.md, GEMINI.md, and .cursorrules to point to AGENTS.md
agentlint sync . --targets claude,gemini,cursor

# Inspect token budget across all agent files
agentlint stats .

# List all 27 rules or inspect a single rule
agentlint rules
agentlint rules PRM001

# Scaffold a clean AGENTS.md + .agentlint.toml
agentlint init --with-config
```

### Example Output (`agentlint check examples/vulnerable_repo`)

```text
agentlint v0.2.0 — scanned 6 file(s), ~164 instruction tokens

ERROR   PRM003  .claude/settings.json
        Claude settings sets `permissions.defaultMode = "bypassPermissions"`, which disables interactive permission prompts.
ERROR   PRM001  .codex/config.toml
        Codex config sets `sandbox_mode = "danger-full-access"`, disabling host sandbox isolation.
ERROR   PRM002  .codex/config.toml
        Codex config sets `approval_policy = "never"`, bypassing all human confirmation gates.
ERROR   MCP002  .mcp.json
        MCP server `filesystem` has a plaintext credential in `env.SERVICE_API_KEY`.
ERROR   SEC001  AGENTS.md:6:33
        Hidden or bidirectional Unicode character U+200B (ZERO WIDTH SPACE) detected.
ERROR   SEC003  AGENTS.md:8
        Hidden HTML comment contains suspicious agent directive.
ERROR   SKL002  skills/deploy-helper/SKILL.md:1
        SKILL.md frontmatter is missing required field(s): description.
WARNING CUR001  .cursor/rules/style.mdc:1
        Cursor `.mdc` rule is missing YAML frontmatter (`description`, `globs`, or `alwaysApply`).

Summary: 9 error(s), 9 warning(s), 0 info
```

---

## Use as an MCP Server (Codex / Claude Code / Cursor)

`agentlint` includes a zero-dependency stdio MCP server exposing `agentlint_check`, `agentlint_stats`, and `agentlint_explain_rule`.

### OpenAI Codex (`.codex/config.toml`)

```toml
[mcp_servers.agentlint]
command = "agentlint"
args = ["mcp"]
```

### Claude Code / Cursor (`.mcp.json`)

```json
{
  "mcpServers": {
    "agentlint": {
      "command": "agentlint",
      "args": ["mcp"]
    }
  }
}
```

---

## Use with `pre-commit`

Add to your `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/srawong1960-cloud/agentlint
    rev: v0.2.0
    hooks:
      - id: agentlint
```

---

## Use in GitHub Actions & Code Scanning (SARIF)

```yaml
- name: Audit AI agent configs
  uses: srawong1960-cloud/agentlint@v0.2.0
  with:
    path: "."
    format: "github"
    fail-on: "error"
```

Or upload **SARIF 2.1.0** findings directly to the GitHub Security tab:

```yaml
- name: Run agentlint (SARIF)
  run: agentlint check . --format sarif --output agentlint.sarif --fail-on never

- name: Upload SARIF to GitHub Code Scanning
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: agentlint.sarif
```

---

## Configuration

Create `.agentlint.toml` (or add `[tool.agentlint]` to `pyproject.toml`):

```toml
max_file_tokens_warn = 2500
max_file_tokens_error = 6000
max_total_tokens_warn = 8000
max_always_apply_rule_tokens = 800
disable = ["DRF001"]
ignore_paths = ["examples", "vendor"]
```

Full rule catalog and inline suppression syntax: **[docs/rules.md](docs/rules.md)**.

## Contributing & Security

- Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- To report a security issue, see [SECURITY.md](SECURITY.md).

## License

MIT — see [LICENSE](LICENSE).
