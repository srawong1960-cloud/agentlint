"""Shared helpers for agentlint analyzers."""

from __future__ import annotations

import re

_DISABLE_LINE_RE = re.compile(
    r"agentlint-(?:ignore|disable-line)(?:\s+([A-Z0-9,\s]+))?", re.IGNORECASE
)
_DISABLE_FILE_RE = re.compile(
    r"agentlint-disable(?:-file)?\s+([A-Z0-9,\s]+)", re.IGNORECASE
)


def parse_suppressions(text: str) -> tuple[set[str], dict[int, set[str]]]:
    """Return (file_level_disabled_rules, line_number -> disabled_rules).

    An empty set for a line means all rules are suppressed on that line.
    """
    file_disabled: set[str] = set()
    line_disabled: dict[int, set[str]] = {}

    for lineno, line in enumerate(text.splitlines(), start=1):
        m_line = _DISABLE_LINE_RE.search(line)
        if m_line:
            raw_rules = m_line.group(1)
            if raw_rules:
                rules = {
                    tok.strip().upper()
                    for tok in re.split(r"[,\s]+", raw_rules)
                    if re.fullmatch(r"[A-Z]{3}\d{3}", tok.strip().upper())
                }
                line_disabled[lineno] = rules
            else:
                line_disabled[lineno] = set()
            continue

        m_file = _DISABLE_FILE_RE.search(line)
        if m_file:
            raw_rules = m_file.group(1)
            for tok in re.split(r"[,\s]+", raw_rules):
                tok = tok.strip().upper()
                if re.fullmatch(r"[A-Z]{3}\d{3}", tok):
                    file_disabled.add(tok)

    return file_disabled, line_disabled


def fenced_code_lines(lines: list[str]) -> set[int]:
    """Return 1-based line numbers that fall inside fenced Markdown code blocks."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    inside: set[int] = set()

    for idx, line in enumerate(lines, start=1):
        stripped = line.lstrip()
        if not in_fence:
            m = re.match(r"^(`{3,}|~{3,})", stripped)
            if m:
                in_fence = True
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                inside.add(idx)
        else:
            inside.add(idx)
            close_pattern = rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$"
            if re.match(close_pattern, stripped):
                in_fence = False
                fence_char = ""
                fence_len = 0

    return inside
