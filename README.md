# HNPM-Content-Pipeline

Content pipeline for HNPM: agents that turn design images and source content into website content.

## Setup

```bash
uv sync
```

```bash
cp .env.example .env   # then put your ANTHROPIC_API_KEY in it
```

## Running

```bash
uv run python main.py list
```

```bash
uv run python main.py run image_to_html files/hero.png -o Output/hero.html
```

Each agent also runs on its own:

```bash
uv run python -m Code.Agents.infer_structure Input/Content/HNPM_OEM_Seite.md
```

## HTTP API

```bash
uv run python -m Code.api
```

Interactive docs at http://127.0.0.1:8000/docs.

Input and output are paths **relative to `INPUT_DIR` / `OUTPUT_DIR`**, and runs are asynchronous — a POST queues the run, you poll for the result:

```bash
curl -X POST localhost:8000/agents/image_to_json/runs -H 'content-type: application/json' -d '{"input":"designs/oem.png","output":"oem/Structure"}'
```

```bash
curl localhost:8000/runs/<run_id>
```

`GET /agents` lists every agent with the formats it accepts and the artifacts it writes.

## Tests

```bash
uv run pytest
```

They need no API key and cost nothing.

## Layout

```
Code/
├── core/          shared infrastructure — model client, prompts, artifacts, schemas
├── api/           HTTP API over the agents (FastAPI, job-based)
├── Agents/        one directory per capability, each with run() and a CLI
├── prompts/       prompt library: prompts run by hand, not (yet) agents
├── assets/        stylesheets and other static inputs
├── notebooks/     walkthroughs for each agent (documentation, not tests)
└── tests/         fast tests, no API key required
```

| Agent | Input → Output |
|-------|----------------|
| `image_to_html` | a design image → one standalone `.html` |
| `image_to_json` | a design image → `structure.json` (the content blueprint) |
| `infer_structure` | source content → `structure_research.md` + `structure.json` |

`image_to_json` and `infer_structure` produce the same blueprint by different routes: read it off an existing design, or infer it from content.

## Documentation

| Document | What it answers |
|----------|-----------------|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | How the system is put together: the core layer, the agent contract, what happens during a run, how to add an agent. |
| [`DESIGN_PRINCIPLES.md`](DESIGN_PRINCIPLES.md) | The binding rules. Read before adding an agent; deviating needs a written reason. |
| `Code/Agents/<name>/doc.md` | Why that one agent is built the way it is, and its limitations. |
