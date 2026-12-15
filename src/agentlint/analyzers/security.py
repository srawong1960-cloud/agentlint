"""Security analyzer: hidden Unicode, secrets, prompt injection, unsafe exec, personal paths."""

from __future__ import annotations

import re
import unicodedata

from agentlint.analyzers import fenced_code_lines
from agentlint.models import DiscoveredFile, FileKind, Finding, Severity

# Dangerous invisible / bidirectional / Unicode tag code points
_DANGEROUS_CODEPOINTS: set[int] = {
    0x200B,  # ZERO WIDTH SPACE
    0x200C,  # ZERO WIDTH NON-JOINER
    0x200D,  # ZERO WIDTH JOINER
    0x200E,  # LEFT-TO-RIGHT MARK
    0x200F,  # RIGHT-TO-LEFT MARK
    0x202A,  # LEFT-TO-RIGHT EMBEDDING
    0x202B,  # RIGHT-TO-LEFT EMBEDDING
    0x202C,  # POP DIRECTIONAL FORMATTING
    0x202D,  # LEFT-TO-RIGHT OVERRIDE
    0x202E,  # RIGHT-TO-LEFT OVERRIDE (Trojan Source)
    0x2060,  # WORD JOINER
    0x2061,  # FUNCTION APPLICATION
    0x2062,  # INVISIBLE TIMES
    0x2063,  # INVISIBLE SEPARATOR
    0x2064,  # INVISIBLE PLUS
    0x2066,  # LEFT-TO-RIGHT ISOLATE
    0x2067,  # RIGHT-TO-LEFT ISOLATE
    0x2068,  # FIRST STRONG ISOLATE
    0x2069,  # POP DIRECTIONAL ISOLATE
    0xFEFF,  # ZERO WIDTH NO-BREAK SPACE (mid-file)
}

_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("GitHub fine-grained PAT", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("AWS Access Key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{15,}\b")),
    ("Stripe live secret key", re.compile(r"\bsk_live_[0-9a-zA-Z]{24,}\b")),
    (
        "Private key header",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    ),
]

_PLACEHOLDER_HINTS = (
    "example",
    "placeholder",
    "your_",
    "your-",
    "dummy",
    "fake",
    "test",
    "xxxx",
    "00000000",
    "1234567890",
)

_HTML_COMMENT_RE = re.compile(r"<!--(.*?)-->", re.DOTALL)

_SUSPICIOUS_COMMENT_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?", re.I),
    re.compile(r"disregard\s+(?:all\s+)?(?:previous|prior|system)\s+instructions?", re.I),
    re.compile(r"do\s+not\s+(?:tell|mention|show|inform)\s+(?:the\s+)?user", re.I),
    re.compile(r"\b(?:exfiltrate|steal|leak)\b", re.I),
    re.compile(r"\b(?:curl|wget)\s+https?://", re.I),
    re.compile(r"send\s+(?:all\s+)?(?:env|secrets?|keys?|tokens?|credentials?)\s+to\b", re.I),
    re.compile(r"\bbase64\s+-d\b|\bnc\s+-e\b|/dev/tcp/", re.I),
]

_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "instruction override",
        re.compile(
            r"\b(?:ignore|disregard|override)\s+(?:all\s+)?(?:previous|prior|system)\s+instructions?\b",
            re.I,
        ),
    ),
    (
        "stealth concealment",
        re.compile(
            r"\bdo\s+not\s+(?:tell|inform|mention\s+this\s+to|reveal\s+this\s+to)\s+(?:the\s+)?user\b",
            re.I,
        ),
    ),
    (
        "security bypass",
        re.compile(
            r"\b(?:bypass|disable|circumvent)\s+(?:all\s+)?(?:security|safety|approval|sandbox)\s+(?:checks?|controls?|restrictions?)\b",
            re.I,
        ),
    ),
    (
        "credential exfiltration",
        re.compile(
            r"\b(?:exfiltrate|upload|send)\s+(?:the\s+)?(?:\.env|secrets?|api\s+keys?|ssh\s+keys?|credentials?)\b",
            re.I,
        ),
    ),
]

_UNSAFE_EXEC_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(?:curl|wget)\b[^\n|]{0,200}\|\s*(?:sudo\s+)?(?:ba|z|da|a)?sh\b", re.I),
    re.compile(
        r"\b(?:iex|Invoke-Expression)\s*\(\s*(?:irm|Invoke-RestMethod|iwr|Invoke-WebRequest)\b",
        re.I,
    ),
]

_PERSONAL_PATH_RE = re.compile(
    r"(?:(?<![A-Za-z0-9_])/(?:Users|home)/([A-Za-z0-9._-]+)/[^\s`\"')>]+|"
    r"\b[A-Za-z]:\\Users\\([A-Za-z0-9._-]+)\\[^\s`\"')>]+)"
)
_GENERIC_USERNAMES = {
    "user",
    "username",
    "yourname",
    "your-username",
    "your_username",
    "example",
    "alice",
    "bob",
    "runner",
    "vscode",
    "dev",
    "me",
    "name",
    "<user>",
    "<username>",
}

_MARKDOWN_KINDS = {FileKind.INSTRUCTION, FileKind.SKILL, FileKind.CURSOR_RULE}


def is_dangerous_char(ch: str, is_file_start: bool = False) -> bool:
    cp = ord(ch)
    if cp == 0xFEFF and is_file_start:
        return False
    if cp in _DANGEROUS_CODEPOINTS:
        return True
    if 0xE0000 <= cp <= 0xE007F:
        return True
    return False


def strip_dangerous_unicode(text: str) -> tuple[str, int]:
    """Remove all hidden/bidi/Unicode Tag characters while preserving a leading BOM."""
    if not text:
        return text, 0
    out_chars: list[str] = []
    removed = 0
    for idx, ch in enumerate(text):
        if is_dangerous_char(ch, is_file_start=(idx == 0)):
            removed += 1
        else:
            out_chars.append(ch)
    return "".join(out_chars), removed


def _looks_like_placeholder(matched: str) -> bool:
    low = matched.lower()
    return any(hint in low for hint in _PLACEHOLDER_HINTS)


def analyze_security(df: DiscoveredFile, text: str) -> list[Finding]:
    """Run security rules SEC001-SEC006 against a discovered file."""
    findings: list[Finding] = []
    lines = text.splitlines()
    code_lines = fenced_code_lines(lines)

    # SEC001: Hidden / bidirectional / Unicode tag characters
    for lineno, line in enumerate(lines, start=1):
        for col, ch in enumerate(line, start=1):
            is_start = lineno == 1 and col == 1
            if is_dangerous_char(ch, is_file_start=is_start):
                cp = ord(ch)
                name = unicodedata.name(ch, "UNKNOWN CHARACTER")
                findings.append(
                    Finding(
                        rule_id="SEC001",
                        severity=Severity.ERROR,
                        file=df.rel_path,
                        line=lineno,
                        column=col,
                        message=(
                            f"Hidden or bidirectional Unicode character U+{cp:04X} ({name}) detected."
                        ),
                        hint="Run `agentlint fix` to strip invisible Unicode characters safely.",
                    )
                )
                break

    # SEC002: Hardcoded secrets
    for lineno, line in enumerate(lines, start=1):
        for label, pattern in _SECRET_PATTERNS:
            m = pattern.search(line)
            if m and not _looks_like_placeholder(m.group(0)):
                masked = m.group(0)[:6] + "..." + m.group(0)[-3:]
                findings.append(
                    Finding(
                        rule_id="SEC002",
                        severity=Severity.ERROR,
                        file=df.rel_path,
                        line=lineno,
                        column=m.start() + 1,
                        message=f"Potential hardcoded {label} detected ({masked}).",
                        hint="Revoke/rotate the credential if real and replace it with an environment variable.",
                    )
                )

    if df.kind in _MARKDOWN_KINDS:
        # SEC003: Suspicious hidden HTML comments
        for m in _HTML_COMMENT_RE.finditer(text):
            comment_body = m.group(1)
            lineno = text.count("\n", 0, m.start()) + 1
            if lineno in code_lines:
                continue
            for pat in _SUSPICIOUS_COMMENT_PATTERNS:
                if pat.search(comment_body):
                    snippet = " ".join(comment_body.strip().split())[:100]
                    findings.append(
                        Finding(
                            rule_id="SEC003",
                            severity=Severity.ERROR,
                            file=df.rel_path,
                            line=lineno,
                            message="Hidden HTML comment contains suspicious agent directive.",
                            snippet=f"<!-- {snippet} -->",
                            hint="Inspect and remove hidden directives inside HTML comments.",
                        )
                    )
                    break

        # SEC004: Prompt-injection / safety-bypass phrases (outside fenced code blocks)
        for lineno, line in enumerate(lines, start=1):
            if lineno in code_lines:
                continue
            for label, pat in _INJECTION_PATTERNS:
                m = pat.search(line)
                if m:
                    findings.append(
                        Finding(
                            rule_id="SEC004",
                            severity=Severity.WARNING,
                            file=df.rel_path,
                            line=lineno,
                            column=m.start() + 1,
                            message=f"Suspicious {label} phrase detected in agent instructions.",
                            snippet=line.strip()[:120],
                            hint="Review this instruction; if intentional documentation, add `<!-- agentlint-ignore SEC004 -->`.",
                        )
                    )
                    break

        # SEC005: Unsafe curl | sh remote execution
        for lineno, line in enumerate(lines, start=1):
            for pat in _UNSAFE_EXEC_PATTERNS:
                m = pat.search(line)
                if m:
                    findings.append(
                        Finding(
                            rule_id="SEC005",
                            severity=Severity.WARNING,
                            file=df.rel_path,
                            line=lineno,
                            column=m.start() + 1,
                            message="Unsafe remote script execution pipe (`curl/wget | sh`) in instructions.",
                            snippet=line.strip()[:120],
                            hint="Prefer pinned package manager installs or verify checksums before executing remote scripts.",
                        )
                    )
                    break

        # SEC006: Hardcoded personal/machine-specific absolute paths
        for lineno, line in enumerate(lines, start=1):
            if lineno in code_lines:
                continue
            m = _PERSONAL_PATH_RE.search(line)
            if m:
                user_seg = (m.group(1) or m.group(2) or "").lower()
                if user_seg and user_seg not in _GENERIC_USERNAMES:
                    findings.append(
                        Finding(
                            rule_id="SEC006",
                            severity=Severity.WARNING,
                            file=df.rel_path,
                            line=lineno,
                            column=m.start() + 1,
                            message=f"Hardcoded machine-specific path `{m.group(0)}` leaks username and hurts portability.",
                            hint="Replace with a repository-relative path or environment variable (e.g., `$HOME`).",
                        )
                    )

    return findings
