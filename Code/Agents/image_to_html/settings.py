"""Settings for the image-to-html agent — only what differs from core defaults."""

from __future__ import annotations

from pathlib import Path

from Code.core.settings import ModelSpec

# Opus is the strongest vision model in the family and HTML reconstruction is
# quality-sensitive. Temperature 0.2: faithfulness task, not a creative one.
# 32k output tokens: a full page reconstruction exceeded the previous 16k cap.
MODEL = ModelSpec(max_tokens=32_000, temperature=0.2)

SUPPORTED_FORMATS = (".png", ".jpg", ".jpeg", ".webp", ".gif")
MAX_IMAGE_BYTES = 5 * 1024 * 1024

OUTPUT_SUFFIX = ".html"

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
