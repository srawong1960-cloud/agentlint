"""Configuration loading for agentlint (.agentlint.toml or pyproject.toml)."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from agentlint.models import ScanConfig


def load_config(root: Path, explicit_path: Path | None = None) -> ScanConfig:
    """Load ScanConfig from explicit path, .agentlint.toml, or pyproject.toml."""
    config = ScanConfig()

    raw: dict[str, Any] = {}
    if explicit_path is not None:
        raw = _read_toml_table(explicit_path)
    else:
        agentlint_toml = root / ".agentlint.toml"
        pyproject_toml = root / "pyproject.toml"
        if agentlint_toml.is_file():
            raw = _read_toml_table(agentlint_toml)
        elif pyproject_toml.is_file():
            data = _read_toml_table(pyproject_toml)
            tool_section = data.get("tool", {})
            if isinstance(tool_section, dict) and isinstance(
                tool_section.get("agentlint"), dict
            ):
                raw = tool_section["agentlint"]

    if not raw:
        return config

    if isinstance(raw.get("max_file_tokens_warn"), int):
        config.max_file_tokens_warn = raw["max_file_tokens_warn"]
    if isinstance(raw.get("max_file_tokens_error"), int):
        config.max_file_tokens_error = raw["max_file_tokens_error"]
    if isinstance(raw.get("max_total_tokens_warn"), int):
        config.max_total_tokens_warn = raw["max_total_tokens_warn"]
    if isinstance(raw.get("max_always_apply_rule_tokens"), int):
        config.max_always_apply_rule_tokens = raw["max_always_apply_rule_tokens"]

    disabled = raw.get("disable") or raw.get("disabled_rules")
    if isinstance(disabled, list):
        config.disabled_rules = {str(r).upper() for r in disabled}

    selected = raw.get("select") or raw.get("selected_rules")
    if isinstance(selected, list):
        config.selected_rules = {str(r).upper() for r in selected}

    ignore = raw.get("ignore_paths")
    if isinstance(ignore, list):
        merged = list(config.ignore_paths)
        for item in ignore:
            item_str = str(item)
            if item_str not in merged:
                merged.append(item_str)
        config.ignore_paths = merged

    return config


def _read_toml_table(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as fh:
            data = tomllib.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, tomllib.TOMLDecodeError):
        return {}
