# Maintainer Launch Kit

This guide covers publishing `agentlint-cli` to PyPI with Trusted Publishing (OIDC), announcing the project cleanly, and preparing the OpenAI Codex for Open Source application.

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
4. Verify in a clean environment:

```bash
pip install agentlint-cli
agentlint --version
```

## 2. Codex for Open Source Readiness Checklist

- Public repository under OSI-approved MIT license (`LICENSE`).
- Zero runtime dependencies, 100% offline deterministic execution, masked secret outputs.
- Cross-platform CI (`ubuntu-latest`, `windows-latest`, `macos-latest`) on Python 3.11-3.14.
- Versioned releases (`v0.2.0`, `v0.3.0`, `v0.4.0`), `CHANGELOG.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `.github/dependabot.yml`.
- Real PyPI package (`agentlint-cli`) + organic developer adoption (GitHub stars, issues, PRs, PyPI downloads).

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

GitHub: https://github.com/srawong1960-cloud/agentlint
Rule Explorer: https://srawong1960-cloud.github.io/agentlint/
```
