# Prompt library

Prompts that are **not** agents. They are run by hand — pasted into Claude Code
or a chat — and have no `run()`, no validation, and no CLI.

They live here rather than under `Code/Agents/` so that everything in
`Code/Agents/` is guaranteed to be a real, runnable module. A directory in
`Code/Agents/` that only contains a prompt looks like an agent and is not one;
that ambiguity is what this folder removes.

For prompt *fragments* shared by several agents, see `Code/prompts/shared/` —
those are part of the agents, not manual prompts.

| File | What it does | Status |
|------|--------------|--------|
| `html_from_markdown.md` | Render finished Markdown copy as one self-contained HTML file using `Code/assets/hnpm_stylesheet.css`. | The obvious next agent: input and output are both files, the styling is fixed. |

Promoted so far: `image_to_blueprint_json.md` → the `image_to_json` agent.

## Promoting one to an agent

Copy the shape of `Code/Agents/image_to_json/`:

```
Code/Agents/<name>/
├── agent.py        # NAME, SUMMARY, run(), main() — composes Code.core
├── settings.py     # only what differs from Code/core/settings.py
├── prompts/
│   ├── system.md
│   └── user.md
├── doc.md
├── __init__.py
└── __main__.py
```

`Code/core/registry.py` picks it up automatically — no list to edit, and
`Code/tests/test_agents.py` starts checking the contract for it on the next run.

**If the agent produces an artifact another agent also produces**, its prompt
must inject the schema from `Code/prompts/shared/` rather than describing it.
That rule exists because the first two blueprint prompts drifted apart from the
validator and broke every run containing a cards section.
