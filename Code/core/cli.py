"""One CLI for all agents, plus the error handling every agent CLI shares.

    python -m Code.core.cli list
    python -m Code.core.cli run image_to_html files/hero.png -o Output/hero.html

Each agent also stays runnable on its own (Design Principle 11):

    python -m Code.Agents.image_to_html files/hero.png
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from typing import Callable

from . import registry
from .errors import PipelineError


def configure_logging() -> None:
    """Logs go to stderr so stdout stays parseable (it carries output paths)."""
    logging.basicConfig(
        level=os.environ.get("HNPM_LOG_LEVEL", "INFO").upper(),
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


def execute(action: Callable[[], list[object]]) -> int:
    """Run an agent action, print its output paths, map errors to exit code 1."""
    configure_logging()
    try:
        results = action()
    except PipelineError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    for result in results:
        print(result)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="hnpm",
        description="Run one agent of the HNPM content pipeline.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="List available agents.")

    run_parser = sub.add_parser("run", help="Run an agent.")
    run_parser.add_argument("agent", help="Agent name (see `list`).")
    run_parser.add_argument(
        "args", nargs=argparse.REMAINDER, help="Arguments passed to the agent's CLI."
    )

    parsed = parser.parse_args(argv)

    if parsed.command == "list":
        for name in registry.available():
            print(f"{name:20} {registry.summary(name)}")
        return 0

    try:
        module = registry.load(parsed.agent)
    except PipelineError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return module.main(parsed.args)


if __name__ == "__main__":
    raise SystemExit(main())
