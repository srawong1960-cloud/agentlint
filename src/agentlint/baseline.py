"""Incremental CI baseline support for agentlint."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from agentlint.models import Finding, ScanResult

DEFAULT_BASELINE_FILENAME = ".agentlint-baseline.json"
_BASELINE_VERSION = 1


def finding_fingerprint(finding: Finding) -> str:
    """Compute a stable, line-number-independent hash for a Finding."""
    payload = f"{finding.rule_id}\0{finding.file}\0{finding.message}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:16]


def write_baseline(result: ScanResult, path: Path) -> int:
    """Serialize current findings to a deterministic baseline JSON file."""
    entries_by_fp: dict[str, dict[str, str]] = {}
    for finding in result.findings:
        fp = finding_fingerprint(finding)
        entries_by_fp[fp] = {
            "fingerprint": fp,
            "rule_id": finding.rule_id,
            "file": finding.file,
            "severity": finding.severity.value,
            "message": finding.message,
        }

    entries = sorted(
        entries_by_fp.values(),
        key=lambda e: (e["rule_id"], e["file"], e["fingerprint"]),
    )
    payload = {
        "version": _BASELINE_VERSION,
        "tool": "agentlint",
        "entries": entries,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return len(entries)


def load_baseline(path: Path) -> set[str]:
    """Load and validate baseline fingerprints from a JSON file."""
    if not path.exists():
        raise FileNotFoundError(f"Baseline file not found: {path}")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid baseline JSON in {path}: {exc}") from exc

    if not isinstance(data, dict) or data.get("version") != _BASELINE_VERSION:
        raise ValueError(
            f"Unsupported baseline schema in {path}: expected object with version == {_BASELINE_VERSION}."
        )

    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError(f"Invalid baseline schema in {path}: `entries` must be a list.")

    fingerprints: set[str] = set()
    for item in entries:
        if not isinstance(item, dict) or not isinstance(item.get("fingerprint"), str):
            raise ValueError(
                f"Invalid baseline entry in {path}: each entry must contain a string `fingerprint`."
            )
        fingerprints.add(item["fingerprint"])
    return fingerprints


def filter_with_baseline(
    result: ScanResult,
    baseline_fingerprints: set[str],
) -> tuple[ScanResult, int]:
    """Filter out baselined findings, returning (filtered_result, suppressed_count)."""
    kept: list[Finding] = []
    suppressed = 0
    for finding in result.findings:
        if finding_fingerprint(finding) in baseline_fingerprints:
            suppressed += 1
        else:
            kept.append(finding)

    filtered = ScanResult(
        root=result.root,
        files=result.files,
        stats=result.stats,
        findings=kept,
    )
    return filtered, suppressed
