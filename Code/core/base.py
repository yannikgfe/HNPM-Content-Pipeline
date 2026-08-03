"""The contract every agent module fulfils.

An agent is a Python module — not a class — with a fixed surface:

    NAME: str          identifier, matches the package directory
    SUMMARY: str       one line, shown by `list` and by GET /agents
    IO: IOSpec         what it consumes and produces, in machine-readable form
    run(...)           the single public entry point
    main(argv) -> int  the CLI

`registry.py` discovers modules by this shape. It is what lets the generic CLI,
the HTTP API and any future orchestrator treat all agents alike.

`IO` exists because `run()` signatures are only *nearly* uniform: every agent
takes an input path and an optional output path, but for some that output is a
file and for others a directory, and each returns a different number of
artifacts. A caller that does not know the agent in advance needs that stated
rather than inferred.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol, Sequence, runtime_checkable

PathKind = Literal["file", "directory"]
OutputKind = PathKind


@dataclass(frozen=True)
class IOSpec:
    """What an agent consumes and produces."""

    input_formats: tuple[str, ...]
    max_input_bytes: int
    output_kind: OutputKind
    #: Filenames written, relative to the output path. For `output_kind="file"`
    #: this is the suffix pattern instead, e.g. `("<stem>.html",)`.
    outputs: tuple[str, ...]
    #: Whether `run()` takes one file or a whole directory. Defaults to "file",
    #: which is what every agent did before one consumed a folder. A generic
    #: caller cannot infer this, and validating a directory as if it were a file
    #: rejects it with "Not a file" before the agent ever starts.
    input_kind: PathKind = "file"
    #: For `input_kind="directory"`: how many files a run may consume. The cost
    #: of such a run scales with the file count, so it needs its own ceiling.
    max_input_documents: int = 1

    def describe(self) -> dict[str, Any]:
        return {
            "input_formats": list(self.input_formats),
            "max_input_bytes": self.max_input_bytes,
            "input_kind": self.input_kind,
            "max_input_documents": self.max_input_documents,
            "output_kind": self.output_kind,
            "outputs": list(self.outputs),
        }


@runtime_checkable
class AgentModule(Protocol):
    NAME: str
    SUMMARY: str
    IO: IOSpec

    def run(self, *args: Any, **kwargs: Any) -> Any: ...

    def main(self, argv: list[str] | None = None) -> int: ...


def invoke(module: AgentModule, input_path: Path, output_path: Path | None) -> list[Path]:
    """Call any agent uniformly and normalise its return to a list of paths."""
    result = module.run(input_path, output_path)
    if isinstance(result, Path):
        return [result]
    if isinstance(result, Sequence):
        return list(result)
    raise TypeError(
        f"{module.NAME}.run() returned {type(result).__name__}; "
        "expected a Path or a sequence of Paths."
    )


def describe(module: AgentModule) -> dict[str, Any]:
    """The agent's public description, for `list` and for GET /agents."""
    return {"name": module.NAME, "summary": module.SUMMARY, **module.IO.describe()}
