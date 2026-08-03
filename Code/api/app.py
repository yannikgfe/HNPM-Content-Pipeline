"""The HTTP API.

    GET  /health
    GET  /agents
    GET  /agents/{agent}
    POST /agents/{agent}/runs     → 202 + a run id
    GET  /runs                    → recent runs
    GET  /runs/{run_id}           → status, artifacts, error

A thin layer over `Code.core`. It adds no capability an agent does not already
have: the CLI and the API call the same `base.invoke`, and both validate the
input before anything is queued.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Response, status

from Code.core import artifacts, base, registry, settings
from Code.core.errors import InputError, PipelineError

from . import paths
from .jobs import Job, JobStore
from .models import AgentInfo, RunInfo, RunRequest

log = logging.getLogger("hnpm.api")

DESCRIPTION = """
Runs the content-pipeline agents.

**Input and output are paths on the shared volumes**, not uploads: `input` is
relative to `INPUT_DIR`, `output` is relative to `OUTPUT_DIR`. Paths that escape
those directories are rejected.

**Runs are asynchronous.** `POST /agents/{agent}/runs` returns a run id
immediately; poll `GET /runs/{id}` until the status is `succeeded` or `failed`.
An agent call takes roughly one to three minutes.
"""


def create_app(store: JobStore | None = None) -> FastAPI:
    jobs = store or JobStore()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        log.info(
            "agents: %s | INPUT_DIR=%s OUTPUT_DIR=%s",
            ", ".join(registry.available()),
            paths.input_root(),
            paths.output_root(),
        )
        yield
        jobs.shutdown()

    app = FastAPI(
        title="HNPM Content Pipeline",
        description=DESCRIPTION,
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.jobs = jobs

    # --- meta -------------------------------------------------------------

    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {
            "status": "ok",
            "agents": registry.available(),
            "api_key_configured": bool(settings.api_key()),
        }

    # --- agents -----------------------------------------------------------

    @app.get("/agents", response_model=list[AgentInfo], tags=["agents"])
    def list_agents() -> list[AgentInfo]:
        return [
            AgentInfo(**base.describe(registry.load(name)))
            for name in registry.available()
        ]

    @app.get("/agents/{agent}", response_model=AgentInfo, tags=["agents"])
    def get_agent(agent: str) -> AgentInfo:
        return AgentInfo(**base.describe(_load(agent)))

    @app.post(
        "/agents/{agent}/runs",
        response_model=RunInfo,
        status_code=status.HTTP_202_ACCEPTED,
        tags=["runs"],
    )
    def start_run(agent: str, request: RunRequest, response: Response) -> RunInfo:
        """Queue a run. Returns immediately — poll `GET /runs/{id}` for the result."""
        module = _load(agent)

        try:
            input_path = paths.resolve_input(request.input)
            output_path = paths.resolve_output(request.output)
        except ValueError as e:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e

        # Validate before queueing: a bad path or format should be a 400 now,
        # not a failed job the caller has to poll for.
        try:
            if module.IO.input_kind == "directory":
                artifacts.validate_input_dir(
                    input_path,
                    formats=module.IO.input_formats,
                    max_documents=module.IO.max_input_documents,
                    max_bytes=module.IO.max_input_bytes,
                    label="Input",
                )
            else:
                artifacts.validate_input(
                    input_path,
                    formats=module.IO.input_formats,
                    max_bytes=module.IO.max_input_bytes,
                    label="Input",
                )
        except FileNotFoundError as e:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, f"Input not found: {request.input}"
            ) from e
        except InputError as e:
            # The core message embeds the resolved path; report the one the
            # caller sent instead of the server's filesystem layout.
            detail = str(e).replace(str(input_path), request.input)
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail) from e

        if not settings.api_key():
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "ANTHROPIC_API_KEY is not configured on the server.",
            )

        job = jobs.submit(
            agent,
            input_path,
            output_path,
            request_input=request.input,
            request_output=request.output,
        )
        response.headers["Location"] = f"/runs/{job.id}"
        return _to_info(job)

    # --- runs -------------------------------------------------------------

    @app.get("/runs", response_model=list[RunInfo], tags=["runs"])
    def list_runs(
        agent: str | None = None, limit: int = Query(50, ge=1, le=500)
    ) -> list[RunInfo]:
        return [_to_info(job) for job in jobs.list(agent=agent, limit=limit)]

    @app.get("/runs/{run_id}", response_model=RunInfo, tags=["runs"])
    def get_run(run_id: str) -> RunInfo:
        job = jobs.get(run_id)
        if job is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown run '{run_id}'.")
        return _to_info(job)

    return app


def _load(agent: str):
    try:
        return registry.load(agent)
    except PipelineError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e)) from e


def _to_info(job: Job) -> RunInfo:
    return RunInfo(
        id=job.id,
        agent=job.agent,
        status=job.status,
        input=job.input,
        output=job.output,
        artifacts=job.artifacts,
        error=job.error,
        error_type=job.error_type,
        created_at=job.created_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
    )


app = create_app()
