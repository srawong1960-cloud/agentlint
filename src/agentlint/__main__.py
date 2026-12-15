"""Allow running via `python -m agentlint`."""

from agentlint.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
