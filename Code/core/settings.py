"""Process-wide settings, read from the environment.

Design Principle 10: paths and secrets come from the environment, never from
the repository layout. Nothing here walks up from `__file__`.

Local development: `INPUT_DIR`/`OUTPUT_DIR` fall back to `Input`/`Output`
relative to the *current working directory* — a runtime property, not a repo
assumption. In the container both are set explicitly to `/input` and `/output`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

from .errors import ConfigError

# Loads a local .env if one exists; a no-op in the container, where the
# environment is populated by the runtime. Never overrides real env vars.
load_dotenv(override=False)


# --- Model defaults -------------------------------------------------------
# Agents override per-field via their own `settings.py`. Bumping the family
# for the whole pipeline is a one-line change here.
DEFAULT_MODEL = os.environ.get("HNPM_MODEL", "claude-opus-4-8")
DEFAULT_MAX_TOKENS = 16_000
DEFAULT_TEMPERATURE = 0.2

# The SDK retries transient failures (429, 5xx, connection errors) itself.
API_MAX_RETRIES = int(os.environ.get("ANTHROPIC_MAX_RETRIES", "3"))
API_TIMEOUT_SECONDS = float(os.environ.get("ANTHROPIC_TIMEOUT_SECONDS", "600"))

# Write a run.json next to every output artifact (model, tokens, prompt hash).
WRITE_PROVENANCE = os.environ.get("HNPM_PROVENANCE", "1") not in ("0", "false", "")


# --- Embeddings -----------------------------------------------------------
# Used for semantic deduplication, which runs locally and without an API call.
# Multilingual: the source material is German.
DEFAULT_EMBEDDING_MODEL = os.environ.get(
    "HNPM_EMBEDDING_MODEL", "paraphrase-multilingual-mpnet-base-v2"
)

# Where the model weights live. Set explicitly in the container, where they are
# baked in at build time — downloading a gigabyte at runtime is not an option.
MODEL_CACHE_DIR = os.environ.get("HNPM_MODEL_CACHE_DIR") or None


@dataclass(frozen=True)
class ModelSpec:
    """Everything the model call needs besides the messages themselves."""

    model: str = DEFAULT_MODEL
    max_tokens: int = DEFAULT_MAX_TOKENS
    temperature: float = DEFAULT_TEMPERATURE


# --- Secrets --------------------------------------------------------------

def api_key() -> str | None:
    """Read the API key at call time, so a late `.env` load still works."""
    return os.environ.get("ANTHROPIC_API_KEY")


def require_api_key() -> str:
    key = api_key()
    if not key:
        raise ConfigError(
            "ANTHROPIC_API_KEY is not set. Export it or put it in a .env file."
        )
    return key


# --- Paths ----------------------------------------------------------------

def input_dir() -> Path:
    return Path(os.environ.get("INPUT_DIR") or Path.cwd() / "Input")


def output_dir() -> Path:
    return Path(os.environ.get("OUTPUT_DIR") or Path.cwd() / "Output")
