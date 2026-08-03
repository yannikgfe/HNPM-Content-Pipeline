"""HTTP API over the agents.

    uv run python -m Code.api            # http://127.0.0.1:8000, docs at /docs

A layer on top of `Code.core`, not beside it: every request ends in the same
`base.invoke` the CLI uses. See ARCHITECTURE.md §6a.
"""

from .app import app, create_app

__all__ = ["app", "create_app"]
