"""Contract tests: every agent must have the same shape, and its prompts must load.

These run without an API key. They are what catches a prompt placeholder that
no longer resolves, or a new agent that forgot half the contract.
"""

import pytest

from Code.core import registry, schemas

AGENTS = registry.available()


def test_agents_are_discovered():
    assert {
        "image_to_html",
        "image_to_json",
        "infer_structure",
        "infos_from_content",
    } <= set(AGENTS)


@pytest.mark.parametrize("name", AGENTS)
def test_agent_fulfils_the_module_contract(name):
    module = registry.load(name)
    assert module.NAME == name
    assert module.SUMMARY
    assert callable(module.run)
    assert callable(module.main)


def agent_settings(name):
    import importlib

    return importlib.import_module(f"Code.Agents.{name}.settings")


@pytest.mark.parametrize("name", AGENTS)
def test_every_prompt_file_renders(name):
    """Catches a placeholder that no longer resolves, in any agent."""
    from Code.core import prompts

    settings = agent_settings(name)
    for path in sorted(settings.PROMPTS_DIR.glob("*.md")):
        variables = {
            key: "<value>" for key in prompts.PLACEHOLDER.findall(path.read_text("utf-8"))
        }
        assert prompts.load(path, **variables)


BLUEPRINT_AGENTS = [
    name
    for name in AGENTS
    if (agent_settings(name).PROMPTS_DIR / "task_rules.md").exists()
]


@pytest.mark.parametrize("name", BLUEPRINT_AGENTS)
def test_blueprint_prompts_get_the_schema_from_code(name):
    """No agent may restate the schema — it is injected from Code.core.schemas."""
    from Code.core import prompts

    settings = agent_settings(name)
    task_rules = prompts.load(
        settings.PROMPTS_DIR / "task_rules.md",
        blueprint_schema=prompts.blueprint_schema(),
    )
    system = prompts.load(settings.PROMPTS_DIR / "system.md", task_rules=task_rules)

    for section_type in schemas.SectionType:
        assert f'"{section_type.value}"' in system

    raw = (settings.PROMPTS_DIR / "task_rules.md").read_text("utf-8")
    assert "Allowed JSON Structure" not in raw, (
        f"{name} restates the blueprint schema instead of injecting it."
    )


def test_agents_fail_before_calling_the_api_when_the_input_is_bad(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    from Code.Agents.image_to_html import run

    with pytest.raises(FileNotFoundError):
        run(tmp_path / "missing.png")
