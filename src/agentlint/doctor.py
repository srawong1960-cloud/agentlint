"""Vibe Readiness Doctor: 0-100 health scorecard and prioritized remediation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agentlint import __version__
from agentlint.engine import scan_path
from agentlint.models import FileKind, ScanConfig, ScanResult

_ROOT_INSTRUCTION_NAMES = {
    "AGENTS.md",
    "AGENTS.override.md",
    "CLAUDE.md",
    "CLAUDE.local.md",
    "GEMINI.md",
    ".cursorrules",
}

_SEC_CRITICAL = {
    "SEC001",
    "SEC002",
    "SEC003",
    "PRM001",
    "PRM002",
    "PRM003",
    "PRM004",
    "MCP002",
    "VIB001",
}
_SEC_WARN = {"SEC004", "SEC005", "SEC006", "MCP003", "MCP005", "VIB002"}

_ANSI = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "yellow": "\033[33m",
    "green": "\033[32m",
    "cyan": "\033[36m",
}


@dataclass
class PillarScore:
    name: str
    score: int
    max_score: int
    notes: list[str] = field(default_factory=list)


@dataclass
class DoctorReport:
    root: Path
    score: int
    grade: str
    pillars: list[PillarScore]
    recommendations: list[str]
    scan_result: ScanResult


def _grade_for_score(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def _has_agentlint_ci_or_hook(repo_root: Path) -> tuple[bool, bool, bool]:
    """Return (has_git_dir, has_gitignore, has_agentlint_hook_or_ci)."""
    has_git = (repo_root / ".git").exists()
    has_gitignore = (repo_root / ".gitignore").is_file()

    hook = repo_root / ".git" / "hooks" / "pre-commit"
    if hook.is_file():
        try:
            if "agentlint" in hook.read_text(encoding="utf-8", errors="replace"):
                return has_git, has_gitignore, True
        except OSError:
            pass

    pre_commit_cfg = repo_root / ".pre-commit-config.yaml"
    if pre_commit_cfg.is_file():
        try:
            if "agentlint" in pre_commit_cfg.read_text(encoding="utf-8", errors="replace"):
                return has_git, has_gitignore, True
        except OSError:
            pass

    workflows_dir = repo_root / ".github" / "workflows"
    if workflows_dir.is_dir():
        for wf in sorted(workflows_dir.iterdir()):
            if wf.is_file() and wf.suffix.lower() in {".yml", ".yaml"}:
                try:
                    if "agentlint" in wf.read_text(encoding="utf-8", errors="replace"):
                        return has_git, has_gitignore, True
                except OSError:
                    pass

    return has_git, has_gitignore, False


def run_doctor(
    target: Path,
    config: ScanConfig | None = None,
    config_path: Path | None = None,
) -> DoctorReport:
    """Compute a 4-pillar Vibe Readiness score (0-100) for a repository."""
    result = scan_path(target, config=config, config_path=config_path)
    repo_root = result.root

    rule_counts: dict[str, int] = {}
    for f in result.findings:
        rule_counts[f.rule_id] = rule_counts.get(f.rule_id, 0) + 1

    # 1. Security & Secret Shield (40 pts)
    sec_score = 40
    sec_notes: list[str] = []
    for f in result.findings:
        if f.rule_id in _SEC_CRITICAL:
            sec_score -= 20
            sec_notes.append(f"{f.rule_id} in {f.file}")
        elif f.rule_id in _SEC_WARN:
            sec_score -= 8
            sec_notes.append(f"{f.rule_id} in {f.file}")
    sec_score = max(0, sec_score)

    # 2. Context Hygiene & Anti-Rot (25 pts)
    ctx_score = 25
    ctx_notes: list[str] = []
    has_root_instruction = any(
        df.kind == FileKind.INSTRUCTION
        and "/" not in df.rel_path
        and df.path.name in _ROOT_INSTRUCTION_NAMES
        for df in result.files
    )
    if not has_root_instruction:
        ctx_score -= 15
        ctx_notes.append("No root AGENTS.md / CLAUDE.md / .cursorrules found")
    for f in result.findings:
        if f.rule_id == "TOK002":
            ctx_score -= 15
            ctx_notes.append(f"TOK002 in {f.file}")
        elif f.rule_id in {"TOK001", "TOK004", "REF001", "VIB003"}:
            ctx_score -= 8
            ctx_notes.append(f"{f.rule_id} in {f.file}")
        elif f.rule_id == "TOK003":
            ctx_score -= 5
            ctx_notes.append(f"TOK003 in {f.file}")
    ctx_score = max(0, ctx_score)

    # 3. Agent & Skill Config Integrity (20 pts)
    cfg_score = 20
    cfg_notes: list[str] = []
    for f in result.findings:
        if f.rule_id in {"MCP001", "MCP004", "SKL001", "SKL002"}:
            cfg_score -= 10
            cfg_notes.append(f"{f.rule_id} in {f.file}")
        elif f.rule_id in {"SKL003", "SKL004", "CUR001", "DRF002"}:
            cfg_score -= 5
            cfg_notes.append(f"{f.rule_id} in {f.file}")
        elif f.rule_id in {"CUR002", "DRF001"}:
            cfg_score -= 2
            cfg_notes.append(f"{f.rule_id} in {f.file}")
    cfg_score = max(0, cfg_score)

    # 4. Git & CI Safety Net (15 pts)
    has_git, has_gitignore, has_shield = _has_agentlint_ci_or_hook(repo_root)
    git_notes: list[str] = []
    if has_shield:
        git_score = 15
    elif has_gitignore:
        git_score = 8
        git_notes.append("No local pre-commit hook or CI agentlint gate")
    elif has_git:
        git_score = 0
        git_notes.append("Git repo lacks .gitignore and pre-commit shield")
    else:
        git_score = 10
        git_notes.append("Not a Git repository yet (baseline 10/15)")

    pillars = [
        PillarScore("Security & Secret Shield", sec_score, 40, sec_notes[:3]),
        PillarScore("Context Hygiene & Anti-Rot", ctx_score, 25, ctx_notes[:3]),
        PillarScore("Agent & Skill Config Integrity", cfg_score, 20, cfg_notes[:3]),
        PillarScore("Git & CI Safety Net", git_score, 15, git_notes[:3]),
    ]

    total = sum(p.score for p in pillars)
    grade = _grade_for_score(total)

    recs = _build_recommendations(
        rule_counts=rule_counts,
        has_root_instruction=has_root_instruction,
        has_git=has_git,
        has_shield=has_shield,
    )

    return DoctorReport(
        root=repo_root,
        score=total,
        grade=grade,
        pillars=pillars,
        recommendations=recs,
        scan_result=result,
    )


def _build_recommendations(
    rule_counts: dict[str, int],
    has_root_instruction: bool,
    has_git: bool,
    has_shield: bool,
) -> list[str]:
    recs: list[str] = []

    def _add(item: str) -> None:
        if item not in recs and len(recs) < 4:
            recs.append(item)

    if rule_counts.get("SEC001", 0) > 0:
        _add("Run `agentlint fix .` to strip hidden/bidirectional Unicode characters.")
    if rule_counts.get("VIB001", 0) > 0 or rule_counts.get("VIB002", 0) > 0:
        _add("Run `agentlint fix --shield-env` to shield .env/key files from Git & AI indexing.")
    if not has_root_instruction:
        _add("Run `agentlint init --smart` to generate a stack-accurate AGENTS.md and ignore shields.")
    if any(r in rule_counts for r in ("PRM001", "PRM002", "PRM003")):
        _add("Tighten dangerous sandbox/approval overrides in .codex/config.toml or .claude/settings.json.")
    if rule_counts.get("MCP002", 0) > 0 or rule_counts.get("SEC002", 0) > 0:
        _add("Replace hardcoded API keys with `${ENV_VAR}` references and rotate exposed secrets.")
    if rule_counts.get("DRF001", 0) > 0 or rule_counts.get("DRF002", 0) > 0:
        _add("Run `agentlint sync .` to link sibling agent files back to canonical AGENTS.md.")
    if any(r in rule_counts for r in ("REF001", "VIB003")):
        _add("Update stale file paths or package.json scripts in your instruction files.")
    if has_git and not has_shield:
        _add("Run `agentlint shield install` to block unsafe commits before `git push`.")
    elif not has_git and not has_shield:
        _add("Initialize Git (`git init`) and run `agentlint shield install` for pre-commit protection.")

    return recs


def format_badge(report: DoctorReport) -> str:
    color = {
        "A": "brightgreen",
        "B": "green",
        "C": "yellow",
        "D": "orange",
        "F": "red",
    }[report.grade]
    return (
        f"![Vibe Score](https://img.shields.io/badge/"
        f"vibe%20score-{report.score}%2F100%20({report.grade})-{color})"
    )


def _c(text: str, color: str, enabled: bool) -> str:
    if not enabled:
        return text
    return f"{_ANSI[color]}{text}{_ANSI['reset']}"


def _bar(score: int, max_score: int, width: int = 16, ascii_only: bool = False) -> str:
    filled = round((score / max_score) * width) if max_score > 0 else 0
    filled = max(0, min(width, filled))
    fill_ch = "#" if ascii_only else "█"
    empty_ch = "-" if ascii_only else "░"
    return (fill_ch * filled) + (empty_ch * (width - filled))


def format_doctor_report(
    report: DoctorReport,
    fmt: str = "terminal",
    use_color: bool = True,
    ascii_only: bool = False,
) -> str:
    fmt = fmt.lower()
    if fmt == "json":
        payload: dict[str, Any] = {
            "version": __version__,
            "root": str(report.root),
            "score": report.score,
            "grade": report.grade,
            "badge": format_badge(report),
            "files_scanned": len(report.scan_result.files),
            "total_instruction_tokens": report.scan_result.total_tokens,
            "summary": report.scan_result.count_by_severity(),
            "pillars": [
                {
                    "name": p.name,
                    "score": p.score,
                    "max_score": p.max_score,
                    "notes": p.notes,
                }
                for p in report.pillars
            ],
            "recommendations": report.recommendations,
        }
        return json.dumps(payload, indent=2, ensure_ascii=False)

    if fmt == "markdown":
        lines = [
            f"## agentlint Vibe Doctor (v{__version__})",
            "",
            f"**Vibe Readiness Score:** **{report.score}/100 (Grade {report.grade})**",
            "",
            "| Pillar | Score | Notes |",
            "| --- | ---: | --- |",
        ]
        for p in report.pillars:
            notes_str = "; ".join(p.notes) if p.notes else "Clean"
            lines.append(f"| {p.name} | {p.score}/{p.max_score} | {notes_str} |")
        if report.recommendations:
            lines.append("")
            lines.append("### Next Actions")
            for rec in report.recommendations:
                lines.append(f"- {rec}")
        return "\n".join(lines)

    # Terminal scorecard
    grade_color = (
        "green" if report.score >= 80 else ("yellow" if report.score >= 60 else "red")
    )
    h_rule = "-" * 66 if ascii_only else "─" * 66
    tl, tr, bl, br, v = (
        ("+", "+", "+", "+", "|") if ascii_only else ("╭", "╮", "╰", "╯", "│")
    )

    lines = [
        f"{tl}{h_rule}{tr}",
        f"{v}  agentlint v{__version__} - Vibe Readiness Doctor{' ' * 24}{v}",
        f"{v}  Score: {_c(f'{report.score}/100 (Grade {report.grade})', grade_color, use_color)}{' ' * (40 if not use_color else 31)}{v}",
    ]
    # Keep clean borders without ANSI length distortion
    header_plain = f"  agentlint v{__version__} - Vibe Readiness Doctor"
    score_plain = f"  Score: {report.score}/100 (Grade {report.grade})"
    lines = [
        f"{tl}{h_rule}{tr}",
        f"{v}{header_plain:<66}{v}",
        f"{v}  Score: {_c(f'{report.score}/100 (Grade {report.grade})', grade_color, use_color)}{' ' * max(0, 66 - len(score_plain))}{v}",
        f"{bl}{h_rule}{br}",
        "",
    ]

    for p in report.pillars:
        bar = _bar(p.score, p.max_score, ascii_only=ascii_only)
        p_color = (
            "green"
            if p.score == p.max_score
            else ("yellow" if p.score >= p.max_score * 0.6 else "red")
        )
        score_txt = _c(f"{p.score:>2}/{p.max_score:<2}", p_color, use_color)
        lines.append(f"  {p.name:<31} [{bar}]  {score_txt}")
        for note in p.notes:
            lines.append(_c(f"      - {note}", "dim", use_color))

    counts = report.scan_result.count_by_severity()
    lines.append("")
    lines.append(
        f"Scanned {len(report.scan_result.files)} file(s), "
        f"~{report.scan_result.total_tokens:,} instruction tokens "
        f"({counts['error']} error(s), {counts['warning']} warning(s), {counts['info']} info)"
    )

    if report.recommendations:
        lines.append("")
        lines.append(_c("Recommended Next Steps:", "bold", use_color))
        for idx, rec in enumerate(report.recommendations, start=1):
            lines.append(f"  {idx}. {rec}")

    return "\n".join(lines)
