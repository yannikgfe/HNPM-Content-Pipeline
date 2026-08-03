"""Reading, validating and writing the files agents pass between each other.

Design Principle 6: stages communicate through files. This module is the only
place that touches the filesystem, and it validates before an API call is ever
made (Principle 7).
"""

from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from typing import Sequence

from . import settings
from .errors import InputError, InputNotFoundError

log = logging.getLogger("hnpm.artifacts")

MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}

PROVENANCE_SUFFIX = ".run.json"


def resolve(path: str | Path) -> Path:
    return Path(path).expanduser().resolve()


def validate_input(
    path: Path,
    *,
    formats: Sequence[str],
    max_bytes: int,
    label: str = "Input",
) -> None:
    """Reject an unusable input before spending an API call on it."""
    if not path.exists():
        raise InputNotFoundError(f"{label} not found: {path}")
    if not path.is_file():
        raise InputError(f"Not a file: {path}")
    if path.suffix.lower() not in formats:
        raise InputError(
            f"Unsupported format '{path.suffix}'. Supported: {tuple(formats)}"
        )
    size = path.stat().st_size
    if size == 0:
        raise InputError(f"{label} is empty: {path}")
    if size > max_bytes:
        raise InputError(
            f"{label} exceeds {max_bytes} bytes: {path} ({size} bytes)"
        )


def validate_input_dir(
    path: Path,
    *,
    formats: Sequence[str],
    max_documents: int,
    max_bytes: int,
    label: str = "Input directory",
) -> list[Path]:
    """Reject an unusable input directory before spending N API calls on it.

    The mirror of `validate_input` for agents that consume a whole folder, and
    it checks every file the run would use — a run whose cost scales with the
    file count must fail on the last file before it pays for the first.

    A directory with no usable file is an error, not an empty run: an agent that
    quietly produces nothing looks like it worked.

    Returns the validated documents, in the order they will be processed.
    """
    if not path.exists():
        raise InputNotFoundError(f"{label} not found: {path}")
    if not path.is_dir():
        raise InputError(f"Not a directory: {path}")

    documents = list_inputs(path, formats)
    if not documents:
        raise InputError(f"{label} contains no {tuple(formats)} file: {path}")
    if len(documents) > max_documents:
        raise InputError(
            f"{label} contains {len(documents)} files, the limit is "
            f"{max_documents}: {path}"
        )

    for document in documents:
        validate_input(
            document, formats=formats, max_bytes=max_bytes, label="Source document"
        )
    return documents


def list_inputs(directory: Path, formats: Sequence[str]) -> list[Path]:
    """Usable files directly inside `directory`, sorted by name.

    **Not recursive.** A sub-directory is how a caller keeps material out of a
    run without a configurable exclusion pattern — the separation is visible in
    the filesystem rather than buried in settings.

    Sorted because the order of the files determines the order of the output,
    and `Path.iterdir()` gives no guarantee.
    """
    allowed = {suffix.lower() for suffix in formats}
    return sorted(
        entry
        for entry in directory.iterdir()
        if entry.is_file() and entry.suffix.lower() in allowed
    )


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def image_block(path: Path) -> dict:
    """A base64 image content block for the Messages API."""
    media_type = MEDIA_TYPES.get(path.suffix.lower())
    if media_type is None:
        raise InputError(f"No media type for '{path.suffix}'. Supported: {tuple(MEDIA_TYPES)}")
    data = base64.standard_b64encode(path.read_bytes()).decode("ascii")
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": media_type, "data": data},
    }


def text_block(text: str) -> dict:
    return {"type": "text", "text": text}


def default_output_path(source: Path, suffix: str) -> Path:
    """`<OUTPUT_DIR>/<source-stem><suffix>` — the convention for single-file agents."""
    return settings.output_dir() / f"{source.stem}{suffix}"


def write_text(content: str, path: Path, *, provenance: dict | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    log.info("wrote %s (%s chars)", path, len(content))
    write_provenance(provenance, path)
    return path


def write_json(data: object, path: Path, *, provenance: dict | None = None) -> Path:
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    return write_text(payload, path, provenance=provenance)


def provenance_path(artifact: Path) -> Path:
    """`hero.html` → `hero.html.run.json`.

    Named after the artifact, not the directory: several agents write into a
    shared `$OUTPUT_DIR`, where a single `run.json` would be overwritten by
    whichever ran last.
    """
    return artifact.with_name(artifact.name + PROVENANCE_SUFFIX)


def write_provenance(provenance: dict | None, artifact: Path) -> Path | None:
    """Persist how an artifact was produced, so a bad output can be traced."""
    if not provenance or not settings.WRITE_PROVENANCE:
        return None
    path = provenance_path(artifact)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return path
