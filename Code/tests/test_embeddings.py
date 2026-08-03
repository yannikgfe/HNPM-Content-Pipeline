"""Clustering, tested against hand-built vectors — no model is ever loaded.

That separation is the point of `embed()` and `cluster()` being two functions:
the vector supplier is a library call, the grouping is the logic that can be
wrong, and only the second one needs tests.
"""

import numpy as np
import pytest

from Code.core import embeddings


def unit(*components: float) -> list[float]:
    vector = np.array(components, dtype=np.float32)
    return (vector / np.linalg.norm(vector)).tolist()


def vectors(*rows: list[float]) -> np.ndarray:
    return np.array(rows, dtype=np.float32)


def members(clusters):
    return [cluster.members for cluster in clusters]


def test_identical_vectors_form_one_cluster():
    data = vectors(unit(1, 0), unit(1, 0), unit(0, 1))
    result = embeddings.cluster(data, threshold=0.9, max_size=8)
    assert members(result) == [(0, 1), (2,)]


def test_orthogonal_vectors_stay_apart():
    data = vectors(unit(1, 0), unit(0, 1), unit(0.05, 1))
    result = embeddings.cluster(data, threshold=0.5, max_size=8)
    assert members(result) == [(0,), (1, 2)]


def test_every_item_appears_exactly_once():
    data = vectors(unit(1, 0), unit(0.99, 0.14), unit(0, 1), unit(1, 1))
    result = embeddings.cluster(data, threshold=0.8, max_size=8)
    seen = [index for cluster in result for index in cluster.members]
    assert sorted(seen) == [0, 1, 2, 3]


def test_the_threshold_decides():
    # cos(45°) ≈ 0.707 — above 0.7 they group, above 0.8 they do not.
    data = vectors(unit(1, 0), unit(1, 1))
    assert members(embeddings.cluster(data, threshold=0.7, max_size=8)) == [(0, 1)]
    assert members(embeddings.cluster(data, threshold=0.8, max_size=8)) == [(0,), (1,)]


def test_max_size_caps_a_chain():
    """Similarity is not transitive: without the cap these four would chain."""
    data = vectors(unit(1, 0), unit(1, 0), unit(1, 0), unit(1, 0))
    capped = embeddings.cluster(data, threshold=0.9, max_size=2)
    assert sorted(len(cluster.members) for cluster in capped) == [2, 2]

    uncapped = embeddings.cluster(data, threshold=0.9, max_size=8)
    assert members(uncapped) == [(0, 1, 2, 3)]


def test_clusters_come_back_in_order_of_first_appearance():
    data = vectors(unit(0, 1), unit(1, 0), unit(1, 0))
    result = embeddings.cluster(data, threshold=0.9, max_size=8)
    assert members(result) == [(0,), (1, 2)]


def test_clustering_is_deterministic():
    rng = np.random.default_rng(0)
    raw = rng.normal(size=(20, 8)).astype(np.float32)
    data = raw / np.linalg.norm(raw, axis=1, keepdims=True)
    first = embeddings.cluster(data, threshold=0.3, max_size=5)
    second = embeddings.cluster(data, threshold=0.3, max_size=5)
    assert members(first) == members(second)


def test_edges_record_the_similarity_that_grouped_the_items():
    data = vectors(unit(1, 0), unit(1, 0.1))
    [cluster] = embeddings.cluster(data, threshold=0.9, max_size=8)
    assert cluster.members == (0, 1)
    assert cluster.edges[0][:2] == (0, 1)
    assert cluster.max_similarity == pytest.approx(0.995, abs=1e-3)


def test_a_singleton_reports_full_similarity_rather_than_none():
    data = vectors(unit(1, 0))
    [cluster] = embeddings.cluster(data, threshold=0.9, max_size=8)
    assert cluster.edges == ()
    assert cluster.max_similarity == 1.0


def test_no_items_is_no_clusters():
    assert embeddings.cluster(np.zeros((0, 0), dtype=np.float32), threshold=0.8, max_size=8) == []


def test_embed_of_nothing_loads_no_model():
    assert embeddings.embed([]).size == 0
