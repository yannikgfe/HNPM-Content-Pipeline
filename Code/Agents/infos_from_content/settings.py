"""Settings for the infos-from-content agent — only what differs from core defaults."""

from __future__ import annotations

from pathlib import Path

from Code.core.settings import ModelSpec

# Temperature 0.0 for both steps: taking the tone off a document and merging
# duplicates are extraction tasks. Variation here is not creativity, it is
# information appearing or disappearing between two runs.
EXTRACT_MODEL = ModelSpec(max_tokens=16_000, temperature=0.0)

# Merging a handful of bullet points into one needs a fraction of the budget.
# A separate spec rather than one shared ceiling: `max_tokens` is what turns a
# too-long answer into a loud failure instead of a silent truncation, so it
# should sit close to the expected size of each answer.
MERGE_MODEL = ModelSpec(max_tokens=2_000, temperature=0.0)

SUPPORTED_FORMATS = (".md", ".markdown", ".txt")
MAX_DOCUMENT_BYTES = 1 * 1024 * 1024
# Cost ceiling: this agent makes one call per document, so the number of files
# is the number of calls.
MAX_DOCUMENTS = 50

# --- Deduplication --------------------------------------------------------
# The one setting that has to be calibrated against real material. Too high and
# duplicates survive; too low and different statements are fused — the more
# expensive error, because it destroys information rather than repeating it.
# `clusters.json` is what you calibrate against.
SIMILARITY_THRESHOLD = 0.80

# Similarity is not transitive: A~B and B~C without A~C still chain into one
# group. This caps how far such a chain can drift.
MAX_CLUSTER_SIZE = 8

# --- Concurrency ----------------------------------------------------------
# The work is a blocking HTTP call, so threads are the right primitive. The
# limit bounds concurrent API spend, not CPU.
EXTRACT_MAX_WORKERS = 4
MERGE_MAX_WORKERS = 4

# --- Artifacts ------------------------------------------------------------
INFOS_DIR_NAME = "infos"
CLUSTERS_NAME = "clusters.json"
MERGED_NAME = "merged.json"
RESULT_NAME = "infos.md"

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
