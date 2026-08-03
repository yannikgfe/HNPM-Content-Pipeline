"""`python -m Code.api` — run the API with uvicorn."""

from __future__ import annotations

import argparse
import os

import uvicorn

from Code.core.cli import configure_logging


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="Code.api", description="Serve the content-pipeline agents over HTTP."
    )
    parser.add_argument("--host", default=os.environ.get("HNPM_API_HOST", "127.0.0.1"))
    parser.add_argument(
        "--port", type=int, default=int(os.environ.get("HNPM_API_PORT", "8000"))
    )
    parser.add_argument(
        "--reload", action="store_true", help="Reload on code changes (development)."
    )
    args = parser.parse_args(argv)

    configure_logging()
    uvicorn.run(
        "Code.api.app:app", host=args.host, port=args.port, reload=args.reload
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
