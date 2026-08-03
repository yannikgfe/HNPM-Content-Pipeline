"""Loading prompts.

Design Principle 3, made concrete: a prompt is a Markdown file. Never a string
in Python, never a string inside JSON. One convention for every agent.

Variables are `{{name}}` placeholders substituted by plain replacement — not
`str.format()`, because source content routinely contains braces (JSON, CSS,
code) that `format()` would try to read as fields.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .errors import ConfigError

PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")

# Prompt fragments used by more than one agent. Unlike Input/Output, prompts are
# code: they are baked into the image at build time, so resolving them relative
# to this file is correct — there is no mount to read them from.
SHARED_DIR = Path(__file__).resolve().parent.parent / "prompts" / "shared"


def load(path: Path, **variables: str) -> str:
    """Read a prompt file and substitute its `{{placeholders}}`.

    Raises if the file is missing, if a placeholder has no value, or if a
    supplied variable does not appear in the template — all three are authoring
    mistakes that should fail at startup, not silently reach the model.
    """
    if not path.exists():
        raise ConfigError(f"Prompt not found: {path}")

    template = path.read_text(encoding="utf-8")
    expected = set(PLACEHOLDER.findall(template))

    unknown = set(variables) - expected
    if unknown:
        raise ConfigError(
            f"{path.name}: variables {sorted(unknown)} are not used in the template."
        )
    missing = expected - set(variables)
    if missing:
        raise ConfigError(
            f"{path.name}: no value supplied for {sorted(missing)}."
        )

    # Single pass, so a placeholder that happens to appear inside a substituted
    # value (source content is arbitrary text) is not substituted again.
    rendered = PLACEHOLDER.sub(lambda m: variables[m.group(1)], template)
    return rendered.strip()


def shared(name: str, **variables: str) -> str:
    """Load a prompt fragment shared by several agents from `Code/prompts/shared/`."""
    return load(SHARED_DIR / name, **variables)


def blueprint_schema() -> str:
    """The `structure.json` spec, with the allowed section types filled in.

    Both blueprint-producing agents inject this instead of describing the schema
    themselves. Restating it per agent is what let the prompt and the validator
    drift apart the last time.
    """
    from . import schemas  # local import: schemas has no business importing prompts

    return shared("blueprint_schema.md", section_types=schemas.section_type_rule())


def fingerprint(*prompts: str) -> str:
    """Short hash of the prompts used in a run, for provenance."""
    digest = hashlib.sha256()
    for prompt in prompts:
        digest.update(prompt.encode("utf-8"))
    return digest.hexdigest()[:12]
