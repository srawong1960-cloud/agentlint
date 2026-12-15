"""Output formatters: terminal, json, sarif (2.1.0), markdown, github."""

from __future__ import annotations

import json
from typing import Any

from agentlint import __version__
from agentlint.models import ScanResult, Severity
from agentlint.rules import RULES

_ANSI = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "yellow": "\033[33m",
    "cyan": "\033[36m",
    "green": "\033[32m",
}


def format_report(
    result: ScanResult,
    fmt: str = "terminal",
    use_color: bool = True,
    ascii_only: bool = False,
) -> str:
    fmt = fmt.lower()
    if fmt == "json":
        return format_json(result)
    if fmt == "sarif":
        return format_sarif(result)
    if fmt == "markdown":
        return format_markdown(result)
    if fmt == "github":
        return format_github(result)
    return format_terminal(result, use_color=use_color, ascii_only=ascii_only)


def _c(text: str, color: str, enabled: bool) -> str:
    if not enabled:
        return text
    return f"{_ANSI[color]}{text}{_ANSI['reset']}"


def format_terminal(
    result: ScanResult, use_color: bool = True, ascii_only: bool = False
) -> str:
    lines: list[str] = []
    sep = "-" if ascii_only else "—"
    header = (
        f"agentlint v{__version__} {sep} scanned {len(result.files)} file(s), "
        f"~{result.total_tokens:,} instruction tokens"
    )
    lines.append(_c(header, "bold", use_color))

    if not result.files:
        lines.append(
            _c(
                "No AI agent instruction or MCP/Codex config files found. "
                "Run `agentlint init` to scaffold AGENTS.md.",
                "dim",
                use_color,
            )
        )
        return "\n".join(lines)

    if not result.findings:
        lines.append(_c("PASS: No issues found.", "green", use_color))
        return "\n".join(lines)

    lines.append("")
    for f in result.findings:
        loc = f.file
        if f.line is not None:
            loc = f"{loc}:{f.line}"
            if f.column is not None:
                loc = f"{loc}:{f.column}"

        sev_color = {
            Severity.ERROR: "red",
            Severity.WARNING: "yellow",
            Severity.INFO: "cyan",
        }[f.severity]
        sev_label = _c(f"{f.severity.value.upper():<7}", sev_color, use_color)
        rule_label = _c(f.rule_id, "bold", use_color)
        lines.append(f"{sev_label} {rule_label}  {loc}")
        lines.append(f"        {f.message}")
        if f.snippet:
            lines.append(_c(f"        > {f.snippet}", "dim", use_color))
        if f.hint:
            lines.append(_c(f"        Hint: {f.hint}", "dim", use_color))

    counts = result.count_by_severity()
    lines.append("")
    summary = (
        f"Summary: {counts['error']} error(s), "
        f"{counts['warning']} warning(s), {counts['info']} info"
    )
    summary_color = "red" if counts["error"] else ("yellow" if counts["warning"] else "green")
    lines.append(_c(summary, summary_color, use_color))
    return "\n".join(lines)


def format_json(result: ScanResult) -> str:
    payload: dict[str, Any] = {
        "version": __version__,
        "root": str(result.root),
        "files_scanned": len(result.files),
        "total_instruction_tokens": result.total_tokens,
        "summary": result.count_by_severity(),
        "stats": [
            {
                "file": s.file,
                "kind": s.kind,
                "agent_family": s.agent_family,
                "bytes": s.bytes_size,
                "lines": s.lines,
                "words": s.words,
                "estimated_tokens": s.estimated_tokens,
            }
            for s in result.stats
        ],
        "findings": [f.to_dict() for f in result.findings],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def format_sarif(result: ScanResult) -> str:
    """Format scan results as SARIF 2.1.0 for GitHub Code Scanning."""
    used_rule_ids = sorted({f.rule_id for f in result.findings})
    sarif_rules = []
    for rid in used_rule_ids:
        meta = RULES.get(rid)
        if meta:
            sarif_rules.append(
                {
                    "id": meta.rule_id,
                    "name": meta.name,
                    "shortDescription": {"text": meta.summary},
                    "fullDescription": {"text": meta.help_text},
                    "defaultConfiguration": {"level": meta.default_severity.sarif_level},
                    "properties": {"tags": ["ai-agents", meta.category]},
                }
            )

    sarif_results = []
    for f in result.findings:
        location: dict[str, Any] = {
            "physicalLocation": {
                "artifactLocation": {"uri": f.file},
            }
        }
        if f.line is not None:
            region: dict[str, Any] = {"startLine": f.line}
            if f.column is not None:
                region["startColumn"] = f.column
            location["physicalLocation"]["region"] = region

        msg_text = f.message
        if f.hint:
            msg_text = f"{msg_text} {f.hint}"

        sarif_results.append(
            {
                "ruleId": f.rule_id,
                "level": f.severity.sarif_level,
                "message": {"text": msg_text},
                "locations": [location],
            }
        )

    sarif_doc = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "agentlint",
                        "version": __version__,
                        "informationUri": "https://github.com/srawong1960-cloud/agentlint",
                        "rules": sarif_rules,
                    }
                },
                "results": sarif_results,
            }
        ],
    }
    return json.dumps(sarif_doc, indent=2, ensure_ascii=False)


def format_markdown(result: ScanResult) -> str:
    counts = result.count_by_severity()
    lines = [
        f"## agentlint report (v{__version__})",
        "",
        (
            f"- **Files scanned:** {len(result.files)}\n"
            f"- **Estimated instruction tokens:** ~{result.total_tokens:,}\n"
            f"- **Findings:** {counts['error']} error(s), {counts['warning']} warning(s), {counts['info']} info"
        ),
        "",
    ]
    if not result.findings:
        lines.append("All checks passed.")
        return "\n".join(lines)

    lines.append("| Severity | Rule | Location | Message |")
    lines.append("| --- | --- | --- | --- |")
    for f in result.findings:
        loc = f"`{f.file}:{f.line}`" if f.line else f"`{f.file}`"
        msg = f.message.replace("|", "\\|")
        lines.append(f"| **{f.severity.value.upper()}** | `{f.rule_id}` | {loc} | {msg} |")
    return "\n".join(lines)


def format_github(result: ScanResult) -> str:
    """Format findings as GitHub Actions workflow annotations."""
    lines: list[str] = []
    for f in result.findings:
        cmd = {
            Severity.ERROR: "error",
            Severity.WARNING: "warning",
            Severity.INFO: "notice",
        }[f.severity]
        params = [f"file={f.file}"]
        if f.line is not None:
            params.append(f"line={f.line}")
        if f.column is not None:
            params.append(f"col={f.column}")
        params.append(f"title={f.rule_id}")
        param_str = ",".join(params)
        lines.append(f"::{cmd} {param_str}::{f.message}")

    counts = result.count_by_severity()
    lines.append(
        f"agentlint: scanned {len(result.files)} file(s), "
        f"{counts['error']} error(s), {counts['warning']} warning(s), {counts['info']} info."
    )
    return "\n".join(lines)
