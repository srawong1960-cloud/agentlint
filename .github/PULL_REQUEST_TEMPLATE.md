## Summary

<!-- Briefly describe what this PR changes and why. -->

## Type of Change

- [ ] Bug fix (false positive / false negative / crash)
- [ ] New lint or security rule
- [ ] CLI, reporter, or MCP server enhancement
- [ ] Documentation or CI update

## Checklist

- [ ] Keeps zero external runtime dependencies (Python 3.11+ stdlib only)
- [ ] Registered any new rule in `src/agentlint/rules.py` and documented it in `docs/rules.md`
- [ ] Added unit tests in `tests/` covering both positive and negative cases
- [ ] `python -m unittest discover -s tests -v` passes
- [ ] `agentlint check . --fail-on warning` passes cleanly
