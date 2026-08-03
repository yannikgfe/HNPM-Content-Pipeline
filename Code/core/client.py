"""The single place this pipeline talks to the model.

No agent imports `anthropic` directly. Retry policy, timeouts, truncation
detection and token accounting are defined once, here, so changing any of them
is a one-file change rather than a sweep across every agent.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Sequence

from anthropic import Anthropic

from . import settings
from .errors import TruncatedResponseError

log = logging.getLogger("hnpm.client")

WEB_SEARCH_TOOL_TYPE = "web_search_20250305"


@dataclass(frozen=True)
class ModelResponse:
    """A completed model call, reduced to what the agents actually use."""

    text: str
    stop_reason: str | None
    model: str
    input_tokens: int
    output_tokens: int
    finished_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )

    def provenance(self, **extra: Any) -> dict:
        """Metadata to persist next to the artifact this response produced."""
        return {
            "model": self.model,
            "stop_reason": self.stop_reason,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "finished_at": self.finished_at,
            **extra,
        }


def web_search_tool(max_uses: int) -> dict:
    """Server-side web search, executed by Anthropic inside the same turn."""
    return {"type": WEB_SEARCH_TOOL_TYPE, "name": "web_search", "max_uses": max_uses}


def complete(
    spec: settings.ModelSpec,
    *,
    system: str,
    content: str | Sequence[dict],
    tools: Sequence[dict] | None = None,
) -> ModelResponse:
    """Run one single-turn model call and return its text.

    Raises `ConfigError` if the API key is missing and `TruncatedResponseError`
    if the model ran into `max_tokens` — an incomplete artifact must never be
    written as if it were a result.
    """
    client = Anthropic(
        api_key=settings.require_api_key(),
        max_retries=settings.API_MAX_RETRIES,
        timeout=settings.API_TIMEOUT_SECONDS,
    )

    extra: dict = {"tools": list(tools)} if tools else {}
    log.info("calling %s (max_tokens=%s, temp=%s)", spec.model, spec.max_tokens, spec.temperature)

    response = client.messages.create(
        model=spec.model,
        max_tokens=spec.max_tokens,
        temperature=spec.temperature,
        system=system,
        messages=[{"role": "user", "content": content}],
        **extra,
    )

    text = "".join(
        block.text
        for block in response.content
        if getattr(block, "type", None) == "text"
    )

    result = ModelResponse(
        text=text,
        stop_reason=response.stop_reason,
        model=response.model,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )
    log.info(
        "done: stop_reason=%s in=%s out=%s",
        result.stop_reason,
        result.input_tokens,
        result.output_tokens,
    )

    if result.stop_reason == "max_tokens":
        raise TruncatedResponseError(
            f"Model hit max_tokens ({spec.max_tokens}) — the output is "
            f"incomplete and was discarded. Raise max_tokens for this agent "
            f"or reduce the input size."
        )

    return result
