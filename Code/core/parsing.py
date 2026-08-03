"""Parsing model output.

Model output is untrusted input (Design Principle 7): parse defensively, but
reject rather than guess.
"""

from __future__ import annotations

import re

from .errors import ModelOutputError


def extract_fenced_block(response_text: str, language: str) -> str:
    """Return the contents of the first ```<language> block in the response."""
    pattern = rf"```{re.escape(language)}\s*\n(.*?)\n```"
    match = re.search(pattern, response_text, re.DOTALL | re.IGNORECASE)
    if not match:
        raise ModelOutputError(
            f"Response contained no ```{language} block. "
            f"First 200 chars: {response_text[:200]!r}"
        )
    return match.group(1).strip()


def extract_html(response_text: str) -> str:
    """Return a clean HTML document from a response.

    The prompts forbid code fences and preambles, but models occasionally emit
    them anyway, so both are stripped here.
    """
    text = response_text.strip()

    # A fenced block may be preceded by prose, so this is a search, not a match:
    # anchoring at the start left the closing ``` in the output.
    fence = re.search(r"```(?:html)?\s*\n(.*?)\n?```", text, re.DOTALL | re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()

    start = text.lower().find("<!doctype html")
    if start == -1:
        start = text.lower().find("<html")
    if start > 0:
        text = text[start:]

    # Trailing prose after the document ("Let me know if…") is dropped too.
    end = text.lower().rfind("</html>")
    if end != -1:
        text = text[: end + len("</html>")]

    text = text.strip()
    if not _looks_like_html(text):
        raise ModelOutputError(
            "Response did not contain an HTML document. "
            f"First 200 chars: {response_text[:200]!r}"
        )
    if "</html>" not in text.lower():
        raise ModelOutputError(
            "HTML document has no closing </html> tag — the response is "
            "incomplete. Raise max_tokens or simplify the input."
        )
    return text


def _looks_like_html(text: str) -> bool:
    lowered = text.lower()
    return lowered.startswith("<!doctype html") or "<html" in lowered
