<div align="center">

<a href="https://srawong1960-cloud.github.io/agentlint/">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-banner-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-banner-light.svg" />
    <img alt="agentlint: Static security and context-hygiene linter for AI coding agents" src="docs/assets/hero-banner-dark.svg" width="100%" />
  </picture>
</a>

<p>
  <a href="https://github.com/srawong1960-cloud/agentlint/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/srawong1960-cloud/agentlint/ci.yml?style=flat-square&label=CI" alt="CI" /></a>
  <img src="https://img.shields.io/badge/version-v0.4.0-f59e0b?style=flat-square" alt="Version v0.4.0" />
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.11%2B-38bdf8?style=flat-square" alt="Python 3.11+" /></a>
  <a href="#technical-guarantees"><img src="https://img.shields.io/badge/dependencies-0-10b981?style=flat-square" alt="Zero Dependencies" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-94a3b8?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  <strong>Static security and context-hygiene linter for AI coding agent configs.</strong><br />
  Audits <code>AGENTS.md</code>, <code>CLAUDE.md</code>, <code>SKILL.md</code>, Cursor <code>.mdc</code> rules, Codex/Claude permissions, <code>mcp.json</code>, and <code>.env</code> shields locally in ~0.2s.
</p>

<p>
  <a href="https://srawong1960-cloud.github.io/agentlint/"><strong>Live 31-Rule Web Explorer</strong></a>
  &middot;
  <a href="#quick-start">Quick Start</a>
  &middot;
  <a href="#how-agentlint-protects-your-workspace">Architecture</a>
  &middot;
  <a href="#all-31-built-in-rules-at-a-glance">31 Rules</a>
  &middot;
  <a href="#integrations-and-automation">MCP &amp; CI</a>
  &middot;
  <a href="#faq-and-common-misconceptions">FAQ</a>
</p>

</div>

---

## How `agentlint` protects your workspace

<div align="center">
  <img src="docs/assets/pipeline-diagram.svg" alt="agentlint local analysis pipeline from agent configs through 31 deterministic rules to pre-commit shields, auto-fixes, doctor scorecards, SARIF, and MCP tools" width="100%" />
</div>

`agentlint` catches **Rules File Backdoor** attacks (invisible zero-width/bidi Unicode and hidden HTML directives), exposed `.env` files, plaintext API keys in MCP configs, unsafe sandbox overrides (`danger-full-access`, `approval_policy = "never"`, `Bash(*)`), malformed Agent Skills, stale `package.json` scripts, and context bloat **before** your coding agent loads them or commits reach GitHub.

### Real workflow impact

| Stage | What breaks without a check | How `agentlint` solves it |
| --- | --- | --- |
| **Starting a repo** | Agents guess build/test commands or index `.env` secrets into context. | `agentlint init --smart` scans `package.json`, `pyproject.toml`, `go.mod`, or `Cargo.toml`, writes a verified `AGENTS.md`, and adds `.gitignore`, `.cursorignore`, and `.claudeignore` shields. |
| **Adding a `SKILL.md`, rule, or `.mcp.json`** | Hidden zero-width/bidi Unicode, `curl \| sh` pipes, unpinned `npx -y` servers, or missing YAML frontmatter slip past code review. | `agentlint check .` flags all 31 rules; `agentlint fix . --all` strips invisible Unicode safely, scaffolds valid frontmatter, and shields `.env` files in one pass. |
| **Committing after a fast session** | Accidental `.env` commits or hardcoded credentials leak on `git push`. | `agentlint shield install` installs a local Git `pre-commit` hook (~0.2s) that blocks **only critical `ERROR` findings**, never warnings. |
| **Multi-agent teams & GitHub PRs** | `AGENTS.md`, `CLAUDE.md`, and `.cursorrules` drift apart, and legacy repos fail strict CI checks. | `agentlint sync` links wrappers to `AGENTS.md`, `--write-baseline` / `--baseline` fails CI on new regressions only, `agentlint mcp` exposes 5 tools in chat, and `--format sarif` uploads to GitHub Code Scanning. |

---

## Quick Start

```bash
# Install from PyPI (`agentlint-cli` installs the `agentlint` CLI and module)
pip install agentlint-cli
# Or install the latest development commit from GitHub (Python 3.11+, zero runtime deps)
# pip install git+https://github.com/srawong1960-cloud/agentlint.git

# 1. Detect your stack and generate AGENTS.md + .gitignore/.cursorignore/.claudeignore
agentlint init --smart

# 2. Clean invisible Unicode, scaffold missing SKILL.md / .mdc frontmatter, and shield .env
agentlint fix . --all

# 3. Install the local pre-commit hook (blocks critical ERROR findings only)
agentlint shield install

# 4. Compute your 0-100 Vibe Readiness score
agentlint doctor . --badge
```

### Live Demo: `agentlint doctor examples/vulnerable_repo --no-color`

```text
+------------------------------------------------------------------+
|  agentlint v0.4.0 - Vibe Readiness Doctor                        |
|  Score: 27/100 (Grade F)                                         |
+------------------------------------------------------------------+

  Security & Secret Shield        [----------------]   0/40
      - PRM003 in .claude/settings.json
  Context Hygiene & Anti-Rot      [###########-----]  17/25
      - REF001 in AGENTS.md
  Agent & Skill Config Integrity  [----------------]   0/20
      - SKL002 in skills/deploy-helper/SKILL.md
      - CUR001 in .cursor/rules/style.mdc
      - SKL003 in skills/deploy-helper/SKILL.md
  Git & CI Safety Net             [###########-----]  10/15
      - Not a Git repository yet (baseline 10/15)

Scanned 6 file(s), ~164 instruction tokens (9 error(s), 9 warning(s), 0 info)
```

---

## Incremental CI & Typed Python API (`v0.4.0`)

<table>
<tr>
<td width="50%" valign="top">

**Incremental CI Baseline Mode**

Adopt `agentlint` on active repos without breaking builds on legacy findings. Snapshot existing findings once and fail CI on *new* regressions only:

```bash
# 1. Snapshot baseline findings
agentlint check . --write-baseline

# 2. Enforce only net-new findings in CI
agentlint check . --baseline --fail-on error
```

</td>
<td width="50%" valign="top">

**Typed Python Library API (`py.typed`)**

PEP 561 typed exports for custom DevSecOps checks and CI tooling:

```python
from pathlib import Path
from agentlint import run_doctor, scan_path

result = scan_path(Path("."))
doctor = run_doctor(Path("."))
print(doctor.score, doctor.grade, len(result.findings))
```

</td>
</tr>
</table>

---

## All 31 Built-in Rules at a Glance

Explore live search, filtering, and copyable fix commands on the **[Interactive 31-Rule Explorer](https://srawong1960-cloud.github.io/agentlint/#rules)**, read **[docs/rules.md](docs/rules.md)**, or run `agentlint rules <RULE_ID>` in your terminal.

| Category | Rules | Count | What it guards against |
| --- | --- | :---: | --- |
| **Security** | `SEC001` to `SEC006` | **6** | Hidden/bidi Unicode (`U+200B`, `U+202E`, Tags), hardcoded API keys/PEMs, malicious HTML comments, prompt-injection bypasses, `curl \| sh` pipes, and hardcoded personal paths |
| **MCP & Codex Config** | `MCP001` to `MCP005` | **5** | Invalid JSON/TOML syntax, plaintext `env` secrets instead of `${ENV_VAR}`, unpinned `npx`/`uvx` servers, missing `command`/`url`, and insecure remote `http://` |
| **Permissions & Sandbox** | `PRM001` to `PRM004` | **4** | `sandbox_mode = "danger-full-access"`, `approval_policy = "never"`, Claude `bypassPermissions` / `Bash(*)` wildcards, and malformed `.claude/settings.json` |
| **Agent Skills (`SKILL.md`)** | `SKL001` to `SKL004` | **4** | Missing line-1 `---` YAML frontmatter, missing `name`/`description`, invalid kebab-case or folder mismatch, and descriptions exceeding 1,024 chars |
| **Token Budget** | `TOK001` to `TOK004` | **4** | Instruction bloat (`> 2,500` warn / `> 6,000` error), nearly empty files (`< 10` words), and workspace total bloat (`> 8,000` tokens) |
| **Vibe Hygiene** | `VIB001` to `VIB003` | **3** | `.env`/key files missing from `.gitignore`, unshielded `.cursorignore`/`.claudeignore`, and missing `package.json` scripts referenced in instructions |
| **Cursor Rules (`.mdc`)** | `CUR001` to `CUR002` | **2** | Missing `.mdc` YAML frontmatter (`description`/`globs`/`alwaysApply`) and oversized `alwaysApply: true` bloat (`> 800` tokens) |
| **Config Drift** | `DRF001` to `DRF002` | **2** | Unlinked sibling root files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`) and diverged file sizes |
| **Local References** | `REF001` | **1** | Broken relative file paths or Markdown links inside instruction files |

---

## Integrations and Automation

Click any integration block to expand its copy-ready configuration:

<details>
<summary><strong>MCP Server (Codex, Claude Code, Cursor):</strong> 5 native tools over JSON-RPC 2.0 stdio</summary>

`agentlint mcp` exposes `agentlint_doctor`, `agentlint_check`, `agentlint_init_preview`, `agentlint_stats`, and `agentlint_explain_rule`.

**OpenAI Codex (`.codex/config.toml`)**
```toml
[mcp_servers.agentlint]
command = "agentlint"
args = ["mcp"]
```

**Claude Code / Cursor (`.mcp.json`)**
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

</details>

<details>
<summary><strong>GitHub Actions &amp; SARIF 2.1.0 Code Scanning:</strong> fail PRs on errors and publish Security alerts</summary>

```yaml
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

</details>

<details>
<summary><strong>pre-commit Hook &amp; <code>.agentlint.toml</code> Configuration</strong></summary>

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/srawong1960-cloud/agentlint
    rev: v0.4.0
    hooks:
      - id: agentlint
```

```toml
# .agentlint.toml
max_file_tokens_warn = 2500
max_file_tokens_error = 6000
max_total_tokens_warn = 8000
max_always_apply_rule_tokens = 800
disable = ["DRF001"]
ignore_paths = ["examples", "vendor"]
```

</details>

---

## FAQ and Common Misconceptions

### Isn't this the same as the built-in safety filter from OpenAI / Anthropic / Google?
**No.** Cloud safety filters moderate chat prompts during inference; they do not audit the config files in your repository.

| Area | Built-in AI Safety Filters | `agentlint` |
| --- | --- | --- |
| **Where it runs** | Provider cloud server during chat | Local machine & GitHub CI *before* commit or agent load |
| **Stops `.env` / API key leaks on `git push`?** | No | **Yes** (`VIB001`, `VIB002`, `SEC002`, `MCP002`, `shield`) |
| **Catches hidden Unicode backdoors & unsafe sandboxes?** | No | **Yes** (`SEC001`, `SEC003`, `PRM001`, `PRM002`, `PRM003`) |
| **Detects stale `AGENTS.md` paths & missing scripts?** | No | **Yes** (`REF001`, `VIB003`, `TOK001` to `TOK004`) |
| **Works across every AI coding tool at once?** | Single vendor only | **Yes** (Codex, Claude Code, Cursor, Copilot, Gemini) |

### Does `agentlint` slow down Vibe Coding?
**No.** Scans finish in **~0.1 to 0.3 seconds** because `agentlint` inspects agent config files and ignore shields rather than your whole source tree. The Git hook (`agentlint shield install`) blocks **only critical `ERROR` findings**, never warnings, and can be suppressed per line (`<!-- agentlint-ignore RULE -->`), configured in `.agentlint.toml`, or bypassed anytime.

### Is `agentlint` a `SKILL.md` prompt or an actual tool?
`agentlint` is a **deterministic Python static-analysis tool** (like ESLint or Ruff), not prompt text. Run it in your terminal, in CI, or over `agentlint mcp` so agents query verified Python outputs.

### Technical Guarantees
- **Zero external runtime dependencies**: Pure Python 3.11+ standard library.
- **100% offline**: Zero network imports (`urllib.request`, `http.client`, `socket`), zero `subprocess` calls, zero telemetry.
- **Secret masking**: Detected credentials are masked before printing to terminal, JSON, or SARIF output.

---

## Contributing, Security and License

- Contributions welcome: see [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- Report security issues privately via [SECURITY.md](SECURITY.md).
- MIT License: see [LICENSE](LICENSE).
