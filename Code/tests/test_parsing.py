import pytest

from Code.core import parsing
from Code.core.errors import ModelOutputError

COMPLETE = "<!doctype html>\n<html><body><h1>Hi</h1></body></html>"


def test_extracts_html_from_a_code_fence_with_a_preamble():
    messy = f"Sure! Here's the reconstruction:\n\n```html\n{COMPLETE}\n```"
    assert parsing.extract_html(messy) == COMPLETE


def test_strips_trailing_prose_after_the_document():
    assert parsing.extract_html(f"{COMPLETE}\n\nLet me know if you need changes!") == COMPLETE


def test_extracts_bare_html():
    assert parsing.extract_html(f"  {COMPLETE}  ") == COMPLETE


def test_rejects_a_response_without_html():
    with pytest.raises(ModelOutputError, match="did not contain an HTML document"):
        parsing.extract_html("I cannot do that.")


def test_rejects_truncated_html():
    """A cut-off document still starts with <!doctype> — the closing tag is the tell."""
    with pytest.raises(ModelOutputError, match="incomplete"):
        parsing.extract_html("<!doctype html>\n<html><body><h1>Hi</h")


def test_extracts_a_fenced_block_by_language():
    response = 'note\n\n```markdown\n# Title\n```\n\n```json\n[1]\n```'
    assert parsing.extract_fenced_block(response, "markdown") == "# Title"
    assert parsing.extract_fenced_block(response, "json") == "[1]"


def test_missing_block_names_the_language():
    with pytest.raises(ModelOutputError, match="no ```json block"):
        parsing.extract_fenced_block("```markdown\nx\n```", "json")
