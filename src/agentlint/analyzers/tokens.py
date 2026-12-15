"""Token-budget and file-size analyzer (TOK001-TOK004)."""

from __future__ import annotations

import math
import re

from agentlint.models import DiscoveredFile, FileKind, FileStats, Finding, ScanConfig, Severity

_WORD_RE = re.compile(r"\S+")


def estimate_tokens(text: str) -> int:
    """Fast, zero-dependency token estimator (BPE-calibrated heuristic).

    Combines character-based (chars / 4) and word-based (words * 1.3) estimates,
    taking the max so CJK/Thai and code-heavy files are not underestimated.
    """
    if not text:
        return 0
    char_est = math.ceil(len(text) / 4)
    words = len(_WORD_RE.findall(text))
    word_est = math.ceil(words * 1.3)
    return max(char_est, word_est)


def compute_stats(df: DiscoveredFile, text: str) -> FileStats:
    return FileStats(
        file=df.rel_path,
        kind=df.kind.value,
        agent_family=df.agent_family,
        bytes_size=len(text.encode("utf-8")),
        lines=len(text.splitlines()),
        words=len(_WORD_RE.findall(text)),
        estimated_tokens=estimate_tokens(text),
    )


def analyze_tokens(
    df: DiscoveredFile, stats: FileStats, config: ScanConfig
) -> list[Finding]:
    """Run per-file token budget checks (TOK001-TOK003)."""
    if df.kind not in {FileKind.INSTRUCTION, FileKind.SKILL, FileKind.CURSOR_RULE}:
        return []

    findings: list[Finding] = []
    tokens = stats.estimated_tokens

    if stats.words < 10:
        findings.append(
            Finding(
                rule_id="TOK003",
                severity=Severity.INFO,
                file=df.rel_path,
                message=f"Instruction file is nearly empty ({stats.words} words).",
                hint="Add concrete project commands/conventions or remove the empty file.",
            )
        )
    elif tokens >= config.max_file_tokens_error:
        findings.append(
            Finding(
                rule_id="TOK002",
                severity=Severity.ERROR,
                file=df.rel_path,
                message=(
                    f"Instruction file is critically large (~{tokens:,} tokens; "
                    f"error threshold is {config.max_file_tokens_error:,})."
                ),
                hint="Split detailed reference material into linked docs or on-demand skills.",
            )
        )
    elif tokens >= config.max_file_tokens_warn:
        findings.append(
            Finding(
                rule_id="TOK001",
                severity=Severity.WARNING,
                file=df.rel_path,
                message=(
                    f"Instruction file exceeds recommended token budget (~{tokens:,} tokens; "
                    f"warning threshold is {config.max_file_tokens_warn:,})."
                ),
                hint="Keep always-loaded agent instructions concise to preserve context window.",
            )
        )

    return findings


def analyze_workspace_tokens(
    all_stats: list[FileStats], config: ScanConfig
) -> list[Finding]:
    """Check combined token budget across all instruction files (TOK004)."""
    instruction_stats = [
        s for s in all_stats if s.kind == FileKind.INSTRUCTION.value
    ]
    if len(instruction_stats) < 2:
        return []

    total = sum(s.estimated_tokens for s in instruction_stats)
    if total >= config.max_total_tokens_warn:
        return [
            Finding(
                rule_id="TOK004",
                severity=Severity.WARNING,
                file=".",
                message=(
                    f"Combined instruction files total ~{total:,} tokens across "
                    f"{len(instruction_stats)} files (threshold: {config.max_total_tokens_warn:,})."
                ),
                hint="Deduplicate overlapping rules across AGENTS.md/CLAUDE.md or move reference docs out of root files.",
            )
        ]
    return []
