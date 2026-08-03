# image_to_json agent

## What it does

Takes a single image of a web page — a screenshot, mockup, or design — and extracts the **content structure** it shows as a `structure.json` blueprint: which sections exist, in which order, and what a later copywriting step should produce in each.

It writes two files into the target directory:

| File | Content |
|------|---------|
| `structure.json` | The blueprint. Same schema as `infer_structure`. |
| `structure.json.run.json` | Provenance: model, tokens, prompt fingerprint, source image. |

The blueprint contains **no website copy** — not even the copy visible in the design. Text in the image is evidence of intent, not output.

## How it works

Single-turn vision call:

```
image path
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
core.artifacts.image_block      ── read bytes, base64, infer media_type
    │
    ▼
core.client.complete            ── Messages API: retries, timeout,
    (model: claude-opus-4-8)       max_tokens guard, token accounting
    │
    ▼
core.parsing.extract_fenced_block(…, "json")
    │
    ▼
core.schemas.parse_blueprint    ── Pydantic validation against the one
                                   blueprint schema in the codebase
    │
    ▼
core.artifacts.write_json       ── $OUTPUT_DIR/<image-stem>/structure.json
    │
    ▼
returns Path
```

### File layout

| File | Role |
|------|------|
| `agent.py` | `run()` and the CLI. Composes `Code.core`, nothing else. |
| `settings.py` | Model spec, formats, size cap, output filename. |
| `prompts/system.md` | Role framing; inlines the task rules at `{{task_rules}}`. |
| `prompts/task_rules.md` | How to read a design; inlines the schema at `{{blueprint_schema}}`. |
| `prompts/user.md` | The instruction sent alongside the image. |

### Public API

```python
from Code.Agents.image_to_json import run

blueprint = run("files/site_structure/OEM_Engineering/Übersichtsseite/OEM.png")
blueprint = run("files/.../OEM.png", "files/site_structure/OEM_Engineering/Übersichtsseite/Structure")
```

### CLI

```bash
uv run python -m Code.Agents.image_to_json "files/site_structure/OEM_Engineering/Übersichtsseite/OEM.png"
```

```bash
uv run python main.py run image_to_json files/design.png -o Output/oem/Structure
```

Requires `ANTHROPIC_API_KEY` in the environment or in a `.env` file.

## Why it's built this way

**The schema comes from `Code/core/schemas.py`, not from this prompt.** This agent and `infer_structure` produce the same artifact from different inputs. Describing the schema in both prompts is exactly how the earlier version drifted — the validator required `"Benefit Cards"` while the prompts said `"Cards"`. Both prompts now inject `Code/prompts/shared/blueprint_schema.md` at a `{{blueprint_schema}}` placeholder, and the allowed section types inside that fragment come from the `SectionType` enum. A contract test fails if either prompt starts restating the schema.

**Same output contract as `infer_structure`, deliberately.** Whichever way a blueprint is produced — from a design or from source text — the downstream copywriting agent must not care. That is only true if both write the same validated shape to the same filename.

**One `json` block, no research note.** Unlike `infer_structure`, there is nothing to research: the structure is visible in the image. Asking for a note would produce restated observations at the cost of tokens.

**Temperature 0.2.** Segmenting a design is an extraction task. The same design should segment the same way twice. `infer_structure` sits higher (0.3) because inferring a structure that isn't given requires judgment; here it is given.

**The prompt spends most of its length on *how to read a design*.** Counting cards rather than rounding, deriving length guidance from the space a text occupies, treating repeated components as one section, and not carrying visible copy into the blueprint — those are the failure modes of this task, and each one is a rule in `task_rules.md`.

**Never transcribe visible copy.** A design's placeholder text is frequently lorem ipsum, a competitor's wording, or a claim nobody has verified. Copying "ISO 13485 certified" out of a mockup into a blueprint would launder an unverified claim into the pipeline. The rule is: record the *intent* of the text, never the text.

**Output to `$OUTPUT_DIR/<image-stem>/`, not next to the image.** Same reasoning as `infer_structure`: `/input` and the design folders are not write targets, and a test run must not overwrite a reviewed `structure.json` in `files/site_structure/`. Pass `-o` to write into the real location.

## Limitations

- **One page per image.** A design containing several screens produces one blueprint that mixes them. Crop first.
- **Long pages get truncated by the design, not the agent.** If the screenshot cuts off mid-page, the blueprint covers only what is visible. The agent cannot know what it did not see.
- **Small type is a real limit.** Below roughly 10 px in the source image the model reads body text unreliably, which affects section-type decisions more than guidance quality. Export designs at 1× or 2×, not at thumbnail size.
- **Four section types**, defined in `Code/core/schemas.py`. A design element that is none of them is dropped, by design.
- **`structure` is an untyped object.** The per-type shape is described in the prompt but not enforced by the schema.
- **Image size cap.** 5 MB, per `settings.py`. Long full-page screenshots exceed this quickly — downscale rather than crop when you can.
- **No overwrite protection.** An existing `structure.json` at the target path is replaced.

## Relationship to the other agents

```
design image  ──► image_to_json    ──┐
                                     ├──►  structure.json  ──►  [copywriting agent]
source text   ──► infer_structure ──┘
```

Both routes are valid inputs to the same next stage. Use `image_to_json` when a design exists and the structure is a fact to be read; use `infer_structure` when only content exists and the structure is a decision to be made.
