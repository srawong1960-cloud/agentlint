"""Frontmatter validator for Agent Skills (SKILL.md) and Cursor rules (.mdc)."""

from __future__ import annotations

import re

from agentlint.models import DiscoveredFile, FileKind, FileStats, Finding, ScanConfig, Severity

_SKILL_NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
_KEY_VAL_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")


def parse_yaml_frontmatter(text: str) -> tuple[dict[str, str] | None, int | None]:
    """Minimal zero-dependency YAML frontmatter parser for Markdown files.

    Returns (fields_dict, closing_line_number) or (None, None) if missing/invalid.
    Must start on line 1 with `---` per Agent Skills & Cursor specs.
    """
    # Allow optional leading UTF-8 BOM
    clean = text[1:] if text.startswith("\ufeff") else text
    lines = clean.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, None

    closing_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            closing_idx = idx
            break

    if closing_idx is None:
        return None, None

    fields: dict[str, str] = {}
    current_key: str | None = None
    multiline_buf: list[str] = []

    def _flush_multiline() -> None:
        nonlocal current_key, multiline_buf
        if current_key is not None and multiline_buf:
            fields[current_key] = " ".join(s.strip() for s in multiline_buf if s.strip())
        current_key = None
        multiline_buf = []

    for line in lines[1:closing_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if line[0] in (" ", "\t") and current_key is not None:
            multiline_buf.append(stripped)
            continue

        _flush_multiline()
        m = _KEY_VAL_RE.match(line)
        if m:
            key = m.group(1).strip()
            raw_val = m.group(2).strip()
            if raw_val in {">", "|", ">-", "|-"}:
                current_key = key
                multiline_buf = []
                fields[key] = ""
            else:
                fields[key] = _unquote(raw_val)

    _flush_multiline()
    return fields, closing_idx + 1


def _unquote(val: str) -> str:
    if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
        return val[1:-1]
    return val


def analyze_frontmatter(
    df: DiscoveredFile,
    text: str,
    stats: FileStats,
    config: ScanConfig,
) -> list[Finding]:
    """Validate SKILL.md (SKL001-SKL004) and Cursor .mdc (CUR001-CUR002) frontmatter."""
    if df.kind == FileKind.SKILL:
        return _analyze_skill(df, text)
    if df.kind == FileKind.CURSOR_RULE:
        return _analyze_cursor_mdc(df, text, stats, config)
    return []


def _analyze_skill(df: DiscoveredFile, text: str) -> list[Finding]:
    findings: list[Finding] = []
    fields, _ = parse_yaml_frontmatter(text)

    if fields is None:
        findings.append(
            Finding(
                rule_id="SKL001",
                severity=Severity.ERROR,
                file=df.rel_path,
                line=1,
                message="SKILL.md is missing valid YAML frontmatter starting with `---` on line 1.",
                hint="Add YAML frontmatter with `name` and `description` at the very top of SKILL.md.",
            )
        )
        return findings

    name = fields.get("name", "").strip()
    description = fields.get("description", "").strip()

    missing: list[str] = []
    if not name:
        missing.append("name")
    if not description:
        missing.append("description")

    if missing:
        findings.append(
            Finding(
                rule_id="SKL002",
                severity=Severity.ERROR,
                file=df.rel_path,
                line=1,
                message=f"SKILL.md frontmatter is missing required field(s): {', '.join(missing)}.",
                hint="Per agentskills.io, both `name` and `description` are required.",
            )
        )

    if name:
        if len(name) > 64 or "--" in name or not _SKILL_NAME_RE.match(name):
            findings.append(
                Finding(
                    rule_id="SKL003",
                    severity=Severity.WARNING,
                    file=df.rel_path,
                    line=1,
                    message=(
                        f"SKILL.md name `{name}` violates agentskills.io format "
                        "(1-64 chars, lowercase a-z, 0-9, single hyphens)."
                    ),
                    hint="Use lowercase kebab-case matching the parent directory name.",
                )
            )
        else:
            parent_dir = df.path.parent.name
            # Check parent dir match when SKILL.md lives inside a subdirectory (not repo root)
            if "/" in df.rel_path and parent_dir and parent_dir != name:
                findings.append(
                    Finding(
                        rule_id="SKL003",
                        severity=Severity.WARNING,
                        file=df.rel_path,
                        line=1,
                        message=(
                            f"SKILL.md name `{name}` does not match parent directory `{parent_dir}`."
                        ),
                        hint=f"Rename the folder to `{name}` or update `name: {parent_dir}` in frontmatter.",
                    )
                )

    if description and len(description) > 1024:
        findings.append(
            Finding(
                rule_id="SKL004",
                severity=Severity.WARNING,
                file=df.rel_path,
                line=1,
                message=(
                    f"SKILL.md description is {len(description)} characters "
                    "(agentskills.io maximum is 1,024)."
                ),
                hint="Shorten the frontmatter description to <= 1,024 characters.",
            )
        )

    return findings


def _analyze_cursor_mdc(
    df: DiscoveredFile,
    text: str,
    stats: FileStats,
    config: ScanConfig,
) -> list[Finding]:
    findings: list[Finding] = []
    fields, _ = parse_yaml_frontmatter(text)

    if fields is None:
        findings.append(
            Finding(
                rule_id="CUR001",
                severity=Severity.WARNING,
                file=df.rel_path,
                line=1,
                message="Cursor `.mdc` rule is missing YAML frontmatter (`description`, `globs`, or `alwaysApply`).",
                hint="Add a `---` YAML header at line 1 so Cursor knows when to apply this rule.",
            )
        )
        return findings

    always_apply = fields.get("alwaysApply", "").strip().lower() == "true"
    if always_apply and stats.estimated_tokens > config.max_always_apply_rule_tokens:
        findings.append(
            Finding(
                rule_id="CUR002",
                severity=Severity.INFO,
                file=df.rel_path,
                line=1,
                message=(
                    f"Cursor rule uses `alwaysApply: true` with ~{stats.estimated_tokens:,} tokens "
                    f"(recommended max: {config.max_always_apply_rule_tokens:,})."
                ),
                hint="Scope this rule using `globs` or `description` to avoid loading it on every chat.",
            )
        )

    return findings
