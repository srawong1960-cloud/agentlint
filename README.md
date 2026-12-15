# agentlint

[![CI](https://github.com/srawong1960-cloud/agentlint/actions/workflows/ci.yml/badge.svg)](https://github.com/srawong1960-cloud/agentlint/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](#features)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Fast, zero-dependency Vibe Doctor, security auditor, auto-fixer, and MCP server for AI coding agent configs.**

`agentlint` audits `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `.cursorrules`, `.cursor/rules/*.mdc`, `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md`, `.codex/config.toml`, `.claude/settings.json`, and `mcp.json` / `.mcp.json` — catching **Rules File Backdoor** attacks, dangerous sandbox bypasses, exposed `.env` files, broken skill specs, stale `package.json` scripts, and context rot before they hit your coding agents.

<p align="center">
  <img src="docs/assets/demo-doctor.svg" alt="agentlint doctor demo" width="840" />
</p>

---

## Built for Vibe Coders (3-Step Setup)

Turn any repo into an AI-safe workspace in 10 seconds—100% offline, zero API keys, zero dependencies:

```bash
# 1. Auto-detect your stack (Next.js, Python, Go, Rust) -> generate AGENTS.md + .cursorignore/.claudeignore
agentlint init --smart

# 2. Install a local Git pre-commit shield so leaked secrets or backdoored rules never leave your machine
agentlint shield install

# 3. Check your 0-100 Vibe Readiness score & export a README badge
agentlint doctor . --badge
```

---

## Why `agentlint`?

AI coding agents (**OpenAI Codex**, **Claude Code**, **Cursor**, **GitHub Copilot**, **Gemini**) treat repository markdown and config files as executable guidance. In real repos, subtle failures slip right past human code review:

1. **Secret Sprawl & Unshielded `.env` Files** — Vibe-coded repos leaving `.env` or `.pem`/`.key` files exposed to `git push` or AI context indexing (missing `.gitignore` / `.cursorignore` / `.claudeignore`).
2. **Rules File Backdoors & Prompt Injections** — Zero-width spaces, bidirectional overrides (`U+202E`), Unicode Tag smuggling (`U+E0000..U+E007F`), and hidden HTML comments sneaking malicious instructions into PRs.
3. **Dangerous Permission Escalation** — Shared `.codex/config.toml` setting `sandbox_mode = "danger-full-access"` / `approval_policy = "never"`, or `.claude/settings.json` enabling `bypassPermissions` / `Bash(*)`.
4. **MCP Supply-Chain & Credential Leaks** — Plaintext API keys inside `.mcp.json` `env` blocks, unpinned `npx -y` / `uvx` packages, or unencrypted `http://` remote MCP endpoints.
5. **Context Rot, Stale Scripts & Multi-Agent Drift** — `AGENTS.md` referencing missing files or deleted `package.json` scripts, malformed `SKILL.md` / `.mdc` frontmatter, and diverged `AGENTS.md` / `CLAUDE.md` copies.

---

## Features

- **Zero runtime dependencies & 100% offline** — Pure Python 3.11+ standard library. No network requests, no subprocesses, no telemetry.
- **Vibe Readiness Doctor (`agentlint doctor`)** — 0–100 score (`A`–`F`) across 4 weighted pillars with Terminal, JSON, Markdown, and Shields.io badge output.
- **30 built-in rules across 9 categories** — Security (`SEC`), Permissions (`PRM`), Vibe Hygiene (`VIB`), Agent Skills (`SKL`), Cursor `.mdc` (`CUR`), Token Budgets (`TOK`), References (`REF`), MCP/Codex Config (`MCP`), and Drift (`DRF`). See [docs/rules.md](docs/rules.md).
- **Auto-fix, Secret Shield & Cross-Agent Sync** — `agentlint fix --shield-env` strips hidden Unicode and shields `.env*` across `.gitignore`/`.cursorignore`/`.claudeignore`; `agentlint sync` links `CLAUDE.md` / `GEMINI.md` / `.cursorrules` / Copilot to canonical `AGENTS.md`.
- **One-Command Git Shield (`agentlint shield`)** — `install`, `status`, `uninstall` for `.git/hooks/pre-commit` without overwriting custom hooks.
- **Native MCP stdio server (5 tools)** — Run `agentlint mcp` so OpenAI Codex, Claude Code, or Cursor can run `doctor`, `check`, `init_preview`, `stats`, and `explain_rule` directly from chat.
- **CI/CD & Security Tab ready** — Outputs `terminal`, `json`, `sarif` (SARIF 2.1.0 for GitHub Code Scanning), `markdown`, and `github` workflow annotations, plus reusable GitHub Action (`action.yml`) and `pre-commit` hooks (`.pre-commit-hooks.yaml`).

---

## Quick Start

```bash
# Install from GitHub (or editable locally)
pip install git+https://github.com/srawong1960-cloud/agentlint.git

# Run the Vibe Readiness Doctor
agentlint doctor .

# Audit your repository (fail CI on error)
agentlint check .

# Try the included vulnerable demo repository
agentlint doctor examples/vulnerable_repo
agentlint check examples/vulnerable_repo --fail-on never

# Strip hidden Unicode and add .env shields across .gitignore/.cursorignore/.claudeignore
agentlint fix . --shield-env --dry-run
agentlint fix . --shield-env

# Sync CLAUDE.md, GEMINI.md, and .cursorrules to point to AGENTS.md
agentlint sync . --targets claude,gemini,cursor

# Inspect token budget across all agent files
agentlint stats .

# List all 30 rules or inspect a single rule
agentlint rules
agentlint rules VIB001
```

---

## Use as an MCP Server (Codex / Claude Code / Cursor)

`agentlint` includes a zero-dependency stdio MCP server exposing `agentlint_check`, `agentlint_doctor`, `agentlint_init_preview`, `agentlint_stats`, and `agentlint_explain_rule`.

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
    rev: v0.3.0
    hooks:
      - id: agentlint
```

---

## Use in GitHub Actions & Code Scanning (SARIF)

```yaml
- name: Audit AI agent configs
  uses: srawong1960-cloud/agentlint@v0.3.0
  with:
    path: "."
    format: "github"
    fail-on: "error"
```

Or enforce a minimum Vibe Readiness score in CI:

```yaml
- name: Check Vibe Readiness score
  run: agentlint doctor . --fail-under 90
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

---

## FAQ & Common Misconceptions

### Isn't this the same as the built-in safety filter from OpenAI / Anthropic / Google?
**No.** Provider safety filters and `agentlint` solve completely different problems:

| Area | Built-in AI Safety Filters | `agentlint` |
| --- | --- | --- |
| **Where it runs** | Cloud server, during chat inference | Local machine & GitHub CI, *before* commit or agent load |
| **What it inspects** | General harmful/policy-violating prompts | Your repository's `AGENTS.md`, `SKILL.md`, `.codex/config.toml`, `.claude/settings.json`, `.mcp.json`, `.gitignore` |
| **Stops `.env` / API key leaks on `git push`?** | No | **Yes** (`VIB001`, `VIB002`, `SEC002`, `MCP002`, `shield`) |
| **Catches hidden Unicode backdoors & unsafe repo sandboxes?** | No | **Yes** (`SEC001`, `SEC003`, `PRM001–003`) |
| **Detects stale `AGENTS.md` paths & missing `package.json` scripts?** | No | **Yes** (`REF001`, `VIB003`, `TOK001–004`) |
| **Works across all AI tools at once?** | Single vendor only | **Yes** (Codex, Claude Code, Cursor, Copilot, Gemini) |

### Does `agentlint` slow down Vibe Coding or get in the way?
**No.** Scans finish in **~0.1–0.3 seconds** because `agentlint` only inspects agent configs and ignore files—not your entire source tree. The local Git shield (`agentlint shield install`) blocks **only critical `ERROR` findings** (leaked keys, unignored `.env`, hidden Unicode backdoors, broken JSON/TOML, dangerous sandbox bypasses), never warnings. You stay in 100% control: bypass once with `git commit --no-verify`, suppress any rule via `.agentlint.toml` or `<!-- agentlint-ignore RULE -->`, or remove the hook anytime with `agentlint shield uninstall`.

### Is `agentlint` a `SKILL.md` prompt or an actual tool?
`agentlint` is a **deterministic Python static-analysis tool** (like ESLint or Ruff), not a prompt file. You can run it in your terminal, in GitHub Actions / `pre-commit`, or attach it as a native **MCP stdio server** (`agentlint mcp`) so your AI agent calls real Python checks instead of guessing.

### Does `agentlint` upload my code or secrets anywhere?
**Never.** `agentlint` has **zero runtime dependencies**, makes **zero network calls** (no `urllib.request`, `socket`, or telemetry), executes **zero subprocesses**, and masks any detected secret values so full keys are never printed to logs, JSON, or SARIF reports.

---

## Contributing & Security

- Contributions welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- To report a security issue, see [SECURITY.md](SECURITY.md).

## License

MIT — see [LICENSE](LICENSE).
