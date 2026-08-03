import pytest

from Code.core import prompts
from Code.core.errors import ConfigError


def write(tmp_path, text):
    path = tmp_path / "p.md"
    path.write_text(text, encoding="utf-8")
    return path


def test_substitutes_placeholders(tmp_path):
    path = write(tmp_path, "Hello {{name}}.")
    assert prompts.load(path, name="world") == "Hello world."


def test_does_not_resubstitute_inside_a_value(tmp_path):
    """Source content is arbitrary text and may itself contain {{...}}."""
    path = write(tmp_path, "{{a}} {{b}}")
    assert prompts.load(path, a="{{b}}", b="X") == "{{b}} X"


def test_leaves_json_braces_alone(tmp_path):
    """The reason this is not str.format(): prompts embed JSON examples."""
    path = write(tmp_path, '{ "page_name": "x" } {{v}}')
    assert prompts.load(path, v="1") == '{ "page_name": "x" } 1'


def test_missing_value_fails_loudly(tmp_path):
    with pytest.raises(ConfigError, match="no value supplied"):
        prompts.load(write(tmp_path, "{{name}}"))


def test_unused_variable_fails_loudly(tmp_path):
    with pytest.raises(ConfigError, match="not used in the template"):
        prompts.load(write(tmp_path, "static"), name="x")


def test_missing_file_fails_loudly(tmp_path):
    with pytest.raises(ConfigError, match="Prompt not found"):
        prompts.load(tmp_path / "nope.md")


def test_fingerprint_is_stable_and_sensitive():
    assert prompts.fingerprint("a", "b") == prompts.fingerprint("a", "b")
    assert prompts.fingerprint("a", "b") != prompts.fingerprint("a", "c")
