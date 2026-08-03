"""The four phases, driven end to end with a stubbed model and stubbed vectors.

No API key, no model download. What is being tested is the wiring: that every
extracted item reaches the result exactly once, that a cluster becomes one entry
and a singleton stays one, and that a failed merge degrades instead of losing a
cluster's worth of information.
"""

import json

import numpy as np
import pytest

from Code.Agents.infos_from_content import agent
from Code.core import client


def response(text: str) -> client.ModelResponse:
    return client.ModelResponse(
        text=text, stop_reason="end_turn", model="test", input_tokens=1, output_tokens=1
    )


def extraction(*texts: str) -> str:
    items = [{"text": text, "source_section": "S"} for text in texts]
    return f"```json\n{json.dumps(items)}\n```"


@pytest.fixture
def source(tmp_path):
    folder = tmp_path / "Content"
    folder.mkdir()
    (folder / "a.md").write_text("doc a", encoding="utf-8")
    (folder / "b.md").write_text("doc b", encoding="utf-8")
    (folder / "ignored").mkdir()
    (folder / "ignored" / "c.md").write_text("doc c", encoding="utf-8")
    return folder


def install(monkeypatch, *, extractions, merge=None, vectors=None):
    """Stub the two things that cost money or need a gigabyte of weights.

    Extractions are keyed by document name, not queued: phase 1 runs its calls
    in parallel, so a shared queue would hand results to whichever thread got
    there first.
    """

    def complete(spec, *, system, content, tools=None):
        if "Merge the following bullet points" in content:
            if merge is None:
                raise AssertionError("unexpected merge call")
            return response(merge(content))
        for name, text in extractions.items():
            if f"Source document: `{name}`" in content:
                return response(text)
        raise AssertionError(f"no extraction stubbed for this call:\n{content}")

    monkeypatch.setattr(agent.client, "complete", complete)
    monkeypatch.setattr(
        agent.embeddings,
        "embed",
        lambda texts, **kwargs: np.array(
            vectors if vectors is not None else [[1.0, 0.0]] * len(texts),
            dtype=np.float32,
        ),
    )


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_a_sub_directory_is_not_read(source, monkeypatch, tmp_path):
    install(
        monkeypatch,
        extractions={"a.md": extraction("info a"), "b.md": extraction("info b")},
        vectors=[[1.0, 0.0], [0.0, 1.0]],
    )
    agent.run(source, tmp_path / "out")

    written = sorted(p.name for p in (tmp_path / "out" / "infos").glob("*.json"))
    assert written == ["a.json", "b.json"]


def test_unclustered_infos_all_survive(source, monkeypatch, tmp_path):
    install(
        monkeypatch,
        extractions={"a.md": extraction("info a1", "info a2"), "b.md": extraction("info b1")},
        vectors=[[1.0, 0.0], [0.0, 1.0], [0.0, 0.0]],
    )
    agent.run(source, tmp_path / "out")

    merged = read(tmp_path / "out" / "merged.json")
    assert [entry["text"] for entry in merged] == ["info a1", "info a2", "info b1"]
    assert all(entry["merged"] is False for entry in merged)


def test_a_cluster_becomes_one_entry_with_both_sources(source, monkeypatch, tmp_path):
    install(
        monkeypatch,
        extractions={
            "a.md": extraction("Die Pumpe dosiert genau."),
            "b.md": extraction("Genaue Dosierung durch die Pumpe."),
        },
        merge=lambda content: '```json\n{"text": "Die Pumpe dosiert genau."}\n```',
        vectors=[[1.0, 0.0], [1.0, 0.0]],
    )
    agent.run(source, tmp_path / "out")

    [entry] = read(tmp_path / "out" / "merged.json")
    assert entry["merged"] is True
    assert entry["source_documents"] == ["a.md", "b.md"]
    assert entry["source_ids"] == ["a#001", "b#001"]


def test_a_failed_merge_keeps_every_member(source, monkeypatch, tmp_path):
    """The cluster is lost, the information is not."""

    def failing_merge(content):
        raise RuntimeError("model said no")

    install(
        monkeypatch,
        extractions={"a.md": extraction("info a"), "b.md": extraction("info a, again")},
        merge=failing_merge,
        vectors=[[1.0, 0.0], [1.0, 0.0]],
    )
    agent.run(source, tmp_path / "out")

    merged = read(tmp_path / "out" / "merged.json")
    assert [entry["text"] for entry in merged] == ["info a", "info a, again"]
    assert all(entry["merge_failed"] for entry in merged)


def test_clusters_json_records_what_the_threshold_did(source, monkeypatch, tmp_path):
    install(
        monkeypatch,
        extractions={"a.md": extraction("x"), "b.md": extraction("y")},
        merge=lambda content: '```json\n{"text": "xy"}\n```',
        vectors=[[1.0, 0.0], [1.0, 0.0]],
    )
    agent.run(source, tmp_path / "out")

    clusters = read(tmp_path / "out" / "clusters.json")
    assert clusters["info_count"] == 2
    assert clusters["cluster_count"] == 1
    assert clusters["duplicate_count"] == 1
    assert clusters["similarity_threshold"] == agent.settings.SIMILARITY_THRESHOLD
    assert clusters["clusters"][0]["pairs"][0][:2] == ["a#001", "b#001"]


def test_provenance_totals_every_call(source, monkeypatch, tmp_path):
    install(
        monkeypatch,
        extractions={"a.md": extraction("x"), "b.md": extraction("y")},
        merge=lambda content: '```json\n{"text": "xy"}\n```',
        vectors=[[1.0, 0.0], [1.0, 0.0]],
    )
    agent.run(source, tmp_path / "out")

    run = read(tmp_path / "out" / "infos.md.run.json")
    assert run["model_calls"] == 3  # two extractions, one merge
    assert run["input_tokens"] == 3
    assert run["extracted_infos"] == 2
    assert run["result_infos"] == 1


def test_an_extraction_failure_aborts_the_run(source, monkeypatch, tmp_path):
    """Skipping a document would drop what it knows, silently."""

    def complete(spec, *, system, content, tools=None):
        raise RuntimeError("model said no")

    monkeypatch.setattr(agent.client, "complete", complete)
    with pytest.raises(RuntimeError):
        agent.run(source, tmp_path / "out")
    assert not (tmp_path / "out" / "infos.md").exists()


# --- Phase 4 on its own ---------------------------------------------------


def test_render_is_a_flat_list_in_order_with_sources():
    merged = [
        {"text": "erste Info", "source_documents": ["a.md"]},
        {"text": "zweite Info", "source_documents": ["a.md", "b.md"]},
    ]
    markdown = agent.render(merged, "Content", document_count=2, extracted=3)

    assert markdown.splitlines() == [
        "# Informationen aus Content",
        "",
        "2 Dokumente · 3 Infos extrahiert · 1 zusammengeführt · 2 im Ergebnis",
        "",
        "- erste Info `[a.md]`",
        "- zweite Info `[a.md, b.md]`",
    ]


def test_render_has_no_headings_per_document():
    """Grouping by document would break on the entries that have several."""
    merged = [{"text": "x", "source_documents": ["a.md", "b.md"]}]
    markdown = agent.render(merged, "Content", document_count=2, extracted=1)
    assert markdown.count("#") == 1
