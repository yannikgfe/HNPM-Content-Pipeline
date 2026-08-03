"""Image-to-JSON agent: extracts a page's content structure from its design.

Public entry point: `run(image_path, output_dir=None) -> Path`.

Produces the same `structure.json` blueprint as `infer_structure`, from a design
image instead of source text. Single-turn. See doc.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from Code.core import artifacts, base, client, cli, parsing, prompts, schemas
from Code.core import settings as core_settings

from . import settings

NAME = "image_to_json"
SUMMARY = "Extract a structure.json blueprint from a page design image."
IO = base.IOSpec(
    input_formats=settings.SUPPORTED_FORMATS,
    max_input_bytes=settings.MAX_IMAGE_BYTES,
    output_kind="directory",
    outputs=(settings.BLUEPRINT_NAME,),
)


def run(image_path: str | Path, output_dir: str | Path | None = None) -> Path:
    """Extract a blueprint from a design image. Returns the blueprint path."""
    image = artifacts.resolve(image_path)
    artifacts.validate_input(
        image,
        formats=settings.SUPPORTED_FORMATS,
        max_bytes=settings.MAX_IMAGE_BYTES,
        label="Image",
    )

    out_dir = (
        artifacts.resolve(output_dir)
        if output_dir is not None
        else default_output_dir(image)
    )

    task_rules = prompts.load(
        settings.PROMPTS_DIR / "task_rules.md",
        blueprint_schema=prompts.blueprint_schema(),
    )
    system = prompts.load(settings.PROMPTS_DIR / "system.md", task_rules=task_rules)
    user = prompts.load(settings.PROMPTS_DIR / "user.md")

    response = client.complete(
        settings.MODEL,
        system=system,
        content=[artifacts.image_block(image), artifacts.text_block(user)],
    )

    blueprint = schemas.parse_blueprint(
        parsing.extract_fenced_block(response.text, "json")
    )

    return artifacts.write_json(
        blueprint,
        out_dir / settings.BLUEPRINT_NAME,
        provenance=response.provenance(
            agent=NAME,
            source=str(image),
            prompt_fingerprint=prompts.fingerprint(system, user),
        ),
    )


def default_output_dir(image: Path) -> Path:
    """`$OUTPUT_DIR/<image-stem>/` — same convention as `infer_structure`."""
    return core_settings.output_dir() / image.stem


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=NAME,
        description="Extract a structure.json blueprint from an image of a page design.",
    )
    parser.add_argument("image", help="Path to the design image.")
    parser.add_argument(
        "-o",
        "--output-dir",
        default=None,
        help="Where to write structure.json (default: $OUTPUT_DIR/<image-stem>/).",
    )
    args = parser.parse_args(argv)

    return cli.execute(lambda: [run(args.image, args.output_dir)])


if __name__ == "__main__":
    raise SystemExit(main())
