# `agentlint` Rules Reference

`agentlint` ships with **31 built-in rules** grouped into 9 categories. Run `agentlint rules <RULE_ID>` in your terminal to inspect any rule's details at any time.

## Security (`SEC`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `SEC001` | `error` | `hidden-unicode` | Detects zero-width, bidirectional override (Trojan Source), and Unicode Tag (`U+E0000..U+E007F`) characters. Auto-fixable via `agentlint fix`. |
| `SEC002` | `error` | `hardcoded-secret` | Detects hardcoded OpenAI, Anthropic, GitHub, Google, AWS, Slack, Stripe, and PEM private keys. |
| `SEC003` | `error` | `suspicious-hidden-comment` | Detects HTML comments (`<!-- ... -->`) concealing prompt-injection or exfiltration directives. |
| `SEC004` | `warning` | `prompt-injection-pattern` | Detects prompt-override, stealth concealment, and safety-bypass phrases outside fenced code blocks. |
| `SEC005` | `warning` | `unsafe-remote-exec` | Detects remote script execution pipes such as `curl ... \| sh` or `iex (irm ...)`. |
| `SEC006` | `warning` | `hardcoded-personal-path` | Detects hardcoded machine-specific user paths (`/Users/<name>/`, `/home/<name>/`, `C:\Users\<name>\`). |

## Permissions & Sandbox (`PRM`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `PRM001` | `error` | `codex-danger-full-access` | Flags `sandbox_mode = "danger-full-access"` in repository-level `.codex/config.toml` (including profiles). |
| `PRM002` | `error` | `codex-approval-never` | Flags `approval_policy = "never"` in shared `.codex/config.toml` (including profiles). |
| `PRM003` | `error` | `claude-overpermissive-settings` | Flags `bypassPermissions` / `dontAsk` or dangerous wildcards (`*`, `Bash(*)`, `Bash(rm ... *)`, `Bash(sudo ...)`) in `.claude/settings.json`. |
| `PRM004` | `error` | `invalid-claude-settings` | Flags invalid JSON syntax in `.claude/settings.json`. |

## Agent Skills Spec (`SKL`)

Validates `SKILL.md` files against the open [Agent Skills specification](https://agentskills.io):

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `SKL001` | `error` | `skill-missing-frontmatter` | Flags `SKILL.md` missing a valid YAML frontmatter block starting on line 1 (`---`). |
| `SKL002` | `error` | `skill-missing-required-fields` | Flags missing required `name` or `description` frontmatter field. |
| `SKL003` | `warning` | `skill-invalid-name` | Flags `name` violating `[a-z0-9-]` / 1 to 64 char constraints or not matching parent folder name. |
| `SKL004` | `warning` | `skill-description-too-long` | Flags `description` exceeding the 1,024-character limit. |

## Cursor `.mdc` Rules (`CUR`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `CUR001` | `warning` | `cursor-mdc-missing-frontmatter` | Flags `.cursor/rules/*.mdc` missing YAML frontmatter (`description`, `globs`, `alwaysApply`). |
| `CUR002` | `info` | `cursor-always-apply-bloat` | Flags large `.mdc` rules using `alwaysApply: true` above `max_always_apply_rule_tokens` (default: 800). |

## Token Budget & Structure (`TOK`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `TOK001` | `warning` | `token-budget-warning` | Flags instruction/skill files above `max_file_tokens_warn` (default: 2,500). |
| `TOK002` | `error` | `token-budget-exceeded` | Flags instruction/skill files above `max_file_tokens_error` (default: 6,000). |
| `TOK003` | `info` | `empty-instruction-file` | Flags empty or near-empty (< 10 words) instruction files. |
| `TOK004` | `warning` | `workspace-token-bloat` | Flags combined instruction load above `max_total_tokens_warn` (default: 8,000). |

## References (`REF`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `REF001` | `warning` | `broken-local-reference` | Flags backtick paths or Markdown links pointing to missing files/directories in the repo. |

## MCP & Codex Config (`MCP`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `MCP001` | `error` | `invalid-config-syntax` | Flags malformed JSON (`mcp.json` / `.mcp.json`) or TOML (`.codex/config.toml`). |
| `MCP002` | `error` | `mcp-plaintext-secret` | Flags plaintext credentials inside MCP `env` blocks instead of `${ENV_VAR}` references. |
| `MCP003` | `warning` | `mcp-unpinned-package` | Flags unpinned remote packages run via `npx`, `bunx`, `pnpx`, `uvx`, or `pipx`. |
| `MCP004` | `error` | `mcp-missing-entrypoint` | Flags MCP server entries missing both `command` and `url`. |
| `MCP005` | `warning` | `mcp-insecure-http` | Flags non-local MCP servers using unencrypted `http://`. |

## Cross-Agent Drift (`DRF`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `DRF001` | `info` | `multi-agent-config-drift` | Flags multiple root instruction files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursorrules`) without cross-referencing a shared source of truth. |
| `DRF002` | `warning` | `diverged-instruction-files` | Flags unlinked sibling root instruction files whose sizes have significantly diverged. Run `agentlint sync` to fix. |

## Vibe-Coding Hygiene (`VIB`)

| Rule | Severity | Name | Description |
| --- | --- | --- | --- |
| `VIB001` | `error` | `unignored-sensitive-file` | Flags `.env`, `.env.*` (excluding safe templates like `.env.example`), `*.pem`, `*.key`, `id_rsa`, `id_ed25519`, `.npmrc`, or `.pypirc` not excluded by `.gitignore`. |
| `VIB002` | `warning` | `ai-unshielded-secrets` | Flags sensitive `.env` or key files not shielded by `.cursorignore` or `.claudeignore`. Fix via `agentlint fix --shield-env`. |
| `VIB003` | `warning` | `package-script-drift` | Flags `npm`/`pnpm`/`yarn`/`bun` scripts referenced in root instruction files that do not exist in `package.json`. |

## Inline & Project Suppressions

- **Single line**: `<!-- agentlint-ignore SEC004 -->` or `# agentlint-ignore REF001`
- **Whole file**: `<!-- agentlint-disable TOK001, DRF001 -->`
- **CLI flags**: `agentlint check . --select SEC001,PRM001` or `agentlint check . --ignore DRF001`
- **Project config**: Set `disable = ["DRF001"]` in `.agentlint.toml` or `[tool.agentlint]` in `pyproject.toml`.
