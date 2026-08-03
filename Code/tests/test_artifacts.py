import json

import pytest

from Code.core import artifacts
from Code.core.errors import InputError, InputNotFoundError

FORMATS = (".md", ".txt")


def test_accepts_a_valid_input(tmp_path):
    path = tmp_path / "a.md"
    path.write_text("content", encoding="utf-8")
    artifacts.validate_input(path, formats=FORMATS, max_bytes=100)


def test_rejects_a_missing_file(tmp_path):
    with pytest.raises(InputNotFoundError):
        artifacts.validate_input(tmp_path / "nope.md", formats=FORMATS, max_bytes=100)


def test_rejects_an_unsupported_format(tmp_path):
    path = tmp_path / "a.png"
    path.write_bytes(b"x")
    with pytest.raises(InputError, match="Unsupported format"):
        artifacts.validate_input(path, formats=FORMATS, max_bytes=100)


def test_rejects_an_empty_file(tmp_path):
    path = tmp_path / "a.md"
    path.write_text("", encoding="utf-8")
    with pytest.raises(InputError, match="is empty"):
        artifacts.validate_input(path, formats=FORMATS, max_bytes=100)


def test_rejects_an_oversized_file(tmp_path):
    path = tmp_path / "a.md"
    path.write_text("x" * 50, encoding="utf-8")
    with pytest.raises(InputError, match="exceeds"):
        artifacts.validate_input(path, formats=FORMATS, max_bytes=10)


def test_image_block_encodes_base64_with_a_media_type(tmp_path):
    path = tmp_path / "a.png"
    path.write_bytes(b"\x89PNG")
    block = artifacts.image_block(path)
    assert block["type"] == "image"
    assert block["source"]["media_type"] == "image/png"
    assert block["source"]["data"]


def test_write_text_creates_parents_and_provenance(tmp_path):
    out = tmp_path / "deep" / "a.html"
    artifacts.write_text("<html></html>", out, provenance={"model": "test"})
    assert out.read_text(encoding="utf-8") == "<html></html>"
    run = json.loads(artifacts.provenance_path(out).read_text())
    assert run["model"] == "test"


def test_provenance_is_named_after_the_artifact(tmp_path):
    """A shared $OUTPUT_DIR must not have one run.json for all agents."""
    assert artifacts.provenance_path(tmp_path / "hero.html").name == "hero.html.run.json"


def test_default_output_path_uses_the_output_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
    assert artifacts.default_output_path(tmp_path / "hero.png", ".html") == tmp_path / "hero.html"


# --- Directory input ------------------------------------------------------


def content_dir(tmp_path, *names):
    folder = tmp_path / "Content"
    folder.mkdir(exist_ok=True)
    for name in names:
        (folder / name).write_text("content", encoding="utf-8")
    return folder


def test_lists_usable_files_sorted(tmp_path):
    folder = content_dir(tmp_path, "b.md", "a.md", "notes.png")
    assert [p.name for p in artifacts.list_inputs(folder, FORMATS)] == ["a.md", "b.md"]


def test_listing_is_not_recursive(tmp_path):
    """A sub-directory is how material is kept out of a run."""
    folder = content_dir(tmp_path, "a.md")
    (folder / "Keywords").mkdir()
    (folder / "Keywords" / "keywords.md").write_text("x", encoding="utf-8")
    assert [p.name for p in artifacts.list_inputs(folder, FORMATS)] == ["a.md"]


def test_accepts_a_valid_directory(tmp_path):
    folder = content_dir(tmp_path, "a.md", "b.md")
    documents = artifacts.validate_input_dir(
        folder, formats=FORMATS, max_documents=10, max_bytes=100
    )
    assert [p.name for p in documents] == ["a.md", "b.md"]


def test_rejects_a_missing_directory(tmp_path):
    with pytest.raises(InputNotFoundError):
        artifacts.validate_input_dir(
            tmp_path / "nope", formats=FORMATS, max_documents=10, max_bytes=100
        )


def test_rejects_a_file_where_a_directory_is_expected(tmp_path):
    path = tmp_path / "a.md"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(InputError, match="Not a directory"):
        artifacts.validate_input_dir(
            path, formats=FORMATS, max_documents=10, max_bytes=100
        )


def test_rejects_a_directory_without_usable_files(tmp_path):
    """An empty run looks like a successful one — it must fail instead."""
    folder = content_dir(tmp_path, "design.png")
    with pytest.raises(InputError, match="contains no"):
        artifacts.validate_input_dir(
            folder, formats=FORMATS, max_documents=10, max_bytes=100
        )


def test_rejects_too_many_documents(tmp_path):
    folder = content_dir(tmp_path, "a.md", "b.md", "c.md")
    with pytest.raises(InputError, match="the limit is 2"):
        artifacts.validate_input_dir(
            folder, formats=FORMATS, max_documents=2, max_bytes=100
        )


def test_rejects_the_directory_when_one_document_is_oversized(tmp_path):
    """The last file must fail the run before the first one is paid for."""
    folder = content_dir(tmp_path, "a.md")
    (folder / "z.md").write_text("x" * 500, encoding="utf-8")
    with pytest.raises(InputError, match="exceeds"):
        artifacts.validate_input_dir(
            folder, formats=FORMATS, max_documents=10, max_bytes=100
        )
