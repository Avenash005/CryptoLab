from pathlib import Path
import shutil

from streamlit.testing.v1 import AppTest

from cryptolab.library import Library
from cryptolab.notebook import entries, RESULTS


def click(app, label):
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


def start(tmp_path):
    filename = tmp_path / "app.py"
    shutil.copyfile(Path(__file__).resolve().parents[1] / "app.py", filename)
    app = AppTest.from_file(str(filename), default_timeout=30).run()
    return app.sidebar.radio[0].set_value("Functional validation").run()


def test_compare_and_record(tmp_path):
    app = start(tmp_path)
    click(app, "Run reference checks")
    assert app.dataframe[0].value["Result"].tolist() == ["Pass"] * 3
    app.text_area[0].set_value("Hello 🌙")
    app.text_input[0].set_value("ab" * 16)
    app.checkbox[0].check().run()
    app.text_input[-1].set_value("3")
    click(app, "Run validation")
    assert not app.error
    assert app.dataframe[0].value["Result"].tolist() == ["Pass"] * 4
    app.sidebar.radio[0].set_value("Research notebook").run()
    click(app, "Attach latest results")
    app.text_input(key="note_Experiment title").set_value("Round trip")
    click(app, "Save experiment")
    assert len(app.get("download_button")) == 3
    app.text_area(key="note_Observations").set_value("Reviewed")
    click(app, "Save experiment")
    click(app, "New experiment")
    assert app.text_input(key="note_Experiment title").value == ""
    click(app, "Open experiment")
    assert app.text_area(key="note_Observations").value == "Reviewed"
    version, entry = entries(Library(tmp_path / "data/library.sqlite3"))[1]
    assert version == 2 and len(entry[RESULTS]) == 4
    assert "ab"*16 not in str(entry)


def test_decrypt_packet(tmp_path):
    app = start(tmp_path)
    click(app, "Generate test key")
    app.text_area[0].set_value("hello")
    app.text_input[1].set_value("header")
    click(app, "Run validation")
    packet = app.code[0].value
    app.radio[0].set_value("Decrypt packet").run()
    app.text_area[0].set_value(packet)
    click(app, "Decrypt")
    assert app.code[0].value == "hello"
    app.text_input[1].set_value("changed")
    click(app, "Decrypt")
    assert "Authentication failed" in app.error[0].value and not app.code
