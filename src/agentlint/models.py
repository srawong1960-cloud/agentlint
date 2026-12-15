"""Core data models for agentlint."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

    @property
    def rank(self) -> int:
        return {Severity.INFO: 1, Severity.WARNING: 2, Severity.ERROR: 3}[self]

    @property
    def sarif_level(self) -> str:
        return {
            Severity.ERROR: "error",
            Severity.WARNING: "warning",
            Severity.INFO: "note",
        }[self]


class FileKind(str, Enum):
    INSTRUCTION = "instruction"
    SKILL = "skill"
    CURSOR_RULE = "cursor_rule"
    MCP_CONFIG = "mcp_config"
    CODEX_CONFIG = "codex_config"
    CLAUDE_SETTINGS = "claude_settings"


@dataclass(frozen=True)
class Rule:
    rule_id: str
    name: str
    category: str
    default_severity: Severity
    summary: str
    help_text: str


@dataclass(frozen=True)
class DiscoveredFile:
    path: Path
    rel_path: str
    kind: FileKind
    agent_family: str


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: Severity
    file: str
    message: str
    line: int | None = None
    column: int | None = None
    snippet: str | None = None
    hint: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "rule_id": self.rule_id,
            "severity": self.severity.value,
            "file": self.file,
            "message": self.message,
        }
        if self.line is not None:
            data["line"] = self.line
        if self.column is not None:
            data["column"] = self.column
        if self.snippet is not None:
            data["snippet"] = self.snippet
        if self.hint is not None:
            data["hint"] = self.hint
        return data


@dataclass
class FileStats:
    file: str
    kind: str
    agent_family: str
    bytes_size: int
    lines: int
    words: int
    estimated_tokens: int


@dataclass
class ScanConfig:
    max_file_tokens_warn: int = 2500
    max_file_tokens_error: int = 6000
    max_total_tokens_warn: int = 8000
    max_always_apply_rule_tokens: int = 800
    disabled_rules: set[str] = field(default_factory=set)
    selected_rules: set[str] = field(default_factory=set)
    ignore_paths: list[str] = field(
        default_factory=lambda: [
            ".git",
            "node_modules",
            ".venv",
            "venv",
            "__pycache__",
            "dist",
            "build",
            ".next",
            ".nuxt",
            "target",
            ".pytest_cache",
            ".mypy_cache",
            ".ruff_cache",
        ]
    )


@dataclass
class ScanResult:
    root: Path
    files: list[DiscoveredFile] = field(default_factory=list)
    stats: list[FileStats] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)

    @property
    def total_tokens(self) -> int:
        return sum(
            s.estimated_tokens
            for s in self.stats
            if s.kind
            in {
                FileKind.INSTRUCTION.value,
                FileKind.SKILL.value,
                FileKind.CURSOR_RULE.value,
            }
        )

    def count_by_severity(self) -> dict[str, int]:
        counts = {"error": 0, "warning": 0, "info": 0}
        for finding in self.findings:
            counts[finding.severity.value] += 1
        return counts

    def should_fail(self, fail_on: str) -> bool:
        if fail_on == "never":
            return False
        threshold = Severity(fail_on).rank
        return any(f.severity.rank >= threshold for f in self.findings)
