"""MCP and Codex config validator (MCP001-MCP005)."""

from __future__ import annotations

import json
import re
import tomllib
from typing import Any

from agentlint.models import DiscoveredFile, FileKind, Finding, Severity

_SENSITIVE_ENV_KEY_RE = re.compile(
    r"(?:API_KEY|SECRET|TOKEN|PASSWORD|PASSWD|AUTH|PRIVATE_KEY|CREDENTIAL)", re.I
)
_ENV_REF_RE = re.compile(r"^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?$|^env:[A-Za-z_][A-Za-z0-9_]*$")
_PLACEHOLDER_RE = re.compile(
    r"^(?:your[_-]|changeme|replace[_-]|placeholder|xxx+|<.+>|\.\.\.)", re.I
)
_VERSION_PIN_RE = re.compile(r"(?:@[^/]+$)|(?:==|>=|<=|~=|@)\d")


def _extract_http_host(url: str) -> str | None:
    """Return lowercase hostname if url uses the unencrypted http:// scheme."""
    trimmed = url.strip()
    if not trimmed.lower().startswith("http://"):
        return None
    rest = trimmed[7:]
    authority = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if "@" in authority:
        authority = authority.rsplit("@", 1)[-1]
    if authority.startswith("["):
        end_bracket = authority.find("]")
        if end_bracket != -1:
            return authority[1:end_bracket].lower()
    return authority.split(":", 1)[0].lower()


def _extract_servers(data: dict[str, Any]) -> dict[str, Any]:
    """Extract MCP server definitions from standard JSON or Codex TOML schemas."""
    for key in ("mcpServers", "mcp_servers", "servers"):
        section = data.get(key)
        if isinstance(section, dict):
            return section
    return {}


def _is_unpinned_remote_pkg(command: str, args: list[Any]) -> str | None:
    cmd_base = command.strip().lower().rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    str_args = [str(a) for a in args]

    if cmd_base in {"npx", "npx.cmd", "bunx", "pnpx"}:
        # Find the first positional package argument (skip flags like -y, --yes, -p)
        skip_next = False
        for arg in str_args:
            if skip_next:
                skip_next = False
                continue
            if arg in {"-p", "--package", "-c", "--call"}:
                skip_next = True
                continue
            if arg.startswith("-"):
                continue
            # Scoped package @scope/pkg@1.2.3 vs @scope/pkg
            if arg.startswith("@"):
                parts = arg.split("/")
                if len(parts) == 2 and "@" not in parts[1]:
                    return arg
            elif "@" not in arg:
                return arg
            return None

    if cmd_base in {"uvx", "pipx"}:
        for arg in str_args:
            if arg.startswith("-") or arg == "run":
                continue
            if not _VERSION_PIN_RE.search(arg):
                return arg
            return None

    return None


def analyze_mcp_config(df: DiscoveredFile, text: str) -> list[Finding]:
    """Validate MCP JSON or Codex TOML configuration files (MCP001-MCP005)."""
    if df.kind not in {FileKind.MCP_CONFIG, FileKind.CODEX_CONFIG}:
        return []

    findings: list[Finding] = []
    data: dict[str, Any]

    if df.kind == FileKind.MCP_CONFIG or df.path.suffix.lower() == ".json":
        try:
            parsed = json.loads(text)
            if not isinstance(parsed, dict):
                raise ValueError("Top-level JSON value must be an object.")
            data = parsed
        except (json.JSONDecodeError, ValueError) as exc:
            lineno = getattr(exc, "lineno", None)
            col = getattr(exc, "colno", None)
            findings.append(
                Finding(
                    rule_id="MCP001",
                    severity=Severity.ERROR,
                    file=df.rel_path,
                    line=lineno,
                    column=col,
                    message=f"Invalid JSON syntax in MCP config: {exc}",
                    hint="Fix the JSON formatting so MCP clients can parse the configuration.",
                )
            )
            return findings
    else:
        try:
            parsed = tomllib.loads(text)
            data = parsed if isinstance(parsed, dict) else {}
        except tomllib.TOMLDecodeError as exc:
            findings.append(
                Finding(
                    rule_id="MCP001",
                    severity=Severity.ERROR,
                    file=df.rel_path,
                    message=f"Invalid TOML syntax in Codex config: {exc}",
                    hint="Fix the TOML syntax in `.codex/config.toml`.",
                )
            )
            return findings

    servers = _extract_servers(data)
    for server_name, server_cfg in servers.items():
        if not isinstance(server_cfg, dict):
            continue

        command = server_cfg.get("command")
        url = server_cfg.get("url") or server_cfg.get("serverUrl")

        # MCP004: Missing both command and url
        if not command and not url:
            findings.append(
                Finding(
                    rule_id="MCP004",
                    severity=Severity.ERROR,
                    file=df.rel_path,
                    message=f"MCP server `{server_name}` is missing both `command` and `url`.",
                    hint="Specify a stdio `command` or a remote `url` for this MCP server.",
                )
            )

        # MCP003: Unpinned remote package execution
        if isinstance(command, str):
            args = server_cfg.get("args", [])
            if isinstance(args, list):
                unpinned = _is_unpinned_remote_pkg(command, args)
                if unpinned:
                    findings.append(
                        Finding(
                            rule_id="MCP003",
                            severity=Severity.WARNING,
                            file=df.rel_path,
                            message=(
                                f"MCP server `{server_name}` runs unpinned package "
                                f"`{unpinned}` via `{command}`."
                            ),
                            hint=f"Pin an explicit version (e.g., `{unpinned}@1.0.0`) to prevent supply-chain drift.",
                        )
                    )

        # MCP005: Non-HTTPS remote URL
        if isinstance(url, str):
            host = _extract_http_host(url)
            if host is not None and host not in {
                "localhost",
                "127.0.0.1",
                "::1",
            }:
                findings.append(
                    Finding(
                        rule_id="MCP005",
                        severity=Severity.WARNING,
                        file=df.rel_path,
                        message=(
                            f"MCP server `{server_name}` uses unencrypted HTTP URL `{url}`."
                        ),
                        hint="Switch to `https://` for non-local MCP servers.",
                    )
                )

        # MCP002: Plaintext secret in env block
        env_block = server_cfg.get("env")
        if isinstance(env_block, dict):
            for env_key, env_val in env_block.items():
                if not isinstance(env_val, str) or not env_val.strip():
                    continue
                if not _SENSITIVE_ENV_KEY_RE.search(str(env_key)):
                    continue
                val_stripped = env_val.strip()
                if _ENV_REF_RE.match(val_stripped) or _PLACEHOLDER_RE.match(val_stripped):
                    continue
                if len(val_stripped) >= 8:
                    findings.append(
                        Finding(
                            rule_id="MCP002",
                            severity=Severity.ERROR,
                            file=df.rel_path,
                            message=(
                                f"MCP server `{server_name}` has a plaintext credential "
                                f"in `env.{env_key}`."
                            ),
                            hint=f"Replace the literal value with an env reference (e.g., `${{{env_key}}}`).",
                        )
                    )

    return findings
