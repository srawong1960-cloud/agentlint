"""Dangerous agent permission and sandbox auditor (PRM001-PRM004)."""

from __future__ import annotations

import json
import re
import tomllib
from typing import Any

from agentlint.models import DiscoveredFile, FileKind, Finding, Severity

_DANGEROUS_CLAUDE_ALLOW_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("wildcard all tools", re.compile(r"^\*$")),
    ("unrestricted Bash execution", re.compile(r"^Bash(?:\(\s*\*?\s*\))?$")),
    ("wildcard rm execution", re.compile(r"^Bash\(\s*rm\b.*\*\s*\)$")),
    ("wildcard sudo execution", re.compile(r"^Bash\(\s*sudo\b.*\)$")),
    ("wildcard curl/wget execution", re.compile(r"^Bash\(\s*(?:curl|wget)\b.*\*\s*\)$")),
]


def analyze_permissions(df: DiscoveredFile, text: str) -> list[Finding]:
    """Audit Codex TOML and Claude Code settings.json for unsafe permission overrides."""
    if df.kind == FileKind.CODEX_CONFIG:
        return _audit_codex_permissions(df, text)
    if df.kind == FileKind.CLAUDE_SETTINGS:
        return _audit_claude_settings(df, text)
    return []


def _audit_codex_permissions(df: DiscoveredFile, text: str) -> list[Finding]:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return []  # Syntax error already reported by MCP001

    if not isinstance(data, dict):
        return []

    findings: list[Finding] = []
    _check_codex_table(df, data, prefix="", findings=findings)

    profiles = data.get("profiles")
    if isinstance(profiles, dict):
        for profile_name, profile_cfg in profiles.items():
            if isinstance(profile_cfg, dict):
                _check_codex_table(
                    df, profile_cfg, prefix=f"profiles.{profile_name}.", findings=findings
                )

    return findings


def _check_codex_table(
    df: DiscoveredFile,
    table: dict[str, Any],
    prefix: str,
    findings: list[Finding],
) -> None:
    sandbox = str(table.get("sandbox_mode", "")).strip().lower()
    if sandbox == "danger-full-access":
        findings.append(
            Finding(
                rule_id="PRM001",
                severity=Severity.ERROR,
                file=df.rel_path,
                message=(
                    f"Codex config sets `{prefix}sandbox_mode = \"danger-full-access\"`, "
                    "disabling host sandbox isolation."
                ),
                hint="Use `workspace-write` or `read-only` in shared repository configs.",
            )
        )

    approval = str(table.get("approval_policy", "")).strip().lower()
    if approval == "never":
        findings.append(
            Finding(
                rule_id="PRM002",
                severity=Severity.ERROR,
                file=df.rel_path,
                message=(
                    f"Codex config sets `{prefix}approval_policy = \"never\"`, "
                    "bypassing all human confirmation gates."
                ),
                hint="Use `on-request` or `untrusted` in repository-level `.codex/config.toml`.",
            )
        )


def _audit_claude_settings(df: DiscoveredFile, text: str) -> list[Finding]:
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("Top-level JSON must be an object.")
    except (json.JSONDecodeError, ValueError) as exc:
        return [
            Finding(
                rule_id="PRM004",
                severity=Severity.ERROR,
                file=df.rel_path,
                line=getattr(exc, "lineno", None),
                column=getattr(exc, "colno", None),
                message=f"Invalid JSON syntax in Claude settings: {exc}",
                hint="Fix the JSON syntax in `.claude/settings.json`.",
            )
        ]

    findings: list[Finding] = []
    perms = data.get("permissions")
    if not isinstance(perms, dict):
        return findings

    default_mode = str(perms.get("defaultMode", "")).strip()
    if default_mode in {"bypassPermissions", "dontAsk"}:
        findings.append(
            Finding(
                rule_id="PRM003",
                severity=Severity.ERROR,
                file=df.rel_path,
                message=(
                    f"Claude settings sets `permissions.defaultMode = \"{default_mode}\"`, "
                    "which disables interactive permission prompts."
                ),
                hint="Remove `bypassPermissions`/`dontAsk` from shared repository settings.",
            )
        )

    allow_list = perms.get("allow")
    if isinstance(allow_list, list):
        for entry in allow_list:
            entry_str = str(entry).strip()
            for label, pat in _DANGEROUS_CLAUDE_ALLOW_PATTERNS:
                if pat.match(entry_str):
                    findings.append(
                        Finding(
                            rule_id="PRM003",
                            severity=Severity.ERROR,
                            file=df.rel_path,
                            message=(
                                f"Claude settings `permissions.allow` grants {label} (`{entry_str}`)."
                            ),
                            hint="Scope allowed commands narrowly (e.g., `Bash(npm test)` or `Bash(pytest)`).",
                        )
                    )
                    break

    return findings
