import json

import pytest

from Code.core import schemas
from Code.core.errors import ModelOutputError


def blueprint(**section_overrides):
    section = {
        "section_name": "Hero",
        "section_type": "Hero Banner",
        "generation_guidance": "Short, benefit-led.",
        "structure": {"heading": "guidance"},
    }
    section.update(section_overrides)
    return [
        {
            "page_name": "OEM & Engineering",
            "source_summary": "Custom pump development for OEM integration.",
            "sections": [section],
        }
    ]


def test_accepts_a_valid_blueprint():
    parsed = schemas.parse_blueprint(json.dumps(blueprint()))
    assert parsed[0]["sections"][0]["section_type"] == "Hero Banner"


def test_accepts_cards_the_value_the_prompt_asks_for():
    """Regression: the old validator demanded 'Benefit Cards' and rejected this."""
    schemas.parse_blueprint(json.dumps(blueprint(section_type="Cards")))


def test_rejects_an_unknown_section_type():
    with pytest.raises(ModelOutputError, match="section_type"):
        schemas.parse_blueprint(json.dumps(blueprint(section_type="Testimonials")))


def test_rejects_a_missing_key():
    broken = blueprint()
    del broken[0]["source_summary"]
    with pytest.raises(ModelOutputError, match="source_summary"):
        schemas.parse_blueprint(json.dumps(broken))


def test_rejects_an_empty_blueprint():
    with pytest.raises(ModelOutputError):
        schemas.parse_blueprint("[]")


def test_rejects_malformed_json():
    with pytest.raises(ModelOutputError, match="not valid JSON"):
        schemas.parse_blueprint('[{"page_name": "P",}]')


def test_section_type_rule_lists_every_type():
    rule = schemas.section_type_rule()
    for section_type in schemas.SectionType:
        assert section_type.value in rule


# --- Information sets -----------------------------------------------------


def test_accepts_extracted_infos():
    infos = schemas.parse_extracted_infos(
        '[{"text": "Die Pumpe dosiert 5 ml/min.", "source_section": "Technik"}]'
    )
    assert infos[0]["text"] == "Die Pumpe dosiert 5 ml/min."
    assert infos[0]["source_section"] == "Technik"


def test_source_section_is_optional():
    [info] = schemas.parse_extracted_infos('[{"text": "x"}]')
    assert info["source_section"] is None


def test_accepts_an_empty_extraction():
    """A document of nothing but navigation legitimately yields nothing."""
    assert schemas.parse_extracted_infos("[]") == []


def test_rejects_an_invented_key_in_an_info():
    with pytest.raises(ModelOutputError, match="importance"):
        schemas.parse_extracted_infos('[{"text": "x", "importance": "high"}]')


def test_rejects_an_empty_info_text():
    with pytest.raises(ModelOutputError):
        schemas.parse_extracted_infos('[{"text": ""}]')


def test_rejects_malformed_extraction_json():
    with pytest.raises(ModelOutputError, match="not valid JSON"):
        schemas.parse_extracted_infos('[{"text": "x",}]')


def test_accepts_a_merged_text():
    assert schemas.parse_merged_text('{"text": "zusammengeführt"}') == "zusammengeführt"


def test_rejects_a_merge_result_with_extra_keys():
    with pytest.raises(ModelOutputError):
        schemas.parse_merged_text('{"text": "x", "confidence": 0.9}')
