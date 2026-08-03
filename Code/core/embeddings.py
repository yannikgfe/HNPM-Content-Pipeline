"""Semantic similarity, computed locally and without a model call.

**The only module that imports `sentence_transformers`** — the same rule that
keeps `anthropic` inside `client.py` (Design Principle 6). An agent asks for
vectors and clusters; it never learns which library produced them.

Why not the LLM: deciding whether two statements say the same thing is a
measurement, and a measurement should be reproducible. Same input, same model,
same threshold, same clusters — every time, for free, without an API key. That
also makes the interesting half of this file testable without loading a model:
`embed()` is the vector supplier, `cluster()` is the logic, and they are
separate functions for exactly that reason.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache
from typing import Sequence

import numpy as np

from . import settings
from .errors import ConfigError

log = logging.getLogger("hnpm.embeddings")


@dataclass(frozen=True)
class Cluster:
    """A group of items considered to say the same thing.

    `edges` are the pairs that put the group together, strongest first. They are
    kept because the threshold is the one setting that has to be calibrated
    against real material, and it cannot be calibrated from the groups alone.
    """

    members: tuple[int, ...]
    edges: tuple[tuple[int, int, float], ...]

    @property
    def max_similarity(self) -> float:
        return max((edge[2] for edge in self.edges), default=1.0)

    @property
    def min_similarity(self) -> float:
        return min((edge[2] for edge in self.edges), default=1.0)


@lru_cache(maxsize=2)
def _model(name: str):
    """Load a sentence-transformer once per process.

    Imported here rather than at module scope so that importing `core` stays
    cheap for the agents that never embed anything, and so a missing install
    fails with an instruction instead of an ImportError traceback.
    """
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as e:  # pragma: no cover - depends on the environment
        raise ConfigError(
            "sentence-transformers is not installed, but semantic deduplication "
            "needs it. Install the project dependencies (`uv sync`)."
        ) from e

    log.info("loading embedding model %s", name)
    try:
        return SentenceTransformer(name, cache_folder=settings.MODEL_CACHE_DIR)
    except Exception as e:  # pragma: no cover - network or cache problem
        raise ConfigError(
            f"Could not load the embedding model '{name}': {e}. In a container "
            f"the weights must be baked in at build time and HNPM_MODEL_CACHE_DIR "
            f"must point at them."
        ) from e


def embed(texts: Sequence[str], *, model_name: str | None = None) -> np.ndarray:
    """Normalised embedding vectors, one row per text.

    Normalised at the source, so a cosine similarity is a plain dot product and
    no caller has to remember to normalise.
    """
    if not texts:
        return np.zeros((0, 0), dtype=np.float32)

    name = model_name or settings.DEFAULT_EMBEDDING_MODEL
    vectors = _model(name).encode(
        list(texts),
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32)


def similarities(vectors: np.ndarray) -> np.ndarray:
    """Pairwise cosine similarity of already-normalised vectors."""
    if vectors.size == 0:
        return np.zeros((0, 0), dtype=np.float32)
    return vectors @ vectors.T


def cluster(
    vectors: np.ndarray, *, threshold: float, max_size: int
) -> list[Cluster]:
    """Group items whose similarity reaches `threshold`.

    Union-find over the pairs above the threshold, walked strongest first, with
    `max_size` as a hard ceiling: a union that would exceed it is skipped.

    The ceiling exists because similarity is not transitive. A~B and B~C without
    A~C still land in one group, and on a long list those chains can drift far
    enough that a merge would fuse genuinely different statements. Walking the
    strongest pairs first means the ceiling drops the weakest links rather than
    whichever happened to come first, and it makes the result independent of the
    input order beyond the deterministic tie-break below.

    Every item appears in exactly one cluster; an item with no partner is a
    cluster of one. Returns them in order of first appearance, which is what
    keeps the final artifact stable across runs.
    """
    count = len(vectors)
    if count == 0:
        return []

    matrix = similarities(vectors)
    # Upper triangle only: (i, j) and (j, i) are the same pair, (i, i) is not a
    # pair at all.
    rows, columns = np.triu_indices(count, k=1)
    scores = matrix[rows, columns]
    above = scores >= threshold

    pairs = [
        (int(i), int(j), float(score))
        for i, j, score in zip(rows[above], columns[above], scores[above])
    ]
    # Strongest first; the index tie-break makes equal scores deterministic.
    pairs.sort(key=lambda pair: (-pair[2], pair[0], pair[1]))

    parent = list(range(count))
    size = [1] * count
    edges: dict[int, list[tuple[int, int, float]]] = {}

    def find(item: int) -> int:
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    for left, right, score in pairs:
        a, b = find(left), find(right)
        if a == b:
            # Already together — record the pair anyway: it is evidence about
            # the cluster, and dropping it would hide a weak link at review.
            edges.setdefault(a, []).append((left, right, score))
            continue
        if size[a] + size[b] > max_size:
            log.debug(
                "skipping union of %s and %s at %.3f: would exceed max_size=%s",
                left,
                right,
                score,
                max_size,
            )
            continue
        if size[a] < size[b]:
            a, b = b, a
        parent[b] = a
        size[a] += size[b]
        edges[a] = edges.pop(a, []) + edges.pop(b, []) + [(left, right, score)]

    members: dict[int, list[int]] = {}
    for item in range(count):
        members.setdefault(find(item), []).append(item)

    return [
        Cluster(
            members=tuple(group),
            edges=tuple(sorted(edges.get(root, []), key=lambda e: -e[2])),
        )
        for root, group in sorted(members.items(), key=lambda item: item[1][0])
    ]
