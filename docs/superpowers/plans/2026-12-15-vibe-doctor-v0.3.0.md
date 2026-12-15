# `agentlint` v0.3.0 — Vibe Doctor & Safety Harness Implementation Plan

**Goal:** Upgrade `agentlint` from v0.2.0 to v0.3.0 ("Vibe Doctor & Safety Harness") by adding `VIB001–VIB003` rules, `agentlint doctor` (0–100 Vibe Score), `agentlint init --smart`, `agentlint shield`, `agentlint fix --shield-env`, two new MCP tools, an SVG terminal hero graphic, and a zero-build GitHub Pages landing/docs site.

**Spec:** `docs/superpowers/specs/2026-12-15-vibe-doctor-upgrade-design.md`

## Tasks
1. **Task 1:** Vibe-Coding Hygiene Rules (`VIB001–VIB003`) & Engine Integration (`src/agentlint/analyzers/vibe.py`, `rules.py`, `engine.py`, `__init__.py`).
2. **Task 2:** Vibe Readiness Doctor (`src/agentlint/doctor.py`) with 4-pillar scoring, Terminal/JSON/Markdown output, ASCII fallback, and Shields.io badge generator.
3. **Task 3:** Stack-Aware Smart Bootstrapper (`src/agentlint/bootstrap.py`) & `fix --shield-env` (`src/agentlint/fixer.py`).
4. **Task 4:** One-Command Local Git Shield (`src/agentlint/shield.py`) managing `.git/hooks/pre-commit`.
5. **Task 5:** CLI Subcommands (`doctor`, `shield`, `init --smart`, `fix --shield-env`) in `src/agentlint/cli.py` and MCP tools (`agentlint_doctor`, `agentlint_init_preview`) in `src/agentlint/mcp_server.py`.
6. **Task 6:** Professional OSS visuals (`docs/assets/demo-doctor.svg`), static GitHub Pages landing site (`docs/index.html`, `.github/workflows/pages.yml`), CI gate updates, and v0.3.0 release documentation.
