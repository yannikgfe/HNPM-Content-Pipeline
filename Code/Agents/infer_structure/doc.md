# infer_structure agent

## What it does

Takes a file of source content (`.md`, `.markdown`, or `.txt`) — a briefing, an existing page, raw notes — and infers the website content structure that fits it. It produces two files:

| File | Content |
|------|---------|
| `structure_research.md` | The structural reasoning: audience, intent, conversion goal, recommended flow, assumptions, sources. |
| `structure.json` | The blueprint: which sections should exist and how a later copywriting step should fill them. |
| `structure.json.run.json` | Provenance: model, tokens, prompt fingerprint, source path. |

The blueprint contains **no final website copy** — only guidance. Writing the copy is a different agent's job.

## How it works

Single-turn call, with server-side web search inside that turn:

```
source content path
    │
    ▼
core.artifacts.validate_input   ── format, size, existence checks
    │
    ▼
core.prompts.load               ── prompts/task_rules.md, with the schema
                                   injected from core.prompts.blueprint_schema()
                                   → prompts/system.md → prompts/user.md
    │
    ▼
core.client.complete            ── Messages API + web_search tool
    (model: claude-opus-4-8)       retries, timeout, max_tokens guard
    │
    ▼
core.parsing.extract_fenced_block  ── the ```markdown and ```json blocks
    │
    ▼
core.schemas.parse_blueprint    ── Pydantic validation against the one
                                   blueprint schema in the codebase
    │
    ▼
core.artifacts.write_text / write_json
    │
    ▼
returns (note_path, blueprint_path)
```

### File layout

| File | Role |
|------|------|
| `agent.py` | `run()` and the CLI. Composes `Code.core`, nothing else. |
| `settings.py` | Model spec, formats, size cap, web-search budget, output filenames. |
| `prompts/system.md` | Role framing; inlines the task rules at `{{task_rules}}`. |
| `prompts/task_rules.md` | The binding task rules; inlines the schema at `{{blueprint_schema}}`. |
| `prompts/user.md` | The message template around the source content. |

### Public API

```python
from Code.Agents.infer_structure import run

note, blueprint = run("Input/Content/HNPM_OEM_Seite.md")
note, blueprint = run("Input/briefing.md", "files/site_structure/OEM_Engineering/Übersichtsseite/Structure")
```

### CLI

```bash
uv run python -m Code.Agents.infer_structure Input/briefing.md -o Output/detailseite
```

Requires `ANTHROPIC_API_KEY` in the environment or in a `.env` file.

## Why it's built this way

**The blueprint schema lives in `Code/core/schemas.py`, not in the prompt.** It used to be stated three times: as a Python validator, as prose in this agent's prompt, and again in the `image_to_json` prompt. They drifted — the validator required `"Benefit Cards"` while the prompt demanded `"Cards"`, so any blueprint with a cards section was rejected after the API call had already been paid for. The schema now lives once, in `Code/prompts/shared/blueprint_schema.md`, with its section types filled in from the `SectionType` enum; `prompts/task_rules.md` injects it at `{{blueprint_schema}}`, and so does `image_to_json`. Adding a section type is one edit, in one file.

**Task rules in `prompts/task_rules.md`, role framing in `prompts/system.md`.** The rules are long Markdown including a JSON example. They belong in a file that can be read and diffed. `system.md` inlines them at `{{task_rules}}`. What remains in `task_rules.md` is only what is specific to inferring structure *from text* — everything about the artifact itself moved to the shared fragment.

**Web search on.** The task asks the model to research what a strong structure looks like for the topic and to cite sources. Without search it would rely on parametric memory and invent plausible-looking citations. `web_search` is a server-side tool: Anthropic executes it inside the same turn, so there's no client-side loop to maintain. `WEB_SEARCH_MAX_USES = 5` caps the cost.

**Single-turn, not agentic.** Research → reason → emit blueprint is one coherent act of judgment. Splitting it into turns would force the model to re-establish context each time and buys nothing.

**Two files, one call.** The research note and the blueprint come from one line of reasoning, so generating them separately risks the JSON contradicting the note. They're extracted from two fenced blocks in a single response instead.

**Schema validation in code, not just in the prompt.** Prompts are guidance; the downstream copywriting agent needs a guarantee. Failing here is cheaper than failing three steps later. `extra="forbid"` also catches invented keys.

**Placeholders are `{{name}}`, substituted by replacement.** Source content routinely contains braces (JSON, code, CSS). `str.format` would read them as fields and raise `KeyError` on real input. Substitution is a single pass, so a `{{…}}` sequence inside the source content is not substituted again.

**Temperature 0.3.** Structure inference needs judgment, but the output must obey a fixed schema. Slightly above the reconstruction setting in `image_to_html`, well below anything creative.

**Default output is `$OUTPUT_DIR/<source-stem>/`, not "next to the source".** The input directory is read-only in the container (Design Principle 10), and the old default silently overwrote a reviewed `structure.json` whenever someone re-ran the agent on real content. Pass `-o` to write into a specific folder under `files/site_structure/`.

## Limitations

- **No copy.** By design. The blueprint describes sections; the copy comes later.
- **Four section types**, defined in `Code/core/schemas.py`. Anything else is rejected. Extend the enum — the prompt follows automatically.
- **`structure` is an untyped object.** The per-type shape (hero vs. FAQ) is described in the prompt but not enforced by the schema. Tighten with a discriminated union when a downstream agent depends on it.
- **Text input only.** Images and PDFs are not read — see `Code/prompts/library/image_to_blueprint_json.md`.
- **Search quality varies.** For niche B2B topics the model may find little and fall back on general structure conventions. The research note is where it declares that; read it.
- **No overwrite protection.** Both files are written unconditionally into the target folder.
