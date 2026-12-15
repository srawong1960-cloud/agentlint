"""Core scanning engine orchestrating discovery, analyzers, and suppressions."""

from __future__ import annotations

from pathlib import Path

from agentlint.analyzers import parse_suppressions
from agentlint.analyzers.drift import analyze_drift
from agentlint.analyzers.frontmatter import analyze_frontmatter
from agentlint.analyzers.mcp import analyze_mcp_config
from agentlint.analyzers.permissions import analyze_permissions
from agentlint.analyzers.references import analyze_references
from agentlint.analyzers.security import analyze_security
from agentlint.analyzers.tokens import (
    analyze_tokens,
    analyze_workspace_tokens,
    compute_stats,
)
from agentlint.analyzers.vibe import analyze_vibe_workspace
from agentlint.config import load_config
from agentlint.discovery import discover_files
from agentlint.models import Finding, ScanConfig, ScanResult


def scan_path(
    target: Path,
    config: ScanConfig | None = None,
    config_path: Path | None = None,
) -> ScanResult:
    """Scan a file or repository directory and return a populated ScanResult."""
    resolved = target.resolve()
    repo_root = resolved.parent if resolved.is_file() else resolved

    if config is None:
        config = load_config(repo_root, explicit_path=config_path)

    discovered = discover_files(resolved, config)
    result = ScanResult(root=repo_root, files=discovered)

    contents: dict[str, str] = {}
    file_suppressions: dict[str, tuple[set[str], dict[int, set[str]]]] = {}

    for df in discovered:
        try:
            text = df.path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        contents[df.rel_path] = text
        file_suppressions[df.rel_path] = parse_suppressions(text)

        stats = compute_stats(df, text)
        result.stats.append(stats)

        per_file_findings: list[Finding] = []
        per_file_findings.extend(analyze_security(df, text))
        per_file_findings.extend(analyze_frontmatter(df, text, stats, config))
        per_file_findings.extend(analyze_permissions(df, text))
        per_file_findings.extend(analyze_tokens(df, stats, config))
        per_file_findings.extend(analyze_references(df, text, repo_root))
        per_file_findings.extend(analyze_mcp_config(df, text))

        result.findings.extend(
            _filter_findings(
                per_file_findings,
                config=config,
                file_disabled=file_suppressions[df.rel_path][0],
                line_disabled=file_suppressions[df.rel_path][1],
            )
        )

    # Cross-file checks
    workspace_findings: list[Finding] = []
    workspace_findings.extend(analyze_workspace_tokens(result.stats, config))
    workspace_findings.extend(analyze_drift(discovered, contents))
    if not resolved.is_file():
        workspace_findings.extend(
            analyze_vibe_workspace(repo_root, discovered, contents, config)
        )

    for finding in workspace_findings:
        if _rule_enabled(finding.rule_id, config):
            result.findings.append(finding)

    # Sort deterministically: severity desc, file asc, line asc, rule_id asc
    result.findings.sort(
        key=lambda f: (-f.severity.rank, f.file, f.line or 0, f.rule_id)
    )
    return result


def _rule_enabled(rule_id: str, config: ScanConfig) -> bool:
    if config.selected_rules and rule_id not in config.selected_rules:
        return False
    if rule_id in config.disabled_rules:
        return False
    return True


def _filter_findings(
    findings: list[Finding],
    config: ScanConfig,
    file_disabled: set[str],
    line_disabled: dict[int, set[str]],
) -> list[Finding]:
    kept: list[Finding] = []
    for f in findings:
        if not _rule_enabled(f.rule_id, config):
            continue
        if f.rule_id in file_disabled:
            continue
        if f.line is not None and f.line in line_disabled:
            suppressed = line_disabled[f.line]
            if not suppressed or f.rule_id in suppressed:
                continue
        kept.append(f)
    return kept
