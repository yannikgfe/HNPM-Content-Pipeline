"""API tests. No API key, no model call — a stub agent stands in for a real run."""

from __future__ import annotations

import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from Code.core import base


@pytest.fixture
def mounts(tmp_path, monkeypatch):
    """A fresh INPUT_DIR / OUTPUT_DIR pair for each test."""
    inp = tmp_path / "input"
    out = tmp_path / "output"
    inp.mkdir()
    out.mkdir()
    monkeypatch.setenv("INPUT_DIR", str(inp))
    monkeypatch.setenv("OUTPUT_DIR", str(out))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    return SimpleNamespace(input=inp, output=out)


@pytest.fixture
def client(mounts):
    from Code.api.app import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c
    app.state.jobs.shutdown()


def wait_for(client, run_id, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        body = client.get(f"/runs/{run_id}").json()
        if body["status"] in ("succeeded", "failed"):
            return body
        time.sleep(0.02)
    raise AssertionError(f"run {run_id} did not finish within {timeout}s")


# --- meta and discovery ---------------------------------------------------

def test_health_lists_agents(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert "image_to_json" in body["agents"]


def test_agents_endpoint_describes_the_io_contract(client):
    agents = {a["name"]: a for a in client.get("/agents").json()}

    assert agents["image_to_html"]["output_kind"] == "file"
    assert agents["infer_structure"]["output_kind"] == "directory"
    assert ".png" in agents["image_to_json"]["input_formats"]
    assert "structure.json" in agents["infer_structure"]["outputs"]


def test_unknown_agent_is_404(client):
    assert client.get("/agents/nope").status_code == 404
    assert client.post("/agents/nope/runs", json={"input": "a.md"}).status_code == 404


# --- input validation happens before anything is queued -------------------

def test_missing_input_is_404(client):
    r = client.post("/agents/infer_structure/runs", json={"input": "nope.md"})
    assert r.status_code == 404


def test_errors_do_not_leak_server_paths(client, mounts):
    """Error details name the path the caller sent, not the resolved one."""
    (mounts.input / "a.png").write_bytes(b"x")

    for payload in ({"input": "nope.md"}, {"input": "a.png"}):
        detail = client.post("/agents/infer_structure/runs", json=payload).json()["detail"]
        assert str(mounts.input) not in detail


def test_wrong_format_is_400(client, mounts):
    (mounts.input / "a.png").write_bytes(b"x")
    r = client.post("/agents/infer_structure/runs", json={"input": "a.png"})
    assert r.status_code == 400
    assert "Unsupported format" in r.json()["detail"]


def test_oversized_input_is_400(client, mounts, monkeypatch):
    big = mounts.input / "big.md"
    big.write_text("x" * 100, encoding="utf-8")
    monkeypatch.setattr(
        "Code.Agents.infer_structure.agent.IO",
        base.IOSpec((".md",), 10, "directory", ("structure.json",)),
    )
    r = client.post("/agents/infer_structure/runs", json={"input": "big.md"})
    assert r.status_code == 400
    assert "exceeds" in r.json()["detail"]


def test_unknown_field_is_rejected(client, mounts):
    (mounts.input / "a.md").write_text("x", encoding="utf-8")
    r = client.post(
        "/agents/infer_structure/runs", json={"input": "a.md", "outputs": "typo"}
    )
    assert r.status_code == 422


# --- path containment: the security-critical part -------------------------

@pytest.mark.parametrize(
    "bad",
    [
        "../../etc/passwd",
        "/etc/passwd",
        "sub/../../outside.md",
        "",
        "   ",
    ],
)
def test_input_path_cannot_escape_the_mount(client, bad):
    r = client.post("/agents/infer_structure/runs", json={"input": bad})
    assert r.status_code == 400, f"{bad!r} was not rejected"


def test_output_path_cannot_escape_the_mount(client, mounts):
    (mounts.input / "a.md").write_text("content", encoding="utf-8")
    r = client.post(
        "/agents/infer_structure/runs",
        json={"input": "a.md", "output": "../escaped"},
    )
    assert r.status_code == 400
    assert "escapes" in r.json()["detail"]


def test_a_symlink_out_of_the_mount_is_rejected(client, mounts, tmp_path):
    """resolve() follows the link before the containment check."""
    outside = tmp_path / "secret.md"
    outside.write_text("secret", encoding="utf-8")
    (mounts.input / "link.md").symlink_to(outside)

    r = client.post("/agents/infer_structure/runs", json={"input": "link.md"})
    assert r.status_code == 400


# --- the job lifecycle ----------------------------------------------------

@pytest.fixture
def stub_agent(monkeypatch, mounts):
    """Replace the real agent with one that writes a file instead of calling Claude."""
    calls = []

    def fake_run(input_path, output_path=None):
        calls.append((Path(input_path), output_path))
        target = Path(output_path or mounts.output / "default")
        target.mkdir(parents=True, exist_ok=True)
        written = target / "structure.json"
        written.write_text("[]", encoding="utf-8")
        return [written]

    module = SimpleNamespace(
        NAME="infer_structure",
        SUMMARY="stub",
        IO=base.IOSpec((".md",), 1_000_000, "directory", ("structure.json",)),
        run=fake_run,
    )
    monkeypatch.setattr("Code.api.jobs.registry.load", lambda name: module)
    return calls


def test_a_run_goes_from_queued_to_succeeded(client, mounts, stub_agent):
    (mounts.input / "a.md").write_text("content", encoding="utf-8")

    r = client.post(
        "/agents/infer_structure/runs", json={"input": "a.md", "output": "oem"}
    )
    assert r.status_code == 202
    started = r.json()
    assert started["status"] in ("queued", "running")
    assert r.headers["Location"] == f"/runs/{started['id']}"

    finished = wait_for(client, started["id"])
    assert finished["status"] == "succeeded"
    assert finished["artifacts"] == ["oem/structure.json"]
    assert finished["error"] is None
    assert (mounts.output / "oem" / "structure.json").exists()


def test_the_response_reports_relative_paths_only(client, mounts, stub_agent):
    """A response must not leak the server's filesystem layout."""
    (mounts.input / "a.md").write_text("content", encoding="utf-8")
    run_id = client.post(
        "/agents/infer_structure/runs", json={"input": "a.md", "output": "oem"}
    ).json()["id"]

    body = wait_for(client, run_id)
    assert body["input"] == "a.md"
    assert body["output"] == "oem"
    for artifact in body["artifacts"]:
        assert not artifact.startswith("/")
        assert str(mounts.output) not in artifact


def test_a_failing_agent_becomes_a_failed_run_not_a_500(client, mounts, monkeypatch):
    from Code.core.errors import TruncatedResponseError

    def boom(input_path, output_path=None):
        raise TruncatedResponseError("Model hit max_tokens (16000)")

    module = SimpleNamespace(
        NAME="infer_structure",
        SUMMARY="stub",
        IO=base.IOSpec((".md",), 1_000_000, "directory", ("structure.json",)),
        run=boom,
    )
    monkeypatch.setattr("Code.api.jobs.registry.load", lambda name: module)
    (mounts.input / "a.md").write_text("content", encoding="utf-8")

    run_id = client.post("/agents/infer_structure/runs", json={"input": "a.md"}).json()["id"]
    body = wait_for(client, run_id)

    assert body["status"] == "failed"
    assert body["error_type"] == "TruncatedResponseError"
    assert "max_tokens" in body["error"]


def test_runs_can_be_listed_and_filtered(client, mounts, stub_agent):
    (mounts.input / "a.md").write_text("content", encoding="utf-8")
    for _ in range(3):
        client.post("/agents/infer_structure/runs", json={"input": "a.md", "output": "o"})

    assert len(client.get("/runs").json()) == 3
    assert len(client.get("/runs?agent=image_to_html").json()) == 0
    assert len(client.get("/runs?limit=2").json()) == 2


def test_unknown_run_is_404(client):
    assert client.get("/runs/deadbeef").status_code == 404


def test_missing_api_key_is_503(client, mounts, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    (mounts.input / "a.md").write_text("content", encoding="utf-8")

    r = client.post("/agents/infer_structure/runs", json={"input": "a.md"})
    assert r.status_code == 503
