# image_to_html agent

## What it does

Takes a single image file (PNG, JPEG, WebP, or GIF) showing a UI design, screenshot, or mockup and produces a standalone, self-contained HTML document that visually reproduces the image as closely as possible. The output is one `.html` file with all styles inlined, no external assets, and no JavaScript — it can be opened directly in any browser.

## How it works

Single-turn vision call. Everything except the prompts and the two agent-specific limits lives in `Code/core`.

```
image path
    │
    ▼
core.artifacts.validate_input   ── format, size, existence checks
    │
    ▼
core.prompts.load               ── prompts/system.md + prompts/user.md
    │
    ▼
core.artifacts.image_block      ── read bytes, base64, infer media_type
    │
    ▼
core.client.complete            ── Messages API: retries, timeout,
    (model: claude-opus-4-8)       max_tokens guard, token accounting
    │
    ▼
core.parsing.extract_html       ── strip fences and prose, verify </html>
    │
    ▼
core.artifacts.write_text       ── $OUTPUT_DIR/<stem>.html
                                   + <stem>.html.run.json (provenance)
    │
    ▼
returns Path
```

### File layout

| File | Role |
|------|------|
| `agent.py` | `run()` and the CLI. Composes `Code.core`, nothing else. |
| `settings.py` | Only what differs from the core defaults: model spec, formats, size cap. |
| `prompts/system.md` | The reconstruction rules. |
| `prompts/user.md` | The instruction sent alongside the image. |
| `__init__.py` | Re-exports `run`, `NAME`, `SUMMARY`. |
| `__main__.py` | Makes `python -m Code.Agents.image_to_html` work. |

### Public API

```python
from Code.Agents.image_to_html import run

output_path = run("files/hero.png")                      # → $OUTPUT_DIR/hero.html
output_path = run("files/hero.png", "Output/custom.html")
```

### CLI

```bash
uv run python -m Code.Agents.image_to_html files/hero.png
```

```bash
uv run python main.py run image_to_html files/hero.png -o Output/custom.html
```

Requires `ANTHROPIC_API_KEY` in the environment or in a `.env` file (see `.env.example`).

## Why it's built this way

**Single-turn, not agentic.** The task is "look at an image, write HTML." A vision-capable Claude model handles this in one shot. An agentic loop (render → screenshot → diff → refine) would roughly double the cost and add headless-browser dependencies for a marginal quality gain. If pixel-faithful output becomes a hard requirement later, the loop can be layered on top of `run()` without touching the inner pipeline.

**No agent-local `tools.py`.** Everything this agent used to own — validation, base64 encoding, HTML extraction, writing — was identical to what `infer_structure` needed. It lives in `Code/core` now. What remains here is the part that is genuinely specific: the prompts and two limits.

**Prompts as Markdown files.** The system prompt used to be a single escaped 2 400-character JSON string. It was unreadable in a diff and unsafe for a non-engineer to edit — the opposite of what Design Principle 3 intends. Prompts are `.md` files now, one convention across all agents.

**`max_tokens = 32 000`.** A full-page reconstruction can exceed the previous 16 000 cap. Hitting the cap is now a `TruncatedResponseError`, not a truncated file: `core.client` checks `stop_reason`, and `core.parsing.extract_html` additionally requires a closing `</html>`. Before, a cut-off document still started with `<!DOCTYPE html>` and was written to disk as a success.

**Defensive HTML extraction.** The system prompt forbids code fences, but models occasionally emit them anyway. `extract_html` strips a fence wherever it appears (not only at the start of the response, which was the earlier bug), seeks the first `<!doctype html>` or `<html` tag, and drops trailing prose after `</html>`.

**Inline CSS, no external assets.** The output is meant to be a portable artifact a human can review, edit, or paste into a CMS. External `<link>` tags, CDN scripts, and remote `<img>` URLs would all break that promise — and inventing image URLs is a hallucination risk. SVG placeholders keep the layout intact without fabricating links.

**Model: `claude-opus-4-8`.** Opus is the strongest vision model in the family and HTML reconstruction is quality-sensitive — a weaker model produces layouts that "look about right" but mis-read spacing and color. Override for the whole pipeline via `HNPM_MODEL`, or for this agent alone in `settings.py`.

**Temperature 0.2.** Reconstruction is a faithfulness task, not a creative one. Low (but non-zero) temperature reduces drift while leaving enough flexibility for the model to make consistent choices in ambiguous regions.

## Limitations

- **No asset extraction.** Real images in the design are replaced by SVG/`<div>` placeholders. Use a separate pipeline if you need to crop and embed actual image regions.
- **No animation or interactivity.** Static reconstruction only — hover states, transitions, and JS behavior are not inferred.
- **Single image per call.** Multi-screen flows (e.g., a five-step wizard) require five separate calls; the agent does not stitch them.
- **Best with conventional UI.** Heavily illustrative or non-rectilinear designs (think hand-drawn or 3D renders) reconstruct poorly.
- **Image size cap.** `MAX_IMAGE_BYTES` in `settings.py` rejects images over 5 MB to stay within API limits — resize before passing larger files.
- **No overwrite protection.** An existing output file at the target path is replaced.
