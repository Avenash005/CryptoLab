from io import BytesIO
import json
from zipfile import ZipFile

import pytest

from cryptolab import notebook, studio, composer
from cryptolab.library import Library, TEMPLATE, CAESAR


def test_existing_project_history_and_rollback(tmp_path):
    path = tmp_path / "library.db"
    library = Library(path)
    ident = library.create("Example")
    composer.save(library, "Stored", "3", [{"op": "NOT", "width": "8"}])
    spec = {**studio.DEFAULTS, "Description": "Test", "Parameters": {"size": 4}}
    assert library.save(ident, TEMPLATE, 1, name="Updated", specification=spec) == 2
    assert library.save(ident, CAESAR, 2) == 3
    library = Library(path)
    versions = studio.history(library, ident)
    assert versions[3] == (CAESAR, spec)
    assert versions[1] == (TEMPLATE, studio.DEFAULTS)
    with pytest.raises(ValueError, match="newer"):
        studio.restore(library, ident, 1, 2)
    assert studio.restore(library, ident, 1, 3) == 4
    assert studio.history(library, ident)[4] == versions[1]
    assert studio.history(library, ident)[3] == versions[3]
    assert "Stored" in composer.saved(library)


@pytest.mark.parametrize("text", ["invalid", "[]", '{"x":NaN}', '{"x":1e999}'])
def test_bad_parameters(text):
    with pytest.raises(ValueError, match="JSON"):
        studio.parameters(text)


def test_section_and_differences():
    source = "# 漢字\n" + CAESAR.replace("def decrypt", "@staticmethod\ndef decrypt")
    before, edited, after = studio.section(source, "decrypt")
    assert edited.startswith("@staticmethod")
    assert before + edited + after == source
    assert studio.section(source, "encrypt")[1].startswith("def encrypt")
    left, right = studio.differences("line\nold", "line\nnew\nmore")
    assert "-   2  old" in left and "+   3  more" in right


def test_cases_and_redaction(tmp_path):
    library = Library(tmp_path / "library.db")
    ident = library.create("Study", CAESAR)
    spec = {**studio.DEFAULTS, "Research notes": "Notebook", "Known limitations": "Educational"}
    library.save(ident, CAESAR, 1, specification=spec)
    case = dict(name="Test", input="sensitive value", expected="wrong output", mode="Round trip",
                revision=2, compare=1, binary=False, boundary=True, key="forbidden")
    saved = studio.save_case(library, ident, case)
    stored = studio.cases(library, ident)[saved]
    assert "key" not in stored
    rows, details = studio.experiment(studio.history(library, ident), stored, "3")
    assert len(rows) == 12
    assert rows[0]["Result"] == "Fail" and rows[1]["Result"] == "Pass"
    assert details[0][0] == "wrong output" and details[1][1].output == case["input"]
    assert all(row["Time (ms)"] > 0 for row in rows)
    rows[0]["error"] = "forbidden"
    studio.save_run(library, ident, saved, rows)
    note = notebook.save(library, None, 0, {"Experiment title": "forbidden"})
    studio.link(library, ident, 2, note)
    for include in (False, True):
        with ZipFile(BytesIO(studio.package(library, ident, include))) as archive:
            assert archive.testzip() is None
            assert archive.read("algorithm.py").decode() == CAESAR
            assert json.loads(archive.read("project.json"))["notebook_links"] == [{"entry": note, "version": 2}]
            assert json.loads(archive.read("specification.json")) == spec
            assert len(json.loads(archive.read("functional_results.json"))[0]["results"]) == 12
            contents = b"".join(archive.read(name) for name in archive.namelist())
            assert b"forbidden" not in contents
            assert (b"sensitive value" in contents) == include
            assert (b"wrong output" in contents) == include


def test_binary_parameters_and_errors():
    source = """def encrypt(message, key):
    return message, PARAMETERS

def decrypt(ciphertext, key):
    return ciphertext
"""
    versions = {1: (source, {"Parameters": {"label": "fixture"}})}
    case = dict(input="ff00", expected="ff00", mode="Encrypt", revision=1, compare=None,
                binary=True, boundary=False)
    rows, details = studio.experiment(versions, case, "ab")
    assert rows[0]["Result"] == "Pass" and rows[0]["Input (B)"] == 2
    assert details[0][1].intermediates == {"label": "fixture"}
    case["mode"] = "Decrypt"
    assert studio.experiment(versions, case, "")[0][0]["Result"] == "Pass"
    rows, details = studio.experiment({1: (TEMPLATE, studio.DEFAULTS)}, case, "")
    assert rows[0]["Result"] == "Error"
    assert "NotImplementedError" in details[0][1].error
