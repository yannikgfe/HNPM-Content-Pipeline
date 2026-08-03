"""Image-to-HTML agent: turns an image into a standalone HTML document.

Public entry point: `run(image_path, output_path=None) -> Path`.

Single-turn by design — the model is strong enough at vision reconstruction
that an agentic loop would add cost without value. See doc.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from Code.core import artifacts, base, client, cli, parsing, prompts

from . import settings

NAME = "image_to_html"
SUMMARY = "Reconstruct a UI design image as a standalone HTML document."
IO = base.IOSpec(
    input_formats=settings.SUPPORTED_FORMATS,
    max_input_bytes=settings.MAX_IMAGE_BYTES,
    output_kind="file",
    outputs=(f"<stem>{settings.OUTPUT_SUFFIX}",),
)


def run(image_path: str | Path, output_path: str | Path | None = None) -> Path:
    """Convert an image to an HTML file. Returns the path to the written HTML."""
    image = artifacts.resolve(image_path)
    artifacts.validate_input(
        image,
        formats=settings.SUPPORTED_FORMATS,
        max_bytes=settings.MAX_IMAGE_BYTES,
        label="Image",
    )

    out_path = (
        artifacts.resolve(output_path)
        if output_path is not None
        else artifacts.default_output_path(image, settings.OUTPUT_SUFFIX)
    )

    system = prompts.load(settings.PROMPTS_DIR / "system.md")
    user = prompts.load(settings.PROMPTS_DIR / "user.md")

    response = client.complete(
        settings.MODEL,
        system=system,
        content=[artifacts.image_block(image), artifacts.text_block(user)],
    )

    html = parsing.extract_html(response.text)
    return artifacts.write_text(
        html,
        out_path,
        provenance=response.provenance(
            agent=NAME,
            source=str(image),
            prompt_fingerprint=prompts.fingerprint(system, user),
        ),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=NAME,
        description="Convert an image (PNG/JPEG/WebP/GIF) into a standalone HTML file.",
    )
    parser.add_argument("image", help="Path to the input image.")
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output .html path (default: $OUTPUT_DIR/<image-stem>.html).",
    )
    args = parser.parse_args(argv)

    return cli.execute(lambda: [run(args.image, args.output)])


if __name__ == "__main__":
    raise SystemExit(main())
