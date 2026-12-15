"""Local file & directory reference analyzer (REF001) to catch instruction rot."""

from __future__ import annotations

import re
from pathlib import Path

from agentlint.analyzers import fenced_code_lines
from agentlint.models import DiscoveredFile, FileKind, Finding, Severity

# Markdown links: [label](target)
_MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")

# Inline backtick paths containing at least one slash and a plausible file/dir shape
_BACKTICK_PATH_RE = re.compile(
    r"`((?:\./|\.\./)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+/?)`"
)

_URL_PREFIXES = ("http://", "https://", "mailto:", "tel:", "ftp://", "file://", "#")
_URI_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*://")

_KNOWN_NON_PATHS = {
    "text/plain",
    "text/html",
    "text/markdown",
    "application/json",
    "application/xml",
    "application/octet-stream",
    "image/png",
    "image/jpeg",
    "audio/mpeg",
    "video/mp4",
    "utf-8",
    "x-www-form-urlencoded",
}

_COMMON_FILE_EXTENSIONS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs",
    ".json", ".toml", ".yaml", ".yml", ".ini", ".cfg",
    ".md", ".mdx", ".mdc", ".txt", ".rst",
    ".sh", ".bash", ".ps1", ".bat", ".cmd",
    ".go", ".rs", ".java", ".kt", ".rb", ".php", ".c", ".cpp", ".h", ".cs", ".swift",
    ".html", ".css", ".scss", ".sql", ".graphql", ".proto", ".dockerfile",
}


def _should_skip_candidate(candidate: str) -> bool:
    low = candidate.lower()
    if any(low.startswith(prefix) for prefix in _URL_PREFIXES) or _URI_SCHEME_RE.match(low):
        return True
    if low in _KNOWN_NON_PATHS:
        return True
    if any(ch in candidate for ch in ("*", "?", "<", ">", "{", "}", "$", "|", " ")):
        return True
    # Skip scoped npm packages like @types/node or @google/genai
    if candidate.startswith("@"):
        return True
    # Skip version-like or ratio-like tokens (e.g., 2026/01, 1/2, python/3.11)
    if re.fullmatch(r"\d+(?:/\d+)+", candidate):
        return True
    # Skip obvious slash-separated alternatives like "codex/agents", "curl/wget", "input/output"
    parts = [p for p in candidate.strip("/").split("/") if p]
    if len(parts) == 2 and not candidate.endswith("/"):
        ext = Path(parts[-1]).suffix.lower()
        if ext not in _COMMON_FILE_EXTENSIONS and parts[0] not in {
            ".", "..", "src", "tests", "test", "docs", "scripts", "bin", "lib", "app", "pkg", "cmd", ".github", ".cursor", ".codex"
        }:
            return True
    return False


def _path_exists(candidate: str, file_dir: Path, repo_root: Path) -> bool:
    clean = candidate.split("#", 1)[0].split("?", 1)[0]
    if not clean:
        return True
    # Check relative to the instruction file's directory AND relative to repo root
    try:
        if (file_dir / clean).exists():
            return True
        if (repo_root / clean).exists():
            return True
    except (OSError, ValueError):
        return False
    return False


def analyze_references(
    df: DiscoveredFile, text: str, repo_root: Path
) -> list[Finding]:
    """Detect broken local file/directory references (REF001)."""
    if df.kind not in {FileKind.INSTRUCTION, FileKind.SKILL, FileKind.CURSOR_RULE}:
        return []

    findings: list[Finding] = []
    lines = text.splitlines()
    code_lines = fenced_code_lines(lines)
    file_dir = df.path.parent
    seen_on_line: set[tuple[int, str]] = set()

    for lineno, line in enumerate(lines, start=1):
        if lineno in code_lines:
            continue

        candidates: list[tuple[str, int]] = []
        for m in _MD_LINK_RE.finditer(line):
            candidates.append((m.group(1), m.start(1) + 1))
        for m in _BACKTICK_PATH_RE.finditer(line):
            candidates.append((m.group(1), m.start(1) + 1))

        for raw_target, col in candidates:
            target = raw_target.strip()
            if _should_skip_candidate(target):
                continue
            key = (lineno, target)
            if key in seen_on_line:
                continue
            seen_on_line.add(key)

            if not _path_exists(target, file_dir, repo_root):
                findings.append(
                    Finding(
                        rule_id="REF001",
                        severity=Severity.WARNING,
                        file=df.rel_path,
                        line=lineno,
                        column=col,
                        message=f"Referenced local path `{target}` does not exist.",
                        hint="Update the path to match the current repository layout or remove the stale reference.",
                    )
                )

    return findings
