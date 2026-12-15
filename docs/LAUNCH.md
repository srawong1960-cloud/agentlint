# Maintainer Launch Kit

This guide covers installing `agentlint` today from GitHub, publishing `agentlint-cli` to PyPI with Trusted Publishing (OIDC), announcing the project cleanly, and preparing the OpenAI Codex for Open Source application.

## Current Primary Install (Pre-PyPI)

`agentlint-cli` is not yet published on PyPI. Until the initial PyPI release is published, use the working GitHub install command everywhere in public docs and announcements:

```bash
pip install git+https://github.com/srawong1960-cloud/agentlint.git
agentlint --version
```

## 1. PyPI Trusted Publishing Setup (`agentlint-cli`)

The distribution name in `pyproject.toml` is `agentlint-cli` (providing the `agentlint` CLI command and `agentlint` Python package).

1. Sign in to PyPI (`https://pypi.org`) and open **Account settings -> Publishing -> Add a new pending publisher**.
2. Configure the pending publisher:
   - **PyPI Project Name:** `agentlint-cli`
   - **Owner:** `srawong1960-cloud`
   - **Repository name:** `agentlint`
   - **Workflow name:** `release.yml`
   - **Environment name:** `pypi`
3. In GitHub (`srawong1960-cloud/agentlint`), open **Actions -> Publish to PyPI -> Run workflow** (`main`) to publish the wheel and sdist via OIDC with no long-lived API tokens.
4. Once published, verify in a clean environment (currently pending first PyPI publish):

```bash
pip install agentlint-cli
agentlint --version
```

## 2. Codex for Open Source Readiness Checklist

- Public repository under OSI-approved MIT license (`LICENSE`).
- Zero runtime dependencies, 100% offline deterministic execution, masked secret outputs.
- Cross-platform CI (`ubuntu-latest`, `windows-latest`, `macos-latest`) on Python 3.11-3.14.
- Versioned releases (`v0.2.0`, `v0.3.0`, `v0.4.0`), `CHANGELOG.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `.github/dependabot.yml`.
- Installable now via `pip install git+https://github.com/srawong1960-cloud/agentlint.git` (PyPI `agentlint-cli` pending Trusted Publishing setup) + organic developer adoption (GitHub stars, issues, PRs).

## 3. Authentic Community Launch Drafts

### Hacker News (Show HN)

**Title:**
`Show HN: agentlint - Static security and context linter for AGENTS.md, SKILL.md, and MCP configs`

**Body:**
```text
Hi HN,

I built agentlint, a zero-dependency Python 3.11+ static analyzer and MCP server for repository AI coding configs (AGENTS.md, CLAUDE.md, SKILL.md, Cursor .mdc, .codex/config.toml, .claude/settings.json, and .mcp.json).

Problem it solves:
- Rules File Backdoor vectors: invisible zero-width/bidi/Tag Unicode (U+E0000..U+E007F) and hidden HTML comments inside copied instruction or skill files.
- Secret & sandbox slips: unignored .env files, plaintext credentials in .mcp.json env blocks, or danger-full-access / bypassPermissions overrides committed to Git.
- Context rot: bloated alwaysApply rules, dead file references (REF001), or stale npm scripts in AGENTS.md (VIB003).

What is included:
- 31 built-in deterministic rules (no LLM calls, no network imports, no subprocesses).
- `agentlint doctor` 0-100 readiness report, `agentlint fix --all`, and `agentlint shield install` pre-commit hook.
- `--write-baseline` / `--baseline` for incremental CI adoption plus SARIF 2.1.0 output.
- `agentlint mcp` stdio server exposing 5 tools directly to Codex, Claude Code, and Cursor.

Install: pip install git+https://github.com/srawong1960-cloud/agentlint.git
Repo: https://github.com/srawong1960-cloud/agentlint
Docs: https://srawong1960-cloud.github.io/agentlint/

Feedback on false positives or missing config formats is very welcome.
```

### Reddit (`r/Python`, `r/OpenAI`, `r/ClaudeAI`, `r/cursor`)

**Title:**
`Built agentlint: a zero-dependency security linter, Vibe Doctor, and MCP server for AGENTS.md, SKILL.md, Cursor rules, and MCP configs`

**Body:**
```text
If you commit AGENTS.md, CLAUDE.md, SKILL.md, Cursor .mdc rules, .codex/config.toml, .claude/settings.json, or .mcp.json to repos, it is surprisingly easy for hidden Unicode smuggling, unpinned `npx -y` servers, permissive sandbox overrides, or unignored .env files to slip through code review.

I wrote `agentlint` to catch those locally (~0.2s) and in CI with pure Python 3.11+ stdlib (zero external packages, zero network calls):

- 31 deterministic rules across security (SEC), permissions (PRM), vibe hygiene (VIB), MCP (MCP), skills (SKL), Cursor rules (CUR), tokens (TOK), dead refs (REF), and config drift (DRF)
- `agentlint init --smart` to bootstrap AGENTS.md + .gitignore/.cursorignore/.claudeignore
- `agentlint fix --all` to strip dangerous invisible Unicode and add missing SKILL.md / .mdc frontmatter headers
- `agentlint check . --write-baseline` / `--baseline` so existing repos can adopt CI checks incrementally
- `agentlint mcp` zero-dep JSON-RPC 2.0 server so your coding agent can inspect findings itself

Install: pip install git+https://github.com/srawong1960-cloud/agentlint.git
GitHub: https://github.com/srawong1960-cloud/agentlint
Rule Explorer: https://srawong1960-cloud.github.io/agentlint/
```

## 4. OpenAI Codex for OSS Application Copy

Ready-to-paste copy for the OpenAI Codex for Open Source application form. All metrics and links below match the current repository state.

### Project Links & Metadata

```text
Project Name: agentlint
Distribution Name (pyproject.toml): agentlint-cli (PyPI publish pending; installable from GitHub)
Install Command: pip install git+https://github.com/srawong1960-cloud/agentlint.git
GitHub URL: https://github.com/srawong1960-cloud/agentlint
Live Docs URL: https://srawong1960-cloud.github.io/agentlint/
License: MIT
```

### Project Summary

```text
agentlint is an open-source, zero-dependency Python 3.11+ static security and context-hygiene linter for AI coding agent repository configurations. It audits AGENTS.md, CLAUDE.md, GEMINI.md, SKILL.md, Cursor .mdc rules, .codex/config.toml, .claude/settings.json, mcp.json/.mcp.json, and secret ignore files (.gitignore, .cursorignore, .claudeignore) completely offline. It helps developers and maintainers catch Rules File Backdoor Unicode smuggling, hardcoded credentials, unsafe sandbox/approval overrides, broken file or script references, and instruction token bloat before commits or agent execution.
```

### Why It Directly Helps Codex & OSS Maintainers

```text
Open source repositories increasingly ship AGENTS.md, SKILL.md, .codex/config.toml, and MCP configs for contributors using OpenAI Codex and peer coding agents. Without deterministic checks, PRs and copied skills can introduce:
1. Unsafe Codex repository settings: PRM001 and PRM002 flag `sandbox_mode = "danger-full-access"` and `approval_policy = "never"` in `.codex/config.toml` (including `[profiles.*]`), while MCP001-MCP005 catch malformed TOML/JSON, plaintext `env` secrets, unpinned `npx`/`uvx` servers, missing entrypoints, and non-local `http://` endpoints.
2. Rules File Backdoor & secret leaks: SEC001-SEC006 and VIB001-VIB002 detect invisible zero-width/bidi/Tag Unicode (`U+E0000..U+E007F`), suspicious hidden HTML comments, prompt-injection bypass phrases, hardcoded API keys/PEMs, and unignored `.env` or private key files.
3. Context rot in AGENTS.md and SKILL.md: SKL001-SKL004 validate `SKILL.md` against the agentskills.io specification, REF001 and VIB003 catch stale repo paths and missing `package.json` scripts, TOK001-TOK004 guard token budgets, and DRF001-DRF002 detect multi-agent config drift.
4. Frictionless maintainer adoption: Maintainers can bootstrap repos with `agentlint init --smart`, auto-clean Unicode and scaffold frontmatter via `agentlint fix --all`, enforce local `ERROR`-only pre-commit checks via `agentlint shield install`, adopt CI incrementally with `--write-baseline` / `--baseline` and SARIF 2.1.0, or expose 5 native tools directly inside Codex via `agentlint mcp` in `.codex/config.toml`.
```

### Technical Architecture

```text
agentlint is implemented strictly on the Python 3.11+ standard library with zero external runtime dependencies, zero network imports (no urllib, http, or socket usage), and zero subprocess calls. It combines deterministic file discovery, Unicode and pattern scanning, native JSON/TOML (`tomllib`) config validation, secret masking before terminal/JSON/SARIF/Markdown rendering, a weighted 0-100 Vibe Readiness Doctor (`agentlint doctor`), a PEP 561 typed Python API (`py.typed`), and a built-in JSON-RPC 2.0 stdio MCP server (`agentlint mcp`) exposing `agentlint_doctor`, `agentlint_check`, `agentlint_init_preview`, `agentlint_stats`, and `agentlint_explain_rule`.
```

### Verified Metrics

```text
- Rules: 31 deterministic built-in rules across 9 categories (14 error, 14 warning, 3 info)
- Tests: 50+ passing unit tests (stdlib `unittest`)
- Runtime Dependencies: 0 (pure Python 3.11+ standard library)
- Execution Model: 100% offline, deterministic static analysis
- License: MIT
- GitHub URL: https://github.com/srawong1960-cloud/agentlint
- Live Docs URL: https://srawong1960-cloud.github.io/agentlint/
```
