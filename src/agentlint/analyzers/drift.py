"""Cross-agent instruction drift analyzer (DRF001-DRF002)."""

from __future__ import annotations

from agentlint.models import DiscoveredFile, FileKind, Finding, Severity

_ROOT_INSTRUCTION_NAMES = {
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".cursorrules",
    ".windsurfrules",
}


def analyze_drift(
    files: list[DiscoveredFile], contents: dict[str, str]
) -> list[Finding]:
    """Detect uncoordinated sibling instruction files in the repository root."""
    root_instructions = [
        df
        for df in files
        if df.kind == FileKind.INSTRUCTION
        and "/" not in df.rel_path
        and df.path.name in _ROOT_INSTRUCTION_NAMES
    ]

    if len(root_instructions) < 2:
        return []

    names = [df.path.name for df in root_instructions]
    findings: list[Finding] = []

    # Check whether any file explicitly references another sibling instruction file
    has_cross_ref = False
    for df in root_instructions:
        text = contents.get(df.rel_path, "")
        for other_name in names:
            if other_name != df.path.name and other_name in text:
                has_cross_ref = True
                break
        if has_cross_ref:
            break

    if not has_cross_ref:
        file_list = ", ".join(names)
        findings.append(
            Finding(
                rule_id="DRF001",
                severity=Severity.INFO,
                file=root_instructions[0].rel_path,
                message=(
                    f"Multiple root agent instruction files found ({file_list}) "
                    "without cross-referencing a shared source of truth."
                ),
                hint="Keep `AGENTS.md` canonical and reference it from `CLAUDE.md` / `.cursorrules` to avoid drift.",
            )
        )

        # DRF002: Check for significant size divergence between unlinked siblings
        sizes = [len(contents.get(df.rel_path, "").strip()) for df in root_instructions]
        non_zero = [s for s in sizes if s > 0]
        if len(non_zero) >= 2:
            ratio = max(non_zero) / max(min(non_zero), 1)
            if ratio >= 2.5 and max(non_zero) - min(non_zero) >= 300:
                findings.append(
                    Finding(
                        rule_id="DRF002",
                        severity=Severity.WARNING,
                        file=root_instructions[0].rel_path,
                        message=(
                            f"Root instruction files ({file_list}) have diverged significantly "
                            f"in size ({min(non_zero)} vs {max(non_zero)} chars) with no shared reference."
                        ),
                        hint="Consolidate shared rules into `AGENTS.md` so Codex, Claude, and Cursor follow the same rules.",
                    )
                )

    return findings
