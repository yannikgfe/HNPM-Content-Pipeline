"""The single source of truth for artifacts passed between agents.

Every schema this pipeline relies on is defined here once. Prompts must quote
these definitions (see `section_type_rule()`) instead of restating them — a
prompt and a validator that describe the schema separately will drift, and did:
`config.SECTION_TYPES` allowed "Benefit Cards" while the prompt demanded
"Cards", so any blueprint containing a cards section was rejected.
"""

from __future__ import annotations

import json
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, RootModel, ValidationError

from .errors import ModelOutputError


class SectionType(str, Enum):
    """The website elements this pipeline generates copy for."""

    HERO_BANNER = "Hero Banner"
    TEXT_SECTION = "Text Section"
    CARDS = "Cards"
    FAQ = "FAQ"


class Section(BaseModel):
    """One section of a page. Guidance for the copywriter, never final copy."""

    model_config = ConfigDict(extra="forbid")

    section_name: str = Field(min_length=1)
    section_type: SectionType
    generation_guidance: str = Field(min_length=1)
    structure: dict


class Page(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page_name: str = Field(min_length=1)
    source_summary: str = Field(min_length=1)
    sections: list[Section] = Field(min_length=1)


class Blueprint(RootModel[list[Page]]):
    """`structure.json`: a non-empty array of pages."""

    root: list[Page] = Field(min_length=1)


def parse_blueprint(json_text: str) -> list[dict]:
    """Validate a blueprint from raw model output. Returns plain JSON data.

    Plain dicts rather than models, because the artifact on disk is the
    interface between stages (Design Principle 6) — the models are the guard,
    not the currency.
    """
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as e:
        raise ModelOutputError(f"Blueprint is not valid JSON: {e}") from e

    try:
        blueprint = Blueprint.model_validate(data)
    except ValidationError as e:
        raise ModelOutputError(f"Blueprint does not match the schema:\n{_readable(e)}") from e

    return blueprint.model_dump(mode="json")


# --- Information sets -----------------------------------------------------
# The artifacts of `infos_from_content`. Only the two shapes the model produces
# are validated here; the identifiers, the source references and the clusters
# are assembled in Python, which is why they are not part of the model contract.


class ExtractedInfo(BaseModel):
    """One information item as the extraction step returns it."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1)
    #: Where in the document it came from — a heading, usually. Optional
    #: because not every source document has headings.
    source_section: str | None = None


class ExtractedInfos(RootModel[list[ExtractedInfo]]):
    """The extraction step's output for one document. May legitimately be empty."""

    root: list[ExtractedInfo]


class MergedText(BaseModel):
    """The merge step's output for one cluster: the merged item, nothing else."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1)


def parse_extracted_infos(json_text: str) -> list[dict]:
    """Validate the extraction step's output for one document.

    An empty list is valid: a document may hold nothing but navigation and
    boilerplate, and inventing an item to avoid an empty result would be worse.
    """
    return _validate(ExtractedInfos, json_text, "Extracted infos").model_dump(
        mode="json"
    )


def parse_merged_text(json_text: str) -> str:
    """Validate the merge step's output for one cluster and return the text."""
    return _validate(MergedText, json_text, "Merged info").text


def _validate(model: type, json_text: str, label: str):
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as e:
        raise ModelOutputError(f"{label} is not valid JSON: {e}") from e
    try:
        return model.model_validate(data)
    except ValidationError as e:
        raise ModelOutputError(
            f"{label} does not match the schema:\n{_readable(e)}"
        ) from e


def section_type_rule() -> str:
    """The allowed `section_type` values, formatted for injection into a prompt."""
    return ", ".join(f'`"{t.value}"`' for t in SectionType)


def _readable(error: ValidationError) -> str:
    lines = []
    for detail in error.errors():
        where = ".".join(str(part) for part in detail["loc"]) or "<root>"
        lines.append(f"  {where}: {detail['msg']}")
    return "\n".join(lines)
