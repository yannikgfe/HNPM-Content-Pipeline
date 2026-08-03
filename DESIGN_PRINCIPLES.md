# Design Principles

How the HNPM Content Pipeline and its components are built. These are rules, not suggestions — deviate only with a written reason in the module's `doc.md`.

For the system as it actually stands — module reference, agent contract, the flow of a run, how to add an agent — see [`ARCHITECTURE.md`](ARCHITECTURE.md).

## 1. There is a shared core, and agents compose it

Everything that is not specific to one capability lives in `Code/core/` and is written exactly once:

| Module | Owns |
|--------|------|
| `settings.py` | Environment-driven config, model defaults, paths, secrets. |
| `client.py` | The model call: retries, timeout, truncation detection, token accounting. |
| `prompts.py` | Loading and rendering prompt files. |
| `artifacts.py` | Validating inputs, building content blocks, writing outputs and provenance. |
| `parsing.py` | Turning raw model text into a payload. |
| `schemas.py` | The one definition of every artifact schema. |
| `errors.py` | The exception types agents raise. |
| `registry.py` | Finding agents by name. |
| `cli.py` | The generic command line and shared error handling. |
| `base.py` | The contract an agent module fulfils. |

If two agents need the same helper, it belongs in `core/`. Copying it is how the first version of this codebase ended up with two near-identical `tools.py` files that had already drifted apart.

## 2. Everything is an agent module

Each capability is one directory under `Code/Agents/<name>/` with a fixed layout:

| File | Role |
|------|------|
| `agent.py` | `NAME`, `SUMMARY`, `IO`, `run(...)`, `main(argv)`. Composes `Code.core`. |
| `settings.py` | Only what differs from the core defaults. |
| `prompts/*.md` | System prompt, user message, task rules. Shared fragments come from `Code/prompts/shared/`. |
| `doc.md` | What it does, how it works, why it's built that way, limitations. |
| `__init__.py` | Re-exports `run`, `NAME`, `SUMMARY`. |
| `__main__.py` | Makes `python -m Code.Agents.<name>` work. |

Adding an agent means creating a directory, never editing another agent and never editing a registry list — `core/registry.py` discovers it.

A directory that only contains a prompt is **not** an agent. Those live in `Code/prompts/library/`.

## 3. One agent, one job

An agent takes an input, produces an output, and does nothing else. Content writing, SEO/GEO review, structure inference, and image analysis are separate agents — they do not know about each other. If a description needs the word "and", it's two agents.

## 4. Prompts are Markdown files

The system prompt is the most-tuned artifact in an LLM pipeline. It lives in `prompts/*.md` so it can be iterated by anyone, diffed cleanly, and reviewed in a PR. Never build prompts by string-concatenation in Python, and never store prompt text inside JSON — an escaped 2 400-character single-line string is not "editable by anyone", it is the problem this rule exists to prevent.

Variables are `{{name}}` placeholders, substituted by `core.prompts.load`. Never `str.format()`: source content routinely contains braces that `format()` reads as fields.

## 5. Every schema is defined once

`Code/core/schemas.py` is the single source of truth for every artifact that moves between stages. Prompts quote those definitions through a placeholder; they never restate them. A prompt and a validator that describe the same schema independently *will* drift — ours did, and every blueprint containing a cards section was rejected because of it.

When several agents produce the same artifact, the prompt text describing it lives once in `Code/prompts/shared/` and is injected via `core.prompts.shared()`. `Code/tests/test_agents.py` fails if an agent starts describing a shared schema itself.

## 6. No agent imports `anthropic`

The only module that talks to the SDK is `core/client.py`. Retry policy, timeouts, the `stop_reason` check and token logging are therefore defined once. Changing the model family for the whole pipeline is one line in `core/settings.py` (or the `HNPM_MODEL` env var).

## 7. Composition happens outside the agents

The pipeline is a thin orchestrator that calls `run()` on each agent in sequence and passes files between them. Agents never import each other. Replacing one stage means changing one line in the orchestrator.

## 8. Files are the interface

Stages communicate through files with defined formats, not in-memory objects:

```
image ──► structure.json ──► Website_Content.md ──► Website_Content.seo.md
```

Every intermediate is a human-readable artifact a reviewer can open, edit, and re-feed into the next stage. This makes the pipeline resumable, debuggable, and partially runnable by hand.

## 9. Validate at the boundary, fail loudly

Check inputs before spending an API call (existence, format, size). Check model output before writing it (is it actually HTML? does it match the schema?). Raise a specific exception with the offending value — never write a broken artifact and never silently continue with a default.

Model output is untrusted input. Parse defensively (strip code fences, seek the real payload) but reject rather than guess.

**`stop_reason == "max_tokens"` is an error, not a result.** A truncated HTML document still starts with `<!DOCTYPE html>` and a truncated JSON block still looks like JSON at the top. `core/client.py` raises `TruncatedResponseError` before any of it reaches disk.

## 10. Every run leaves a trace

Logs go to stderr via `logging`; stdout carries only output paths, so a CLI call stays pipeable. Every artifact is accompanied by a `<artifact>.run.json` recording model, `stop_reason`, token counts, timestamp, source path and prompt fingerprint. When a four-stage pipeline produces a bad result, this is how you find out which stage and which prompt version produced it.

## 11. Deterministic where it can be

Low temperature for reconstruction and extraction tasks; higher only where creative variation is the point (content writing). Same input, same config, same output — as far as the model allows.

## 12. Self-contained outputs

Generated HTML has inline CSS, no CDN links, no external scripts, no remote image URLs. Generated Markdown has no external includes. An output artifact must be complete and portable on its own — and inventing external URLs is a hallucination risk.

## 13. Runs in Docker; only Input and Output are mounted

This is the hard constraint that shapes everything above.

- **Two mounts, nothing else.** `/input` (read-only) and `/output` (writable). No source mounts, no config mounts, no cache mounts.
- **Paths come from the environment**, never from the repo layout. `core/settings.py` reads `INPUT_DIR`/`OUTPUT_DIR` and falls back to `./Input` and `./Output` relative to the working directory for local runs. Never derive paths by walking up from `__file__` — a module that only works when the repo is checked out is broken.
- **Secrets come from the environment** (`ANTHROPIC_API_KEY`), never from a file in the image, never committed. A local `.env` is loaded by `core/settings.py` and is git-ignored.
- **Nothing is written outside `/output`.** No temp files in the working dir, no logs to disk, no writes into `/input`. This is why no agent defaults to writing next to its input.
- **The image is immutable and reproducible.** Code, prompts, and dependencies are baked in at build time with pinned versions. Changing a prompt means a rebuild.
- **The container is stateless.** No state survives a run. Everything needed for the next run is in `/output`.
- **Non-root user, no host assumptions.** No hard-coded UIDs, no macOS-only paths, no assumptions about who owns the mounted directories.

## 14. Every agent runs standalone

Each agent has a CLI and can be invoked alone against a single input file — inside or outside the container. This is how you debug one stage without running the whole pipeline. The orchestrator is a convenience, not a requirement.

```bash
python -m Code.Agents.image_to_html files/hero.png     # one agent
python main.py list                                    # what exists
python main.py run infer_structure Input/briefing.md   # via the generic CLI
```

## 14a. Every entry point goes through the same call

CLI, notebook and HTTP API all end in `core.base.invoke()`. An entry point may translate arguments and shape a response; it may not contain agent logic, its own validation rules, or its own error handling. Two code paths to the same agent are two behaviours waiting to diverge.

This is why the agent contract carries `IO`: a caller that does not know the agent in advance — the API, a future orchestrator — needs the input formats, size cap and output shape stated, not inferred. Declaring `IO` is what makes a new agent appear in `GET /agents` without touching the API.

## 15. Every agent is tested without an API key

`Code/tests/` holds tests that run in under a second and cost nothing: input validation, output parsing, schema validation, prompt rendering, and the agent contract itself. Notebooks in `Code/notebooks/` are documentation and walkthroughs — they are not the test suite, because they do not fail a build.

A live test that hits the API is marked `@pytest.mark.live` and is not part of the default run.

## 16. Document the why, not the what

`doc.md` explains the decisions a future reader would otherwise re-litigate: why this model, why not an agentic loop, why this temperature, what the known limitations are. Code comments state constraints the code can't show — nothing else.

## 17. No agentic loop until the task needs one

These agents are deterministic single-turn transformations: one input, one output, no planning, no tool loop, no memory. That is the correct shape for the work, and it is cheaper and more debuggable than an agent framework. Planner/executor, reflection loops or client-side tool loops require a justification in `doc.md` — "other projects do it" is not one. Server-side tools (like `web_search`) do not count: they run inside the same turn.

State lives in the artifacts on disk (Principle 8), not in a memory abstraction.
