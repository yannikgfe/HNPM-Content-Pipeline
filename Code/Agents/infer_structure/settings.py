"""Settings for the infer-structure agent — only what differs from core defaults."""

from __future__ import annotations

from pathlib import Path

from Code.core.settings import ModelSpec

# Temperature 0.3: structure inference needs judgment, but the output must obey
# a fixed schema. Above image_to_html's reconstruction setting, well below
# anything creative.
MODEL = ModelSpec(max_tokens=16_000, temperature=0.3)

SUPPORTED_FORMATS = (".md", ".markdown", ".txt")
MAX_CONTENT_BYTES = 1 * 1024 * 1024

# Server-side web search: the prompt asks for researched structure with sources.
WEB_SEARCH_ENABLED = True
WEB_SEARCH_MAX_USES = 5

RESEARCH_NOTE_NAME = "structure_research.md"
BLUEPRINT_NAME = "structure.json"

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
