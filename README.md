# agentlint

[![CI](https://github.com/srawong1960-cloud/agentlint/actions/workflows/ci.yml/badge.svg)](https://github.com/srawong1960-cloud/agentlint/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](#technical-guarantees)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Static security and context-hygiene linter for AI coding agent configs.**

Interactive 31-rule documentation: **[https://srawong1960-cloud.github.io/agentlint/](https://srawong1960-cloud.github.io/agentlint/)**

`agentlint` inspects `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `.cursorrules`, `.cursor/rules/*.mdc`, `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md`, `.codex/config.toml`, `.claude/settings.json`, `mcp.json` / `.mcp.json`, and `.env` ignore shields locally on your machine and in CI.

It catches Rules File Backdoor attacks (invisible Unicode smuggling and hidden HTML directives), exposed `.env` files, plaintext API keys in MCP configs, unsafe sandbox overrides (`danger-full-access`, `approval_policy = "never"`, `Bash(*)`), malformed Agent Skills, stale `package.json` scripts, and context bloat before your coding agent loads them or commits reach GitHub.

---

## Where `agentlint` fits in a real workflow

| When you are... | What breaks without a check | What `agentlint` does |
| --- | --- | --- |
| **Starting a repo** | Agents guess build/test scripts or index `.env` files into context. | `agentlint init --smart` scans `package.json`, `pyproject.toml`, `go.mod`, or `Cargo.toml`, writes a verified `AGENTS.md`, and adds `.gitignore` / `.cursorignore` / `.claudeignore` shields. |
| **Copying a `SKILL.md`, rule, or `.mcp.json`** | Hidden zero-width/bidi Unicode, `curl \| sh` pipes, unpinned `npx -y` servers, or permissive sandbox flags slip past visual review. | `agentlint check .` flags all 31 rules; `agentlint fix . --shield-env` strips invisible Unicode safely and secures ignore files. |
| **Committing after a fast prompting session** | Accidental `.env` commits or hardcoded keys leak on `git push`. | `agentlint shield install` installs a local Git `pre-commit` hook (~0.2s) that blocks **only critical `ERROR` findings**, never warnings. |
| **Using multiple AI tools & GitHub PRs** | `AGENTS.md`, `CLAUDE.md`, and `.cursorrules` drift apart, and PRs introduce unreviewed rule changes. | `agentlint sync` links wrappers to canonical `AGENTS.md`, `--write-baseline` / `--baseline` adopt CI incrementally without breaking builds, `agentlint mcp` exposes 5 tools in chat, and `--format sarif` uploads findings to GitHub Code Scanning. |

---

## Quick Start (3 Steps)

```bash
# Install via PyPI package name (`agentlint-cli` provides the `agentlint` command & module)
# Or install the latest commit directly from GitHub (Python 3.11+, zero runtime dependencies)
pip install agentlint-cli
# pip install git+https://github.com/srawong1960-cloud/agentlint.git

# 1. Detect your stack and generate AGENTS.md + .gitignore/.cursorignore/.claudeignore
agentlint init --smart

# 2. Fix hidden Unicode, missing SKILL.md / .mdc frontmatter, and ignore shields in one pass
agentlint fix . --all

# 3. Install the non-intrusive local pre-commit hook (blocks ERRORs only)
agentlint shield install

# 4. Check your 0-100 Vibe Readiness score and export a README badge
agentlint doctor . --badge
```

### Incremental CI Adoption (Baseline Mode)

Already have an active repository with legacy findings? Snapshot current findings once and fail CI only when *new* regressions appear:

```bash
# Record existing findings to .agentlint-baseline.json
agentlint check . --write-baseline

# Fail CI only on findings not in the baseline
agentlint check . --baseline --fail-on error
```

### Python Library API (`py.typed`)

`agentlint` ships PEP 561 type markers and exports its scanner, doctor, auto-fixer, and baseline helpers:

```python
from pathlib import Path
from agentlint import run_doctor, scan_path, write_baseline

result = scan_path(Path("."))
doctor = run_doctor(Path("."))
print(doctor.score, doctor.grade, len(result.findings))
```

### Real Output on `examples/vulnerable_repo`

Running `agentlint doctor examples/vulnerable_repo --no-color`:

```text
+------------------------------------------------------------------+
|  agentlint v0.3.0 - Vibe Readiness Doctor                        |
|  Score: 27/100 (Grade F)                                         |
+------------------------------------------------------------------+

  Security & Secret Shield        [----------------]   0/40
      - PRM003 in .claude/settings.json
      - PRM001 in .codex/config.toml
      - PRM002 in .codex/config.toml
      - MCP002 in .mcp.json
      - SEC001 in AGENTS.md:6:33
  Context Hygiene & Anti-Rot      [###########-----]  17/25
      - REF001 in AGENTS.md
  Agent & Skill Config Integrity  [----------------]   0/20
      - SKL002 in skills/deploy-helper/SKILL.md
      - CUR001 in .cursor/rules/style.mdc
      - SKL003 in skills/deploy-helper/SKILL.md
  Git & CI Safety Net             [###########-----]  10/15
      - Not a Git repository yet (baseline 10/15)

Scanned 6 file(s), ~164 instruction tokens (9 error(s), 9 warning(s), 0 info)

Recommended Next Steps:
  1. Run `agentlint fix .` to strip hidden/bidirectional Unicode characters.
  2. Tighten dangerous sandbox/approval overrides in .codex/config.toml or .claude/settings.json.
  3. Replace hardcoded API keys with `${ENV_VAR}` references and rotate exposed secrets.
  4. Update stale file paths or package.json scripts in your instruction files.
```

---

## All 31 Built-in Rules at a Glance

Browse with live search and remediation details on the **[Rules Web Reference](https://srawong1960-cloud.github.io/agentlint/#rules)**, read **[docs/rules.md](docs/rules.md)**, or run `agentlint rules <RULE_ID>` in your terminal.

### Security (`SEC001` to `SEC006`)
- **`SEC001`** (`error`): Invisible zero-width, bidirectional (`U+202E`), or Unicode Tag (`U+E0000..U+E007F`) characters. Auto-clean with `agentlint fix .`.
- **`SEC002`** (`error`): Hardcoded OpenAI, Anthropic, GitHub, Google, AWS, Slack, Stripe keys, or PEM private key headers.
- **`SEC003`** (`error`): Hidden HTML comments (`<!-- ... -->`) concealing prompt overrides or exfiltration commands.
- **`SEC004`** (`warning`): Prompt-injection or safety-bypass phrases outside fenced code blocks.
- **`SEC005`** (`warning`): Remote script execution pipes (`curl ... | sh`, `iex (irm ...)`).
- **`SEC006`** (`warning`): Hardcoded machine-specific paths (`/Users/<name>/`, `/home/<name>/`, `C:\Users\<name>\`).

### Permissions & Sandbox (`PRM001` to `PRM004`)
- **`PRM001`** (`error`): `.codex/config.toml` sets `sandbox_mode = "danger-full-access"` (including `[profiles.*]`).
- **`PRM002`** (`error`): `.codex/config.toml` sets `approval_policy = "never"` (including `[profiles.*]`).
- **`PRM003`** (`error`): `.claude/settings.json` sets `bypassPermissions` / `dontAsk` or wildcard allowlists (`*`, `Bash(*)`, `Bash(rm ... *)`, `Bash(sudo ...)`).
- **`PRM004`** (`error`): Malformed JSON syntax in `.claude/settings.json`.

### Vibe Hygiene (`VIB001` to `VIB003`)
- **`VIB001`** (`error`): `.env`, `.env.*` (excluding `.env.example`, `.env.sample`, `.env.template`, `.env.dist`, `.env.test`), `*.pem`, `*.key`, `id_rsa`, `id_ed25519`, `.npmrc`, or `.pypirc` not excluded by `.gitignore`.
- **`VIB002`** (`warning`): Sensitive `.env` or key files not shielded by `.cursorignore` or `.claudeignore`.
- **`VIB003`** (`warning`): Root instruction files referencing `npm`/`pnpm`/`yarn`/`bun` scripts missing from `package.json`.

### MCP & Codex Config (`MCP001` to `MCP005`)
- **`MCP001`** (`error`): Invalid JSON (`mcp.json` / `.mcp.json`) or TOML (`.codex/config.toml`) syntax.
- **`MCP002`** (`error`): Plaintext credentials inside MCP `env` blocks instead of `${ENV_VAR}` references.
- **`MCP003`** (`warning`): Unpinned remote packages run via `npx`, `bunx`, `pnpx`, `uvx`, or `pipx`.
- **`MCP004`** (`error`): MCP server entry missing both `command` and `url`.
- **`MCP005`** (`warning`): Non-local MCP server using unencrypted `http://` (allows `localhost` / `127.0.0.1`).

### Agent Skills, Cursor `.mdc`, Tokens, References & Drift (`SKL`, `CUR`, `TOK`, `REF`, `DRF`)
- **`SKL001` to `SKL004`** (`error`/`warning`): Enforces `agentskills.io` YAML frontmatter on line 1 (`name` 1-64 chars `[a-z0-9-]` matching parent directory, `description` <= 1,024 chars).
- **`CUR001` to `CUR002`** (`warning`/`info`): Checks `.cursor/rules/*.mdc` frontmatter and flags large `alwaysApply: true` rules (> 800 tokens by default).
- **`TOK001` to `TOK004`** (`warning`/`error`/`info`): Flags bloated files (> 2,500 warn, > 6,000 error), empty files (< 10 words), and combined workspace bloat (> 8,000 tokens).
- **`REF001`** (`warning`): Catches broken relative paths in backticks and Markdown links outside code fences.
- **`DRF001` to `DRF002`** (`info`/`warning`): Detects unlinked or diverged sibling root files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`).

---

## FAQ & Common Misconceptions

### Isn't this the same as the built-in safety filter from OpenAI / Anthropic / Google?
**No.** Provider safety filters and `agentlint` solve completely different problems:

| Area | Built-in AI Safety Filters | `agentlint` |
| --- | --- | --- |
| **Where it runs** | Cloud server, during chat inference | Local machine & GitHub CI, *before* commit or agent load |
| **What it inspects** | General harmful/policy-violating prompts | Your repository's `AGENTS.md`, `SKILL.md`, `.codex/config.toml`, `.claude/settings.json`, `.mcp.json`, `.gitignore` |
| **Stops `.env` / API key leaks on `git push`?** | No | **Yes** (`VIB001`, `VIB002`, `SEC002`, `MCP002`, `shield`) |
| **Catches hidden Unicode backdoors & unsafe repo sandboxes?** | No | **Yes** (`SEC001`, `SEC003`, `PRM001`, `PRM002`, `PRM003`) |
| **Detects stale `AGENTS.md` paths & missing `package.json` scripts?** | No | **Yes** (`REF001`, `VIB003`, `TOK001` to `TOK004`) |
| **Works across all AI tools at once?** | Single vendor only | **Yes** (Codex, Claude Code, Cursor, Copilot, Gemini) |

### Does `agentlint` slow down Vibe Coding or get in the way?
**No.** Scans finish in **~0.1 to 0.3 seconds** because `agentlint` inspects agent configs and ignore files, not your entire source tree. The local Git shield (`agentlint shield install`) blocks **only critical `ERROR` findings** (leaked keys, unignored `.env`, hidden Unicode backdoors, broken JSON/TOML, dangerous sandbox bypasses), never warnings. Bypass once with `git commit --no-verify`, suppress any rule via `.agentlint.toml` or `<!-- agentlint-ignore RULE -->`, or remove the hook anytime with `agentlint shield uninstall`.

### Is `agentlint` a `SKILL.md` prompt or an actual tool?
`agentlint` is a **deterministic Python static-analysis tool** (like ESLint or Ruff), not prompt text. Run it directly in your terminal, in GitHub Actions or `pre-commit`, or attach it as a native **MCP stdio server** (`agentlint mcp`) so your AI agent runs real Python checks instead of guessing.

### Technical Guarantees
- **Zero external runtime dependencies**: Pure Python 3.11+ standard library.
- **100% offline**: Zero network imports (`urllib.request`, `http.client`, `socket`), zero `subprocess` calls, zero telemetry.
- **Secret masking**: Detected credentials are masked before printing to terminal, JSON, or SARIF output.

---

## Use as an MCP Server (Codex / Claude Code / Cursor)

`agentlint mcp` exposes 5 tools over JSON-RPC 2.0 stdio: `agentlint_doctor`, `agentlint_check`, `agentlint_init_preview`, `agentlint_stats`, and `agentlint_explain_rule`.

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

## Use with `pre-commit` & GitHub Actions

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/srawong1960-cloud/agentlint
    rev: v0.4.0
    hooks:
      - id: agentlint
```

```yaml
# GitHub Actions + SARIF 2.1.0 Code Scanning
- name: Audit AI agent configs
  uses: srawong1960-cloud/agentlint@v0.4.0
  with:
    path: "."
    format: "sarif"
    fail-on: "error"
    output-file: "agentlint.sarif"

- name: Check Vibe Readiness score
  run: agentlint doctor . --fail-under 90

- name: Upload SARIF to GitHub Code Scanning
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: agentlint.sarif
```

---

## Configuration (`.agentlint.toml`)

```toml
max_file_tokens_warn = 2500
max_file_tokens_error = 6000
max_total_tokens_warn = 8000
max_always_apply_rule_tokens = 800
disable = ["DRF001"]
ignore_paths = ["examples", "vendor"]
```

## Contributing, Security & License

- Contributions welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- Report security issues privately via [SECURITY.md](SECURITY.md).
- MIT License: see [LICENSE](LICENSE).
