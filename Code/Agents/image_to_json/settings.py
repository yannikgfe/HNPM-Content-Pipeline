"""Settings for the image-to-json agent — only what differs from core defaults."""

from __future__ import annotations

from pathlib import Path

from Code.core.settings import ModelSpec

# Opus for the vision work: reading a design's hierarchy well enough to segment
# it into sections is the hard part of this task. Temperature 0.2 — extraction,
# not interpretation; the same design should segment the same way twice.
MODEL = ModelSpec(max_tokens=16_000, temperature=0.2)

SUPPORTED_FORMATS = (".png", ".jpg", ".jpeg", ".webp", ".gif")
MAX_IMAGE_BYTES = 5 * 1024 * 1024

BLUEPRINT_NAME = "structure.json"

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
