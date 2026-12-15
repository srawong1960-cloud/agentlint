"""Zero-dependency Model Context Protocol (MCP) stdio server for agentlint.

Allows OpenAI Codex, Claude Code, Cursor, and other MCP clients to invoke
agentlint directly as a native tool over JSON-RPC 2.0 stdio.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, TextIO

from agentlint import __version__
from agentlint.bootstrap import detect_stack, render_smart_agents_md
from agentlint.doctor import format_doctor_report, run_doctor
from agentlint.engine import scan_path
from agentlint.reporters import format_json
from agentlint.rules import RULES

PROTOCOL_VERSION = "2024-11-05"

TOOLS_SPEC: list[dict[str, Any]] = [
    {
        "name": "agentlint_check",
        "description": (
            "Lint and security-audit AI coding agent configs (AGENTS.md, CLAUDE.md, "
            "SKILL.md, .cursor/rules/*.mdc, .codex/config.toml, .claude/settings.json, "
            "mcp.json) in a repository or file."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to repository directory or file to scan (default: '.').",
                    "default": ".",
                },
            },
        },
    },
    {
        "name": "agentlint_stats",
        "description": (
            "Compute token budget, line count, and word count breakdown across all "
            "discovered AI agent instruction files in a workspace."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to repository directory or file to inspect (default: '.').",
                    "default": ".",
                },
            },
        },
    },
    {
        "name": "agentlint_explain_rule",
        "description": "Return detailed explanation and remediation guidance for an agentlint rule ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rule_id": {
                    "type": "string",
                    "description": "Rule identifier such as SEC001, PRM001, SKL002, or MCP003.",
                },
            },
            "required": ["rule_id"],
        },
    },
    {
        "name": "agentlint_doctor",
        "description": (
            "Compute the 0-100 Vibe Readiness score, 4 pillar scores, and prioritized "
            "remediation steps for a repository."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to repository directory to diagnose (default: '.').",
                    "default": ".",
                },
            },
        },
    },
    {
        "name": "agentlint_init_preview",
        "description": (
            "Detect the repository tech stack and preview a tailored AGENTS.md without "
            "writing files to disk."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path to repository directory to inspect (default: '.').",
                    "default": ".",
                },
            },
        },
    },
]


def handle_rpc_request(request: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single JSON-RPC 2.0 request and return a response dict (or None for notifications)."""
    method = request.get("method")
    req_id = request.get("id")
    raw_params = request.get("params")

    # Notifications have no `id` and expect no response
    if method == "notifications/initialized" or req_id is None:
        return None

    if raw_params is None:
        params: dict[str, Any] = {}
    elif isinstance(raw_params, dict):
        params = raw_params
    else:
        return _err(req_id, -32602, "Invalid params: expected an object.")

    if method == "initialize":
        return _ok(
            req_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "agentlint",
                    "version": __version__,
                },
            },
        )

    if method == "ping":
        return _ok(req_id, {})

    if method == "tools/list":
        return _ok(req_id, {"tools": TOOLS_SPEC})

    if method == "tools/call":
        tool_name = params.get("name", "")
        raw_args = params.get("arguments")
        if raw_args is None:
            arguments: dict[str, Any] = {}
        elif isinstance(raw_args, dict):
            arguments = raw_args
        else:
            return _err(req_id, -32602, "Invalid tool arguments: expected an object.")
        return _handle_tool_call(req_id, str(tool_name), arguments)

    return _err(req_id, -32601, f"Method not found: {method}")


def _resolve_target_path(arguments: dict[str, Any]) -> Path:
    raw = arguments.get("path")
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return Path(".")
    return Path(str(raw))


def _handle_tool_call(
    req_id: Any, tool_name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    if tool_name == "agentlint_check":
        try:
            target = _resolve_target_path(arguments)
            if not target.exists():
                return _tool_text(req_id, f"Path not found: {target}", is_error=True)
            result = scan_path(target)
        except (OSError, ValueError) as exc:
            return _tool_text(req_id, f"Invalid path: {exc}", is_error=True)
        return _tool_text(req_id, format_json(result))

    if tool_name == "agentlint_stats":
        try:
            target = _resolve_target_path(arguments)
            if not target.exists():
                return _tool_text(req_id, f"Path not found: {target}", is_error=True)
            result = scan_path(target)
        except (OSError, ValueError) as exc:
            return _tool_text(req_id, f"Invalid path: {exc}", is_error=True)
        payload = {
            "files_scanned": len(result.files),
            "total_instruction_tokens": result.total_tokens,
            "stats": [
                {
                    "file": s.file,
                    "kind": s.kind,
                    "agent_family": s.agent_family,
                    "lines": s.lines,
                    "words": s.words,
                    "estimated_tokens": s.estimated_tokens,
                }
                for s in result.stats
            ],
        }
        return _tool_text(req_id, json.dumps(payload, indent=2, ensure_ascii=False))

    if tool_name == "agentlint_explain_rule":
        rid = str(arguments.get("rule_id") or "").strip().upper()
        rule = RULES.get(rid)
        if rule is None:
            return _tool_text(
                req_id,
                f"Unknown rule ID `{rid}`. Available rules: {', '.join(sorted(RULES))}.",
                is_error=True,
            )
        payload = {
            "rule_id": rule.rule_id,
            "name": rule.name,
            "category": rule.category,
            "default_severity": rule.default_severity.value,
            "summary": rule.summary,
            "help": rule.help_text,
        }
        return _tool_text(req_id, json.dumps(payload, indent=2, ensure_ascii=False))

    if tool_name == "agentlint_doctor":
        try:
            target = _resolve_target_path(arguments)
            if not target.exists():
                return _tool_text(req_id, f"Path not found: {target}", is_error=True)
            report = run_doctor(target)
        except (OSError, ValueError) as exc:
            return _tool_text(req_id, f"Invalid path: {exc}", is_error=True)
        return _tool_text(req_id, format_doctor_report(report, fmt="json"))

    if tool_name == "agentlint_init_preview":
        try:
            target = _resolve_target_path(arguments)
            if not target.exists():
                return _tool_text(req_id, f"Path not found: {target}", is_error=True)
            profile = detect_stack(target)
            rendered = render_smart_agents_md(target, profile)
        except (OSError, ValueError) as exc:
            return _tool_text(req_id, f"Invalid path: {exc}", is_error=True)
        payload = {
            "stack": {
                "languages": profile.languages,
                "frameworks": profile.frameworks,
                "package_manager": profile.package_manager,
                "commands": profile.commands,
                "directories": profile.directories,
            },
            "agents_md": rendered,
        }
        return _tool_text(req_id, json.dumps(payload, indent=2, ensure_ascii=False))

    return _err(req_id, -32602, f"Unknown tool: {tool_name}")


def _tool_text(req_id: Any, text: str, is_error: bool = False) -> dict[str, Any]:
    return _ok(
        req_id,
        {
            "content": [{"type": "text", "text": text}],
            "isError": is_error,
        },
    )


def _ok(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _err(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def run_stdio_server(
    stdin: TextIO | None = None, stdout: TextIO | None = None
) -> int:
    """Run newline-delimited JSON-RPC 2.0 MCP server loop over stdio."""
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout

    for raw_line in in_stream:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = _err(None, -32700, f"Parse error: {exc}")
            out_stream.write(json.dumps(resp, ensure_ascii=False) + "\n")
            out_stream.flush()
            continue

        if not isinstance(req, dict):
            continue

        resp = handle_rpc_request(req)
        if resp is not None:
            out_stream.write(json.dumps(resp, ensure_ascii=False) + "\n")
            out_stream.flush()

    return 0
