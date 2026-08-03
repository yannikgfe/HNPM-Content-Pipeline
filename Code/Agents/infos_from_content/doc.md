# infos_from_content agent

## What it does

Takes a **folder** of source documents (`.md`, `.markdown`, `.txt`) — briefings, existing pages, notes — and consolidates the information in them into one Markdown list. It takes the tone off each document, finds the statements that say the same thing, merges those without losing anything, and writes the result.

It answers one question: *what do we know about this topic, from all the material, without duplication and without loss?* Not how it should be phrased, and not how the page should be structured — those are other agents' jobs.

| File | Content |
|------|---------|
| `infos/<stem>.json` | What was extracted from each document, with ids and source sections. |
| `clusters.json` | What the similarity measurement did: every group, every pair, every score. |
| `merged.json` | The final information set, each entry with the source items it came from. |
| `infos.md` | **The result.** A flat list of bullet points with their source documents. |
| `infos.md.run.json` | Provenance: totals over every call, plus the embedding model and threshold. |

## How it works

Four phases. Two call the model once per unit of work; two do not call it at all.

```
source folder (not recursive)
    │
    ▼
core.artifacts.validate_input_dir   ── every file checked before the first is paid for
    │
    │  ══ Phase 1: extract ══════════ one call per document, in parallel
    ▼
core.client.complete × N            ── prompts/extract_*.md, temperature 0.0
core.schemas.parse_extracted_infos  ── Pydantic, extra="forbid"
    │                                  → infos/<stem>.json
    │
    │  ══ Phase 2: deduplicate ══════ no model, no API key, deterministic
    ▼
core.embeddings.embed               ── local sentence-transformer
core.embeddings.cluster             ── cosine ≥ threshold, union-find, size cap
    │                                  → clusters.json
    │
    │  ══ Phase 3: merge ════════════ one call per cluster of >1 item, in parallel
    ▼
core.client.complete × M            ── prompts/merge_*.md, temperature 0.0
core.schemas.parse_merged_text         singletons pass through without a call
    │                                  → merged.json
    │
    │  ══ Phase 4: render ═══════════ no model
    ▼
agent.render                        ── → infos.md
```

### File layout

| File | Role |
|------|------|
| `agent.py` | `run()`, the four phases, and the CLI. Composes `Code.core`, nothing else. |
| `settings.py` | Model specs, formats, limits, similarity threshold, concurrency, artifact names. |
| `prompts/extract_system.md` | Role framing for phase 1; inlines the rules at `{{task_rules}}`. |
| `prompts/extract_task_rules.md` | What counts as tone, what counts as information, what to ignore. |
| `prompts/extract_user.md` | The message template around one source document. |
| `prompts/merge_system.md` | Role framing for phase 3; inlines the rules at `{{task_rules}}`. |
| `prompts/merge_task_rules.md` | Lose nothing, add nothing, do not concatenate, keep contradictions. |
| `prompts/merge_user.md` | The message template around one cluster. |

### Public API

```python
from Code.Agents.infos_from_content import run

paths = run("Input/Content")                       # → $OUTPUT_DIR/Content/
paths = run("Input/Content", "Output/oem/Infos")   # the result is paths[-1]
```

### CLI

```bash
uv run python -m Code.Agents.infos_from_content Input/Content -o Output/oem
```

Requires `ANTHROPIC_API_KEY`. The first run downloads the embedding model (~1.1 GB) into the local cache; in a container the weights must be baked in at build time and `HNPM_MODEL_CACHE_DIR` must point at them.

## Why it's built this way

**Phase 1 takes the tone off; it does not make the information atomic.** The obvious alternative — force every bullet point down to a single fact — would make phase 2 measure much more precisely, because two atoms either say the same thing or they do not. It was rejected because splitting is a decision about what belongs together, and that decision is the next stage's job, not this one's. The price is real and it is in the limitations below: overlapping-but-not-equal points both survive, so a duplicated fact can live on *inside* two entries. That is the cheaper error. A surviving duplicate is visible and fixable while writing; a wrongly fused statement is gone.

**Phase 2 is not an LLM.** Deciding whether two statements say the same thing is a measurement, and a measurement must be reproducible. Same input, same model, same threshold, same clusters — every time, for free, without an API key. Asking the model instead would make the result vary between runs for no gain, and it would cost O(n²) comparisons or one enormous context.

**Local embeddings, not a hosted embedding API.** Anthropic has no embedding endpoint, so this needed a second source of vectors. A hosted one would mean a second API key, a second provider seeing the source material, and a network dependency in the middle of a deterministic step. `sentence-transformers` pulls in `torch`, which is by far the heaviest thing in this project — that is the price, and it is paid once at build time rather than on every run.

**`cluster()` takes vectors, not texts.** The vector supplier is a library call; the grouping is the logic that can be wrong. Splitting them is what lets `Code/tests/test_embeddings.py` test the interesting half against hand-built vectors, in milliseconds, without downloading a model.

**Union-find with a size cap.** Similarity is not transitive: A~B and B~C without A~C still land in one group, and on a long list those chains drift. The pairs are walked strongest-first so the cap drops the weakest links rather than whichever came first, and `clusters.json` keeps every pair score so the drift is visible at review instead of hidden inside a merged sentence.

**One call per cluster, not one call for all of them.** A merge must lose nothing. Putting every cluster in one call means a long output, and a long output under pressure is where a model starts abbreviating — precisely the failure this agent cannot afford. Singletons, the common case, cost nothing at all.

**A failed merge degrades; a failed extraction aborts.** They are treated differently on purpose. If a merge fails, its members are written out unmerged and marked `merge_failed` — the cluster is lost, the information is not. If an extraction fails, there is nothing to fall back on: skipping the document would silently drop everything it knows, and the result would give no hint that it is incomplete. Loud failure is the only honest option there.

**Phase 4 does not call the model.** A closing "write this up nicely" call is exactly where information disappears quietly. What is in `merged.json` is what is in `infos.md`.

**A flat list, in order of first appearance.** Headings per source document break on merged entries, which belong to several. Thematic grouping would need either a second level of clustering or another model call, and would mean this agent decides what belongs together — the same line it does not cross in phase 1.

**Not recursive.** A sub-directory is how material is kept out of a run: `Input/Keywords/` sits next to `Input/Content/`, not inside it. A keyword list is a file but not an information source, and separating them in the filesystem needs no configuration and is visible at a glance.

**Many calls, still not an agentic loop.** Design Principle 17 forbids planner/executor and reflection loops — a control flow the *model* decides. Here the number of calls follows from the data: one per document, one per cluster. It is fixed before the first call is made, and the intermediate results are on disk. This is a map/reduce, and Principle 8 is satisfied inside the agent rather than only between agents.

**Temperature 0.0 for both steps.** Taking the tone off and merging duplicates are extraction tasks. Variation here is not creativity, it is information appearing and disappearing between two runs.

**Separate `max_tokens` for merge (2 000) and extraction (16 000).** `max_tokens` is what turns a too-long answer into a loud `TruncatedResponseError` instead of a silent truncation, so it should sit close to the expected size of each answer rather than at one shared ceiling.

## Limitations

- **The threshold is a setting, not a truth.** `SIMILARITY_THRESHOLD = 0.80` is a starting value that has not yet been calibrated against real material. Too high and duplicates survive; too low and different statements are fused — the more expensive error. `clusters.json` is what you calibrate against; in doubt, go higher.
- **Partial overlaps are not detected.** Because the bullet points are not atomic, similarity is measured on whole points. A fact sitting inside two otherwise different points stays duplicated. Deliberate — see above.
- **"Tone" is a judgement, not a measurement.** Where the line runs between advertising language and statement is decided by the model. `infos/<stem>.json` is where you check it.
- **"Loses nothing" is a prompt rule, not a guarantee.** Only the provenance is machine-checkable, not the content. `merged.json` keeps the source ids so every merge can be read against its inputs.
- **Text only.** No PDFs, no images, no `.docx`. Conversion is a separate step.
- **Cost scales with the material**: N documents + M clusters. `MAX_DOCUMENTS` is the only hard ceiling.
- **The embedding model is a ~1.1 GB download** on first use, and `torch` is a large install. Both are one-time costs, but they are the reason this project is no longer dependency-light.
- **No overwrite protection**, as with every agent.
