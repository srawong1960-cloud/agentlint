# Contributing to `agentlint`

Thank you for your interest in contributing to `agentlint`!

## Design Principles

1. **Zero runtime dependencies**: Core `agentlint` uses only the Python 3.11+ standard library so it installs instantly and runs anywhere (`pip`, `uvx`, CI containers).
2. **Low false positives**: Every rule should catch real-world failures (security risks, instruction rot, broken configs, token bloat) without nagging over harmless prose.
3. **Actionable diagnostics**: Every finding must include a rule ID, severity, file path, line number (when applicable), clear explanation, and remediation hint.

## Development Setup

```bash
git clone https://github.com/srawong1960-cloud/agentlint.git
cd agentlint
pip install -e ".[dev]"
python -m unittest discover -s tests -v
```

## Adding a New Rule

1. Register the rule metadata in `src/agentlint/rules.py`.
2. Implement the check in the appropriate analyzer module under `src/agentlint/analyzers/`.
3. Add positive and negative test cases in `tests/`.
4. Run `python -m unittest discover -s tests -v` and `agentlint check .` before opening a PR.
