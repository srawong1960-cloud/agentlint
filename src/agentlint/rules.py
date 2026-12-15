"""Canonical rule registry for agentlint (30 built-in rules)."""

from __future__ import annotations

from agentlint.models import Rule, Severity

RULES: dict[str, Rule] = {
    # --- Security (SEC001-SEC006) ---
    "SEC001": Rule(
        rule_id="SEC001",
        name="hidden-unicode",
        category="security",
        default_severity=Severity.ERROR,
        summary="Hidden, zero-width, or bidirectional Unicode character detected.",
        help_text=(
            "Invisible Unicode characters (such as zero-width spaces, bidirectional "
            "overrides, or Unicode Tag characters U+E0000..U+E007F) can conceal "
            "malicious instructions from human reviewers while still being parsed "
            "by AI coding agents (Rules File Backdoor / Trojan Source). Run "
            "`agentlint fix` to strip them safely."
        ),
    ),
    "SEC002": Rule(
        rule_id="SEC002",
        name="hardcoded-secret",
        category="security",
        default_severity=Severity.ERROR,
        summary="Hardcoded API key, access token, or private key detected.",
        help_text=(
            "Agent instruction files and configs are frequently committed to git "
            "and sent verbatim to LLM providers. Remove hardcoded secrets and use "
            "environment variables instead."
        ),
    ),
    "SEC003": Rule(
        rule_id="SEC003",
        name="suspicious-hidden-comment",
        category="security",
        default_severity=Severity.ERROR,
        summary="HTML comment contains suspicious agent override or exfiltration directive.",
        help_text=(
            "Markdown renderers hide HTML comments from human readers, making them "
            "a common hiding place for prompt injections targeting AI coding agents."
        ),
    ),
    "SEC004": Rule(
        rule_id="SEC004",
        name="prompt-injection-pattern",
        category="security",
        default_severity=Severity.WARNING,
        summary="Instruction text contains a prompt-injection or safety-bypass phrase.",
        help_text=(
            "Phrases instructing an agent to ignore prior instructions, hide actions "
            "from the user, or bypass security checks indicate potential prompt injection."
        ),
    ),
    "SEC005": Rule(
        rule_id="SEC005",
        name="unsafe-remote-exec",
        category="security",
        default_severity=Severity.WARNING,
        summary="Unsafe remote script execution pipe (e.g., curl | sh).",
        help_text=(
            "Piping remote URLs directly into a shell inside agent instructions can "
            "cause agents to execute unverified remote code automatically."
        ),
    ),
    "SEC006": Rule(
        rule_id="SEC006",
        name="hardcoded-personal-path",
        category="security",
        default_severity=Severity.WARNING,
        summary="Hardcoded personal/machine-specific absolute filesystem path.",
        help_text=(
            "Paths like /Users/alice/... or C:\\Users\\bob\\... break portability for "
            "teammates and CI agents while leaking local usernames. Use repository-relative "
            "paths or environment variables like $HOME."
        ),
    ),
    # --- Permissions & Sandbox Audits (PRM001-PRM004) ---
    "PRM001": Rule(
        rule_id="PRM001",
        name="codex-danger-full-access",
        category="permissions",
        default_severity=Severity.ERROR,
        summary="Codex config sets sandbox_mode to 'danger-full-access'.",
        help_text=(
            "Setting `sandbox_mode = \"danger-full-access\"` in a repository-level "
            "`.codex/config.toml` disables filesystem and network isolation boundaries "
            "for anyone opening the repository. Use `workspace-write` or `read-only`."
        ),
    ),
    "PRM002": Rule(
        rule_id="PRM002",
        name="codex-approval-never",
        category="permissions",
        default_severity=Severity.ERROR,
        summary="Codex config sets approval_policy to 'never'.",
        help_text=(
            "Setting `approval_policy = \"never\"` in a shared `.codex/config.toml` "
            "removes human-in-the-loop confirmation before running shell commands or "
            "MCP tools. Prefer `on-request` or `untrusted`."
        ),
    ),
    "PRM003": Rule(
        rule_id="PRM003",
        name="claude-overpermissive-settings",
        category="permissions",
        default_severity=Severity.ERROR,
        summary="Claude Code settings bypass permission checks or allow wildcard shell execution.",
        help_text=(
            "Project `.claude/settings.json` files should not set `defaultMode` to "
            "`bypassPermissions` / `dontAsk` or allow wildcard dangerous tools such as "
            "`Bash(*)`, `Bash(rm:*)`, `Bash(sudo:*)`, or `Bash(curl:*)`."
        ),
    ),
    "PRM004": Rule(
        rule_id="PRM004",
        name="invalid-claude-settings",
        category="permissions",
        default_severity=Severity.ERROR,
        summary="Claude Code settings file contains invalid JSON syntax.",
        help_text=(
            "Malformed JSON in `.claude/settings.json` prevents Claude Code from "
            "applying project permission guardrails."
        ),
    ),
    # --- Agent Skills Spec (SKL001-SKL004) ---
    "SKL001": Rule(
        rule_id="SKL001",
        name="skill-missing-frontmatter",
        category="skills",
        default_severity=Severity.ERROR,
        summary="SKILL.md is missing valid YAML frontmatter starting on line 1.",
        help_text=(
            "Per the Agent Skills specification (agentskills.io), every SKILL.md "
            "must begin on line 1 with a YAML frontmatter block delimited by `---`."
        ),
    ),
    "SKL002": Rule(
        rule_id="SKL002",
        name="skill-missing-required-fields",
        category="skills",
        default_severity=Severity.ERROR,
        summary="SKILL.md frontmatter is missing required 'name' or 'description' field.",
        help_text=(
            "Coding agents discover skills during startup by reading the `name` and "
            "`description` fields from SKILL.md YAML frontmatter."
        ),
    ),
    "SKL003": Rule(
        rule_id="SKL003",
        name="skill-invalid-name",
        category="skills",
        default_severity=Severity.WARNING,
        summary="SKILL.md 'name' violates Agent Skills naming rules or parent directory match.",
        help_text=(
            "Per agentskills.io, `name` must be 1-64 characters of lowercase letters, "
            "digits, and hyphens (`[a-z0-9-]`), cannot start/end with `-`, and should "
            "match the parent skill folder name."
        ),
    ),
    "SKL004": Rule(
        rule_id="SKL004",
        name="skill-description-too-long",
        category="skills",
        default_severity=Severity.WARNING,
        summary="SKILL.md 'description' exceeds the 1,024-character specification limit.",
        help_text=(
            "Keep skill descriptions concise (<= 1,024 chars) because agents load all "
            "skill names and descriptions into every session prompt."
        ),
    ),
    # --- Cursor .mdc Rules (CUR001-CUR002) ---
    "CUR001": Rule(
        rule_id="CUR001",
        name="cursor-mdc-missing-frontmatter",
        category="cursor",
        default_severity=Severity.WARNING,
        summary="Cursor .mdc rule file is missing YAML frontmatter (description/globs/alwaysApply).",
        help_text=(
            "Cursor `.cursor/rules/*.mdc` files rely on YAML frontmatter (`description`, "
            "`globs`, `alwaysApply`) to decide when to attach the rule to context."
        ),
    ),
    "CUR002": Rule(
        rule_id="CUR002",
        name="cursor-always-apply-bloat",
        category="cursor",
        default_severity=Severity.INFO,
        summary="Large Cursor .mdc rule uses alwaysApply: true.",
        help_text=(
            "Rules with `alwaysApply: true` are injected into every chat turn. "
            "Scope large rules with `globs` or `description` to save context tokens."
        ),
    ),
    # --- Token Budget & Structure (TOK001-TOK004) ---
    "TOK001": Rule(
        rule_id="TOK001",
        name="token-budget-warning",
        category="tokens",
        default_severity=Severity.WARNING,
        summary="Instruction file exceeds recommended token budget.",
        help_text=(
            "Oversized instruction files consume context window on every turn and "
            "dilute instruction adherence. Split detailed docs into linked files."
        ),
    ),
    "TOK002": Rule(
        rule_id="TOK002",
        name="token-budget-exceeded",
        category="tokens",
        default_severity=Severity.ERROR,
        summary="Instruction file critically exceeds maximum token budget.",
        help_text=(
            "Very large instruction files significantly increase API costs and "
            "degrade agent accuracy. Trim or split into modular docs/skills."
        ),
    ),
    "TOK003": Rule(
        rule_id="TOK003",
        name="empty-instruction-file",
        category="tokens",
        default_severity=Severity.INFO,
        summary="Instruction file is empty or contains almost no content.",
        help_text=(
            "An empty instruction file adds noise to the repository without "
            "helping coding agents. Populate it or remove it."
        ),
    ),
    "TOK004": Rule(
        rule_id="TOK004",
        name="workspace-token-bloat",
        category="tokens",
        default_severity=Severity.WARNING,
        summary="Combined workspace agent instructions exceed recommended total token budget.",
        help_text=(
            "Total tokens across discovered instruction files are high. Consolidate "
            "duplicate instructions or move reference material out of always-loaded files."
        ),
    ),
    # --- References (REF001) ---
    "REF001": Rule(
        rule_id="REF001",
        name="broken-local-reference",
        category="references",
        default_severity=Severity.WARNING,
        summary="Referenced local file or directory does not exist in the repository.",
        help_text=(
            "Outdated file paths in AGENTS.md/CLAUDE.md mislead coding agents and "
            "waste tool calls. Update or remove stale paths."
        ),
    ),
    # --- MCP & Codex Config (MCP001-MCP005) ---
    "MCP001": Rule(
        rule_id="MCP001",
        name="invalid-config-syntax",
        category="mcp",
        default_severity=Severity.ERROR,
        summary="MCP or Codex configuration file has invalid JSON/TOML syntax.",
        help_text=(
            "Malformed configuration files prevent Codex, Claude Code, and other "
            "clients from loading MCP servers or settings."
        ),
    ),
    "MCP002": Rule(
        rule_id="MCP002",
        name="mcp-plaintext-secret",
        category="mcp",
        default_severity=Severity.ERROR,
        summary="Plaintext credential detected inside MCP/Codex environment configuration.",
        help_text=(
            "Never hardcode API keys or tokens in mcp.json or config.toml. Reference "
            "environment variables (e.g., ${API_KEY}) or inject them at runtime."
        ),
    ),
    "MCP003": Rule(
        rule_id="MCP003",
        name="mcp-unpinned-package",
        category="mcp",
        default_severity=Severity.WARNING,
        summary="MCP server executes an unpinned remote package (e.g., npx -y without version).",
        help_text=(
            "Running unpinned packages via npx/uvx/pipx pulls the latest remote version "
            "automatically, creating a supply-chain risk. Pin an explicit version."
        ),
    ),
    "MCP004": Rule(
        rule_id="MCP004",
        name="mcp-missing-entrypoint",
        category="mcp",
        default_severity=Severity.ERROR,
        summary="MCP server definition is missing both 'command' and 'url'.",
        help_text=(
            "Each MCP server entry must specify either a local stdio 'command' or "
            "a remote HTTP/SSE 'url'."
        ),
    ),
    "MCP005": Rule(
        rule_id="MCP005",
        name="mcp-insecure-http",
        category="mcp",
        default_severity=Severity.WARNING,
        summary="Remote MCP server uses unencrypted HTTP instead of HTTPS.",
        help_text=(
            "Use https:// for non-local MCP servers to protect prompts, tool "
            "arguments, and auth tokens in transit."
        ),
    ),
    # --- Cross-Agent Drift (DRF001-DRF002) ---
    "DRF001": Rule(
        rule_id="DRF001",
        name="multi-agent-config-drift",
        category="drift",
        default_severity=Severity.INFO,
        summary="Multiple root agent instruction files exist without a shared reference.",
        help_text=(
            "Maintaining separate AGENTS.md, CLAUDE.md, GEMINI.md, or .cursorrules "
            "files leads to drift. Keep AGENTS.md as the canonical file and run "
            "`agentlint sync` to generate linked wrappers."
        ),
    ),
    "DRF002": Rule(
        rule_id="DRF002",
        name="diverged-instruction-files",
        category="drift",
        default_severity=Severity.WARNING,
        summary="Sibling root instruction files have significantly diverged in size and content.",
        help_text=(
            "When AGENTS.md and CLAUDE.md (or .cursorrules) contain different "
            "instructions without linking to each other, different coding agents "
            "will follow conflicting rules."
        ),
    ),
    # --- Vibe-Coding Hygiene (VIB001-VIB003) ---
    "VIB001": Rule(
        rule_id="VIB001",
        name="unignored-sensitive-file",
        category="vibe",
        default_severity=Severity.ERROR,
        summary="Sensitive .env or private key file is not excluded by .gitignore.",
        help_text=(
            "Local .env files, private keys (*.pem, *.key, id_rsa, id_ed25519), or "
            "package auth configs (.npmrc, .pypirc) are present without matching "
            "rules in .gitignore, risking accidental credential leaks on `git push`."
        ),
    ),
    "VIB002": Rule(
        rule_id="VIB002",
        name="ai-unshielded-secrets",
        category="vibe",
        default_severity=Severity.WARNING,
        summary="Sensitive .env or key files are not shielded by .cursorignore or .claudeignore.",
        help_text=(
            "Even when ignored by Git, AI coding assistants index workspace files "
            "unless blocked by `.cursorignore` or `.claudeignore`. Run `agentlint fix "
            "--shield-env` or `agentlint init --smart` to protect secrets."
        ),
    ),
    "VIB003": Rule(
        rule_id="VIB003",
        name="package-script-drift",
        category="vibe",
        default_severity=Severity.WARNING,
        summary="Instruction file references an npm/pnpm/yarn/bun script missing from package.json.",
        help_text=(
            "Outdated script commands in AGENTS.md/CLAUDE.md cause coding agents to "
            "fail verification steps and waste turns. Update the instruction or "
            "restore the script in package.json."
        ),
    ),
}
