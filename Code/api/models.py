"""Request and response bodies. Pydantic, so FastAPI documents them itself."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

JobStatus = Literal["queued", "running", "succeeded", "failed"]


class AgentInfo(BaseModel):
    name: str
    summary: str
    input_formats: list[str]
    max_input_bytes: int
    output_kind: Literal["file", "directory"]
    outputs: list[str]


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    input: str = Field(
        description="Path to the input artifact, relative to INPUT_DIR.",
        examples=["Content/HNPM_OEM_Seite.md"],
    )
    output: str | None = Field(
        default=None,
        description=(
            "Where to write, relative to OUTPUT_DIR. A file path for agents with "
            "output_kind=file, a directory for output_kind=directory. "
            "Omit to use the agent's default."
        ),
        examples=["oem/Structure"],
    )


class RunInfo(BaseModel):
    id: str
    agent: str
    status: JobStatus
    input: str
    output: str | None
    #: Written artifacts, relative to OUTPUT_DIR. Empty until the run succeeds.
    artifacts: list[str] = []
    error: str | None = None
    #: Exception class name, so a client can branch without parsing the message.
    error_type: str | None = None
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None


class ErrorResponse(BaseModel):
    detail: str
