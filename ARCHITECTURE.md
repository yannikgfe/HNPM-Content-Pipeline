# Architecture

What this system *is*. `DESIGN_PRINCIPLES.md` is the companion document: it states the rules this architecture follows and why deviating needs a reason. Read that one before changing anything structural; read this one to find your way around.

---

## 1. What the system does

A chain of independent transformations that turn design images and raw source content into reviewable website content. Every stage is a separate agent, every stage reads a file and writes a file.

```
design image ──► image_to_html     ──► <name>.html            (reference reconstruction)

design image ──► image_to_json     ──► structure.json  ──┐
                                                         │
source content ─► infer_structure  ──► structure.json  ──┤   same artifact,
                                   └─► structure_research.md  two routes into it
                                                         │
content folder ─► infos_from_content ─► infos.md  ───────┤   what is true,
                                                         │   next to where it goes
                                                         ▼
                                                [ copywriting agent ]  ── not built yet
                                                         │
                                                         ▼
                                                Website_Content.md
                                                         │
                                                         ▼
                                                [ html_from_markdown ] ── prompt exists,
                                                         │                agent doesn't
                                                         ▼
                                                Website_Content.html
```

`image_to_json` and `infer_structure` are interchangeable at that junction on purpose: use the first when a design exists and the structure is a fact to be read, the second when only content exists and the structure is a decision to be made. Both write the same validated shape, so the next stage does not care which ran.

Stages are connected by **files**, not by function calls. Any stage can be run alone, its output reviewed by a human, edited by hand, and fed into the next stage. That is what makes the pipeline resumable and debuggable.

---

## 2. The two layers

There are exactly two layers, and the dependency arrow only points one way.

```
┌──────────────────────────────────────────────────────────────┐
│  Code/Agents/<name>/                                          │
│                                                              │
│  agent.py      run(), main(), NAME, SUMMARY                   │
│  settings.py   only what differs from the core defaults       │
│  prompts/*.md  the prompts                                    │
│                                                              │
│  ← the only things that are specific to one capability        │
└───────────────────────────┬──────────────────────────────────┘
                            │ imports
                            ▼
┌──────────────────────────────────────────────────────────────┐
│  Code/core/                                                   │
│                                                              │
│  settings  client  prompts  artifacts  parsing  embeddings    │
│  schemas   errors  registry cli        base                   │
│                                                              │
│  ← everything that is the same for every agent                │
└──────────────────────────────────────────────────────────────┘
```

**`core` never imports an agent. Agents never import each other.** An agent is a composition of core functions plus its prompts; if you find yourself writing a helper in an agent that another agent could use, it belongs in `core`.

The reason this layer exists: before it, `image_to_html` and `infer_structure` each had their own `config.py` and `tools.py`. Roughly 70 % of `agent.py` and 40 % of `tools.py` was duplicated, and the two copies had already drifted apart in ways that produced a real bug (see §7).

---

## 3. Directory map

```
HNPM-Content-Pipeline/
├── ARCHITECTURE.md          this file — what the system is
├── DESIGN_PRINCIPLES.md     the binding rules
├── README.md                setup and how to run it
├── .env.example             every environment variable, documented
├── main.py                  entry point → Code.core.cli
│
├── Input/                   source content (read-only in the container)
├── Output/                  generated artifacts
├── files/                   working material: designs, site structure, drafts
│
└── Code/
    ├── core/                shared infrastructure  (§4)
    ├── api/                 HTTP layer over the agents  (§6a)
    ├── Agents/              one directory per capability  (§5)
    │   ├── image_to_html/
    │   ├── image_to_json/
    │   ├── infer_structure/
    │   └── infos_from_content/
    ├── prompts/
    │   ├── shared/          prompt fragments used by several agents  (§4)
    │   └── library/         prompts run by hand — not agents  (§8)
    ├── assets/              stylesheets and other static inputs
    ├── notebooks/           walkthroughs — documentation, not tests
    └── tests/               fast tests, no API key required  (§9)
```

---

## 4. The core layer

### `core/settings.py` — configuration

The only place that reads the environment. Loads a local `.env` (git-ignored) on import, without overriding real environment variables.

| Name | Purpose | Default |
|------|---------|---------|
| `ANTHROPIC_API_KEY` | Credential. Read via `api_key()` / `require_api_key()` at **call time**, never frozen at import. | — (required) |
| `INPUT_DIR` / `OUTPUT_DIR` | Where agents read and write. | `./Input`, `./Output` relative to the working directory |
| `HNPM_MODEL` | Model for the whole pipeline. | `claude-opus-4-8` |
| `HNPM_LOG_LEVEL` | Logging verbosity. | `INFO` |
| `HNPM_PROVENANCE` | Write `<artifact>.run.json`. | on |
| `ANTHROPIC_MAX_RETRIES` | SDK retry budget. | `3` |
| `ANTHROPIC_TIMEOUT_SECONDS` | Per-request timeout. | `600` |
| `HNPM_EMBEDDING_MODEL` | Sentence-transformer used for deduplication. | `paraphrase-multilingual-mpnet-base-v2` |
| `HNPM_MODEL_CACHE_DIR` | Where the embedding weights live. Must be set in the container, where they are baked in at build time. | the library default |

`ModelSpec(model, max_tokens, temperature)` is the frozen dataclass every agent declares. It carries the core defaults unless the agent overrides a field.

No path is ever derived by walking up from `__file__`. Falling back to the working directory rather than the repository layout is deliberate: the module must work when only `/input` and `/output` are mounted.

### `core/client.py` — the model call

**The only module in the codebase that imports `anthropic`.** One function:

```python
complete(spec, *, system, content, tools=None) -> ModelResponse
```

It owns four things no agent should re-implement:

1. **Retries and timeout**, configured on the SDK client.
2. **Truncation detection.** `stop_reason == "max_tokens"` raises `TruncatedResponseError` before the text reaches a parser. This matters because a cut-off HTML document still begins with `<!DOCTYPE html>` and a cut-off JSON block still looks like JSON — truncated output is *plausible*, which is exactly why it must be caught mechanically.
3. **Text extraction** from the content blocks.
4. **Token accounting**, exposed through `ModelResponse.provenance()`.

`web_search_tool(max_uses)` builds the server-side search tool definition. Server-side tools run inside the same turn, so using one does not make an agent agentic (see §10).

### `core/embeddings.py` — semantic similarity without a model call

**The only module that imports `sentence_transformers`**, for the same reason `client.py` is the only one that imports `anthropic`.

```python
embed(texts, *, model_name=None) -> np.ndarray      # normalised vectors
similarities(vectors) -> np.ndarray                 # cosine, as a dot product
cluster(vectors, *, threshold, max_size) -> list[Cluster]
```

`cluster()` takes vectors rather than texts so the grouping logic can be tested against hand-built vectors without loading a model. It is union-find over the pairs above the threshold, walked strongest-first, with a hard size ceiling — similarity is not transitive, and without the ceiling A~B~C~D chains into one group whose ends have nothing to do with each other. Every returned `Cluster` carries the pairs that built it, because the threshold is the one setting that has to be calibrated against real material.

This is the module that makes deduplication reproducible: same input, same model, same threshold, same clusters, no API key, no cost.

### `core/prompts.py` — prompt loading

```python
load(path, **variables) -> str
shared(name, **variables) -> str      # from Code/prompts/shared/
blueprint_schema() -> str             # the structure.json spec, types filled in
fingerprint(*prompts) -> str
```

Prompts are Markdown files. Variables are `{{name}}` placeholders substituted in a **single pass** — so a `{{…}}` sequence that happens to appear inside substituted source content is not substituted again.

Not `str.format()`: prompts and source content routinely contain JSON, CSS and code, whose braces `format()` would read as fields and choke on.

Three authoring mistakes fail loudly at load time rather than silently reaching the model: a missing file, a placeholder with no value, and a supplied variable the template never uses.

`Code/prompts/shared/` holds fragments more than one agent needs. `blueprint_schema()` is the one that matters today: it renders the `structure.json` spec with the allowed section types filled in from the enum, and both blueprint-producing agents inject it at a `{{blueprint_schema}}` placeholder. Prompts are code — baked into the image at build time — so resolving them relative to `__file__` is correct here; there is no mount to read them from.

`fingerprint()` is a short hash of the prompts used in a run. It goes into the provenance file, which is how you later tell whether a bad output came from a prompt change.

### `core/artifacts.py` — the filesystem boundary

The only module that touches the filesystem.

| Function | Role |
|----------|------|
| `resolve(path)` | Expand and absolutise. |
| `validate_input(path, *, formats, max_bytes, label)` | Existence, type, format, emptiness, size — **before** an API call is paid for. |
| `validate_input_dir(path, *, formats, max_documents, max_bytes, label)` | The same for a whole folder, checking every file it would use. Returns the documents in processing order. A folder with no usable file is an error, not an empty run. |
| `list_inputs(directory, formats)` | Usable files directly inside a folder, sorted. **Not recursive** — a sub-directory is how material is kept out of a run without a configuration flag. |
| `read_text(path)` | Read source content. |
| `image_block(path)` / `text_block(text)` | Build Messages API content blocks. |
| `default_output_path(source, suffix)` | `$OUTPUT_DIR/<stem><suffix>`. |
| `write_text` / `write_json` | Write an artifact, creating parents, plus provenance. |
| `provenance_path(artifact)` | `hero.html` → `hero.html.run.json`. |

Provenance is named after the artifact, not the directory: several agents write into a shared `$OUTPUT_DIR`, where a single `run.json` would be overwritten by whichever ran last.

### `core/parsing.py` — model output → payload

```python
extract_fenced_block(text, language) -> str
extract_html(text) -> str
```

Model output is untrusted input. Both functions parse defensively but **reject rather than guess**.

`extract_html` strips a code fence wherever it appears (not only at the start — anchoring the regex there was a bug that left the closing ` ``` ` in the output), seeks the first `<!doctype html>` or `<html`, drops trailing prose after `</html>`, and requires the closing tag to be present. That last check is the second line of defence against truncation, after the `stop_reason` check.

### `core/schemas.py` — the single source of truth

Pydantic models for every artifact that moves between stages.

```
SectionType  (enum)  Hero Banner · Text Section · Cards · FAQ
Section              section_name, section_type, generation_guidance, structure
Page                 page_name, source_summary, sections[≥1]
Blueprint            Page[≥1]                      ← structure.json
```

Two functions carry the whole rule:

```python
parse_blueprint(json_text) -> list[dict]   # validate model output
section_type_rule() -> str                 # the same values, formatted for a prompt
```

`section_type_rule()` is what makes this a *single* source of truth rather than a second one. The prompt does not list the allowed section types; it has a `{{section_types}}` placeholder that is filled from the enum. Adding a section type is one edit in one file.

`extra="forbid"` on the models means an invented key is an error, not silently accepted data.

Validation returns plain dicts, not model instances: the artifact on disk is the interface between stages, so the models are the guard, not the currency.

### `core/errors.py` — the error taxonomy

```
PipelineError
├── ConfigError            (RuntimeError)  operator must fix: missing key, bad setting
├── InputError             (ValueError)    unusable input artifact
│   └── InputNotFoundError (FileNotFoundError)
└── ModelOutputError       (RuntimeError)  model answered, answer is not usable
    └── TruncatedResponseError             hit max_tokens — incomplete, not just wrong
```

Each type also inherits from the builtin a caller would naturally catch, so code written against plain `ValueError` / `RuntimeError` keeps working. `TruncatedResponseError` is separate because its fix is different: raise `max_tokens` or shrink the input, rather than tune the prompt.

### `core/registry.py` + `core/cli.py` — discovery and the command line

`registry.available()` scans `Code.Agents` for subpackages containing an `agent` module. There is no list of agents anywhere; adding a directory is enough.

`cli.main()` provides `list` and `run <agent> <args…>`, delegating to the agent's own `main(argv)`. `cli.execute(action)` is the shared error handling every agent CLI uses: configure logging, run, print output paths to **stdout**, print errors to **stderr**, exit 1 on a `PipelineError`. Keeping paths on stdout alone is what makes a CLI call pipeable.

### `core/base.py` — the contract

A `Protocol` documenting what a valid agent module exposes: `NAME`, `SUMMARY`, `IO`, `run(...)`, `main(argv)`. It is documentation with teeth — `Code/tests/test_agents.py` asserts it for every discovered agent.

`IO` is an `IOSpec`: accepted formats, size cap, whether the *input* is a file or a directory (and how many documents at most), whether the output path is a file or a directory, and which artifacts get written. It exists because `run()` signatures are only *nearly* uniform — every agent takes an input path and an optional output path, but for `image_to_html` that output is a file and for the others a directory, and they return different numbers of artifacts. The CLI never needed that stated, since each agent parses its own arguments; a caller that does not know the agent in advance does.

Two helpers make the contract usable by generic callers:

```python
invoke(module, input_path, output_path) -> list[Path]   # call any agent, normalise the result
describe(module) -> dict                                # name, summary, IO — for `list` and GET /agents
```

---

## 5. Anatomy of an agent

```
Code/Agents/<name>/
├── agent.py        NAME, SUMMARY, run(...), main(argv)
├── settings.py     ONLY what differs from core defaults
├── prompts/
│   ├── system.md
│   └── user.md
├── doc.md          what · how · why · limitations
├── __init__.py     re-exports run, NAME, SUMMARY
└── __main__.py     enables `python -m Code.Agents.<name>`
```

`run()` is always the same five moves:

```python
def run(source, output=None):
    path = artifacts.resolve(source)
    artifacts.validate_input(path, formats=..., max_bytes=...)   # 1. fail before paying

    system = prompts.load(settings.PROMPTS_DIR / "system.md")    # 2. build the prompt
    user   = prompts.load(settings.PROMPTS_DIR / "user.md", ...)

    response = client.complete(settings.MODEL, system=system, content=...)  # 3. one call

    payload = parsing.extract_html(response.text)                # 4. parse and validate
    #  or:   schemas.parse_blueprint(parsing.extract_fenced_block(...))

    return artifacts.write_text(payload, out, provenance=response.provenance(...))  # 5. write
```

Everything else — retries, truncation, logging, tokens, provenance — happens inside those core calls.

### The four agents today

| | `image_to_html` | `image_to_json` | `infer_structure` | `infos_from_content` |
|---|---|---|---|---|
| **Input** | image, ≤ 5 MB | image, ≤ 5 MB | `.md .markdown .txt`, ≤ 1 MB | **a folder** of `.md .markdown .txt`, ≤ 50 files |
| **Output** | `$OUTPUT_DIR/<stem>.html` | `$OUTPUT_DIR/<stem>/structure.json` | `$OUTPUT_DIR/<stem>/structure.json` + `structure_research.md` | `$OUTPUT_DIR/<name>/infos.md` + `infos/*.json`, `clusters.json`, `merged.json` |
| **Model** | Opus, 32 000 tok, temp 0.2 | Opus, 16 000 tok, temp 0.2 | Opus, 16 000 tok, temp 0.3 | Opus, temp 0.0 — 16 000 tok extracting, 2 000 merging |
| **Calls** | one | one | one | one per document + one per duplicate cluster |
| **Tools** | none | none | server-side `web_search`, max 5 uses | none — but a local embedding model |
| **Prompts** | `system`, `user` | `system` ← `task_rules` ← shared schema, `user` | `system` ← `task_rules` ← shared schema, `user` | `extract_system` ← `extract_task_rules`, `merge_system` ← `merge_task_rules`, one `user` each |
| **Validation** | `parsing.extract_html` | `schemas.parse_blueprint` | `schemas.parse_blueprint` | `schemas.parse_extracted_infos`, `parse_merged_text` |

The two blueprint agents produce the same artifact from different inputs. `infos_from_content` is the odd one out in three ways, all of them documented in its `doc.md`: it reads a directory rather than a file, it makes many calls rather than one, and it is the reason `core/embeddings.py` and the project's `torch` dependency exist.

The two blueprint agents produce the same artifact from different inputs. Their prompts are layered the same way — `task_rules.md` holds the binding rules and inlines `Code/prompts/shared/blueprint_schema.md` at `{{blueprint_schema}}`; `system.md` inlines the rules at `{{task_rules}}`. Neither describes the schema itself, and a contract test fails if one starts to.

Temperature is the visible difference between them: `image_to_json` extracts a structure that is already there (0.2), `infer_structure` decides one that isn't (0.3).

---

## 6. What happens during a run

```
CLI / notebook / orchestrator
        │
        ▼
 agent.run(input, output?)
        │
        ├─► artifacts.validate_input        ── no API call yet; a bad input is free
        │
        ├─► prompts.load × n                ── {{placeholders}} resolved or it raises
        │       └─ schemas.section_type_rule()   (where a schema is involved)
        │
        ├─► client.complete
        │       ├─ settings.require_api_key()
        │       ├─ Anthropic(max_retries, timeout)
        │       ├─ messages.create(...)
        │       ├─ stop_reason == max_tokens  ─► TruncatedResponseError
        │       └─ ModelResponse(text, tokens, model, stop_reason)
        │
        ├─► parsing.*                       ── strip fences, locate the payload
        ├─► schemas.parse_blueprint         ── structured artifacts only
        │
        └─► artifacts.write_*
                ├─ <artifact>
                └─ <artifact>.run.json      ── model, stop_reason, tokens,
                                               timestamp, source, prompt fingerprint
```

Failure is loud at every boundary. Nothing partial is ever written: validation happens before the write, not after.

Logs go to stderr, output paths to stdout:

```bash
uv run python main.py run image_to_html files/hero.png 2>/dev/null
```

---

## 6a. The HTTP API

`Code/api/` serves the same agents over HTTP. It is a **layer on top of `core`, not beside it**: every request ends in the same `base.invoke()` the CLI uses, so there is no second code path that can behave differently.

```
Code/api/
├── app.py       the FastAPI app and its routes
├── jobs.py      the job store — runs execute off the request thread
├── paths.py     containment: request strings → paths inside the mounts
├── models.py    request/response bodies (Pydantic → automatic OpenAPI)
└── __main__.py  `python -m Code.api`
```

### Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/health` | Liveness, discovered agents, whether the API key is configured. |
| `GET` | `/agents` | Every agent with its `IOSpec` — formats, size cap, output kind, artifacts. |
| `GET` | `/agents/{agent}` | One agent. |
| `POST` | `/agents/{agent}/runs` | Queue a run. `202` + run id + `Location` header. |
| `GET` | `/runs` | Recent runs, filterable by agent. |
| `GET` | `/runs/{run_id}` | Status, artifacts, error. |

Interactive documentation is generated by FastAPI at `/docs`; the schema is at `/openapi.json`.

### Asynchronous by default

An agent call takes roughly one to three minutes. That is long enough that a synchronous request would be at the mercy of every proxy and client timeout between caller and server, so `POST` queues the run and returns immediately:

```
POST /agents/image_to_json/runs
{ "input": "designs/oem.png", "output": "oem/Structure" }
    │
    ▼  202 Accepted, Location: /runs/2f9c…
{ "id": "2f9c…", "status": "queued", … }
    │
    ▼  poll
GET /runs/2f9c…
{ "status": "succeeded", "artifacts": ["oem/Structure/structure.json"] }
```

The job store is in-process and in-memory. That is the honest scope: the container is stateless by design (§13 of the principles), and job history is not an artifact — the artifacts are on disk with their provenance files. A restart loses the *status* of a run, never its output. Replacing the store with Redis or a table is a change to `jobs.py` alone.

Runs execute on a small thread pool (`HNPM_API_WORKERS`, default 2). The work is a blocking HTTP call to Anthropic, so threads are the right primitive; the limit exists to bound concurrent API spend, not CPU.

### Paths, not uploads

Input and output are **paths relative to the mounts**: `input` under `INPUT_DIR`, `output` under `OUTPUT_DIR`. This matches the container model exactly — the API sees the same two volumes every other entry point sees, and no artifact is duplicated through an upload.

The cost of that choice is that request strings become filesystem paths, which makes traversal the single most important thing to get right. Everything from a request goes through `paths.py`, which:

- rejects absolute paths,
- resolves the path (**following symlinks**) and requires the result to be inside the mount, so a link inside `INPUT_DIR` pointing at `/etc/passwd` is rejected too,
- reports artifacts relative to `OUTPUT_DIR`, and rewrites error details to the caller's own path, so no response leaks the server's layout.

Each of those has a test in `Code/tests/test_api.py`, including the symlink case.

### Status codes

| Code | When |
|------|------|
| `202` | Run queued. |
| `400` | Path escapes a mount, unsupported format, input too large. |
| `404` | Unknown agent, unknown run, input file missing. |
| `422` | Malformed body (FastAPI/Pydantic; `extra="forbid"` catches typo'd fields). |
| `503` | `ANTHROPIC_API_KEY` not configured on the server. |

Validation happens **before** queueing, so a bad request fails immediately instead of becoming a job the caller has to poll to discover was doomed. Once a run is queued, agent failures are *data*, not HTTP errors: the run ends as `status: "failed"` with `error_type` (e.g. `TruncatedResponseError`) so a client can branch without parsing prose.

### Not implemented

No authentication, no rate limiting, no CORS configuration, no TLS. The service assumes it sits behind something that provides them, on a trusted network. Anything else must be decided before it is exposed publicly — see §12.

## 7. Why it looks like this

The decisions worth not re-litigating. Per-agent rationale lives in each `doc.md`.

**A core layer, at two agents.** Duplication was already measurable and had already caused a bug. The cost of extracting it grows with every agent added; the cost of *not* extracting it grows faster.

**The API is a layer, not a rewrite.** Adding HTTP did not change a single agent beyond declaring its `IO`. `POST /agents/x/runs` and `python -m Code.Agents.x` reach the same `base.invoke()`, which is the only reason the two can't drift in behaviour.

**Modules, not classes.** An agent is a Python module with four names in it. A base class would add an inheritance hierarchy for a `run()` that takes different arguments per agent anyway. The `Protocol` in `base.py` gives the same guarantee without the ceremony, and the contract test enforces it.

**Schemas in code, quoted by prompts.** The blueprint schema used to exist three times: a Python validator, this agent's prompt, and the `image_to_json` prompt. They drifted — the validator required `"Benefit Cards"` while the prompt demanded `"Cards"`, so **every blueprint containing a cards section was rejected after the API call had already been paid for.** Now the prompt has a placeholder and the enum is the only definition.

**Prompts as Markdown, one convention.** The `image_to_html` system prompt used to be a single escaped 2 400-character JSON string with an empty `prompts/` directory next to it. It was unreadable in a diff and unsafe for a non-engineer to edit — the opposite of "prompts are data, editable by anyone".

**`stop_reason` is checked centrally.** Any agent that forgets is a silently truncated artifact, and truncated output is plausible enough to pass a casual review. The check cannot be forgotten if no agent makes the call itself.

**Provenance on every artifact.** With four chained stages, "which stage produced this nonsense, under which prompt?" is otherwise unanswerable. A `.run.json` costs nothing and answers it.

**Output never defaults next to the input.** `/input` is read-only in the container, and the previous default silently overwrote reviewed `structure.json` files in `files/site_structure/` on every test run.

**`Code/Agents/` stays capitalised.** PEP 8 would prefer lowercase, but renaming on a case-insensitive filesystem is a two-step dance in git and breaks every import and notebook for a purely cosmetic gain.

---

## 8. What is *not* an agent

`Code/prompts/library/` holds prompts that are run by hand — pasted into Claude Code or a chat. They have no `run()`, no validation and no CLI.

They live outside `Code/Agents/` on purpose: a directory there that contains only a prompt *looks* like an agent and is not one. That ambiguity is what the separation removes. `Code/prompts/library/README.md` lists what is there and how to promote one to a real agent — `image_to_json` came from there.

`Code/prompts/shared/` is a different thing entirely: prompt *fragments* that belong to the agents and are loaded by `core.prompts.shared()`. Nothing there is run by hand.

`Code/assets/` holds static inputs those prompts reference, such as `hnpm_stylesheet.css`.

---

## 9. Testing

`Code/tests/` runs in under a second, needs no API key, and costs nothing.

| File | Covers |
|------|--------|
| `test_parsing.py` | Fence stripping, preambles, trailing prose, truncated HTML, missing blocks. |
| `test_schemas.py` | Valid blueprints, unknown section types, missing keys, malformed JSON — including a regression test for the `Cards` drift. |
| `test_prompts.py` | Placeholder substitution, JSON braces left alone, no re-substitution, loud failures. |
| `test_artifacts.py` | Input validation, image encoding, writing, provenance naming. |
| `test_agents.py` | **The contract**: every discovered agent has `NAME`/`SUMMARY`/`IO`/`run`/`main`, every one of its prompt files renders, and any blueprint prompt injects the schema instead of restating it. |
| `test_embeddings.py` | Clustering against hand-built vectors — thresholds, the size cap, determinism, ordering. No model is loaded. |
| `test_infos_from_content.py` | The four phases end to end with a stubbed model and stubbed vectors: every item survives, a cluster becomes one entry, a failed merge degrades instead of losing information, a failed extraction aborts. |
| `test_api.py` | Discovery, validation before queueing, the job lifecycle, and **path containment** — traversal, absolute paths, symlink escape, and no server paths in responses. A stub agent stands in for the model call. |

`test_agents.py` is the one that pays off as agents accumulate: a new agent that forgets half the contract, or a prompt whose placeholder no longer resolves, fails here rather than in production.

`Code/notebooks/` holds a walkthrough per agent. They are documentation — they explain and demonstrate each step, with the live API call behind a `RUN_LIVE` flag. They are explicitly **not** the test suite, because a notebook does not fail a build.

---

## 10. Deliberate non-goals

Named so nobody adds them out of habit:

- **No agentic loop.** These are deterministic single-turn transformations. Planner/executor, reflection loops and client-side tool loops need a justification in `doc.md`. Server-side tools like `web_search` do not count — they run inside the same turn.
- **No memory abstraction.** State is the artifacts on disk. `structure.json` *is* the memory between stages, and it is reviewable.
- **No agent framework dependency.** The runtime is `anthropic` + `pydantic` + `python-dotenv` + `numpy` + `sentence-transformers`. Nothing here needs an orchestration library. The last of those is the one heavy dependency, and it pulls in `torch`: it buys reproducible semantic deduplication without a second provider or a second API key, and nothing else in the project may reach for it.
- **No client-side tool layer yet.** `core.client` can pass tools through; no agent currently defines one. If model-callable tools appear, they get their own `core/tools.py` — a name deliberately left free, since the old per-agent `tools.py` meant "pipeline helpers", not tools in the agent sense.

---

## 11. Adding an agent

1. `mkdir Code/Agents/<name>` and copy the shape of `image_to_html`.
2. `settings.py`: declare a `ModelSpec` and only the limits that differ from core. In `agent.py`, declare `IO = base.IOSpec(...)` — that is what makes the agent appear in `GET /agents` and callable over HTTP without any API change.
3. `prompts/system.md` and `prompts/user.md`. If the artifact has a schema, add it to `core/schemas.py` and reference it through a `{{placeholder}}` — never restate it in the prompt.
4. `agent.py`: `NAME`, `SUMMARY`, `run()` composing core, `main()` delegating to `cli.execute`.
5. `__init__.py`, `__main__.py`, `doc.md` (what · how · **why** · limitations).
6. `uv run pytest` — `test_agents.py` picks the agent up automatically and checks the contract.

There is no registry to edit and no other agent to touch.

---

## 12. Known gaps

| Gap | Why it is still open |
|-----|----------------------|
| **No orchestrator.** `main.py` runs one agent at a time; the multi-stage pipeline exists only as a diagram. | The wiring should be designed against three real stages, not two. `registry.py` and the generic CLI are the groundwork. |
| **`Section.structure` is an untyped dict.** The per-type shape (hero vs. FAQ) is described in the prompt but not enforced. | Worth a discriminated union as soon as a downstream agent depends on those fields. |
| **No overwrite protection.** Artifacts are written unconditionally. | Acceptable while `$OUTPUT_DIR` is the default target; revisit when agents write into `files/site_structure/` routinely. |
| **No Dockerfile.** Principle 13 describes the target, nothing builds it yet. | The code now satisfies the constraints (env-based paths and secrets, no writes outside the output directory), so this is packaging work, not redesign. |
| **The API has no auth, rate limiting, CORS or TLS.** | Deliberate for an internal service behind a reverse proxy. All four are decisions about the deployment, and guessing at them now would bake in the wrong ones. Must be settled before the API is reachable from outside a trusted network. |
| **Job state is lost on restart.** | In-memory by design while the pipeline is single-instance. Artifacts and their provenance survive; only run *status* does not. `jobs.py` is the only file a durable store would touch. |
| **One prompt-library entry unbuilt.** `html_from_markdown`. | The obvious next agent: both sides are files and the styling is fixed. |
| **No copywriting agent.** `structure.json` has two producers and no consumer yet. | It is the stage that turns the blueprint into `Website_Content.md`, and the first one where higher temperature is correct. |
