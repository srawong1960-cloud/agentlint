"""agentlint: Zero-dependency linter & security auditor for AI coding agent configs."""

from __future__ import annotations

__version__ = "0.4.0"

from agentlint.baseline import filter_with_baseline, load_baseline, write_baseline
from agentlint.bootstrap import detect_stack
from agentlint.doctor import run_doctor
from agentlint.engine import scan_path
from agentlint.fixer import fix_path, sync_wrappers
from agentlint.models import Finding, ScanConfig, ScanResult, Severity
from agentlint.rules import RULES
from agentlint.shield import install_shield, shield_status, uninstall_shield

__all__ = [
    "RULES",
    "Finding",
    "ScanConfig",
    "ScanResult",
    "Severity",
    "__version__",
    "detect_stack",
    "filter_with_baseline",
    "fix_path",
    "install_shield",
    "load_baseline",
    "run_doctor",
    "scan_path",
    "shield_status",
    "sync_wrappers",
    "uninstall_shield",
    "write_baseline",
]
