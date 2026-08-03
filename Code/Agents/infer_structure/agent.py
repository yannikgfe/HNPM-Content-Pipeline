"""Infer-structure agent: turns source content into a researched page blueprint.

Public entry point: `run(source_path, output_dir=None) -> tuple[Path, Path]`.

Single-turn. Research happens inside that turn via the server-side web_search
tool, so there is no client-side agentic loop. See doc.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from Code.core import artifacts, base, client, cli, parsing, prompts, schemas
from Code.core import settings as core_settings

from . import settings

NAME = "infer_structure"
SUMMARY = "Infer a researched website content structure from source content."
IO = base.IOSpec(
    input_formats=settings.SUPPORTED_FORMATS,
    max_input_bytes=settings.MAX_CONTENT_BYTES,
    output_kind="directory",
    outputs=(settings.RESEARCH_NOTE_NAME, settings.BLUEPRINT_NAME),
)


def run(
    source_path: str | Path, output_dir: str | Path | None = None
) -> tuple[Path, Path]:
    """Infer a page structure from source content.

    Returns (research_note_path, blueprint_path).
    """
    source = artifacts.resolve(source_path)
    artifacts.validate_input(
        source,
        formats=settings.SUPPORTED_FORMATS,
        max_bytes=settings.MAX_CONTENT_BYTES,
        label="Source content",
    )

    out_dir = (
        artifacts.resolve(output_dir)
        if output_dir is not None
        else default_output_dir(source)
    )

    task_rules = prompts.load(
        settings.PROMPTS_DIR / "task_rules.md",
        blueprint_schema=prompts.blueprint_schema(),
    )
    system = prompts.load(settings.PROMPTS_DIR / "system.md", task_rules=task_rules)
    user = prompts.load(
        settings.PROMPTS_DIR / "user.md",
        source_name=source.name,
        source_content=artifacts.read_text(source),
    )

    tools = (
        [client.web_search_tool(settings.WEB_SEARCH_MAX_USES)]
        if settings.WEB_SEARCH_ENABLED
        else None
    )

    response = client.complete(settings.MODEL, system=system, content=user, tools=tools)

    note = parsing.extract_fenced_block(response.text, "markdown")
    blueprint = schemas.parse_blueprint(
        parsing.extract_fenced_block(response.text, "json")
    )

    provenance = response.provenance(
        agent=NAME,
        source=str(source),
        prompt_fingerprint=prompts.fingerprint(system, user),
    )

    note_path = artifacts.write_text(
        note.rstrip() + "\n", out_dir / settings.RESEARCH_NOTE_NAME
    )
    blueprint_path = artifacts.write_json(
        blueprint, out_dir / settings.BLUEPRINT_NAME, provenance=provenance
    )
    return note_path, blueprint_path


def default_output_dir(source: Path) -> Path:
    """`$OUTPUT_DIR/<source-stem>/`.

    Not "next to the source": the input directory is read-only in the container
    (Design Principle 10), and writing there also overwrites a reviewed
    `structure.json` on a test run. Pass `-o` to target a specific folder.
    """
    return core_settings.output_dir() / source.stem


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=NAME,
        description="Infer a researched website content structure from source content.",
    )
    parser.add_argument("source", help="Path to the source content (.md/.txt).")
    parser.add_argument(
        "-o",
        "--output-dir",
        default=None,
        help="Where to write the two files (default: $OUTPUT_DIR/<source-stem>/).",
    )
    args = parser.parse_args(argv)

    return cli.execute(lambda: list(run(args.source, args.output_dir)))


if __name__ == "__main__":
    raise SystemExit(main())
