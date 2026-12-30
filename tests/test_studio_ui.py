from pathlib import Path
import shutil

from streamlit.testing.v1 import AppTest

from cryptolab.library import Library, TEMPLATE
from cryptolab import studio


def click(app, label):
    next(item for item in app.button if item.label == label).click().run()
    assert not app.exception


def page(app, label):
    next(item for item in app.radio if item.label == "Studio").set_value(label).run()
    assert not app.exception


def start(tmp_path):
    filename = tmp_path / "app.py"
    shutil.copyfile(Path(__file__).resolve().parents[1] / "app.py", filename)
    app = AppTest.from_file(str(filename), default_timeout=30).run()
    app.sidebar.radio[0].set_value("Design studio").run()
    assert not app.exception
    return app


def test_project_ui(tmp_path):
    app = start(tmp_path)
    app.text_input[0].set_value("Trial")
    click(app, "Create project")
    assert app.selectbox(key="studio_project").value == 3
    app.text_area[0].set_value("Description test")
    click(app, "Save project")
    page(app, "Source")
    assert app.get("component_instance")
    app.checkbox[0].check().run()
    next(r for r in app.radio if r.label == "Editing view").set_value("encrypt").run()
    assert "def decrypt" not in app.text_area[0].value
    original = app.text_area[0].value
    app.text_area[0].set_value("def encrypt(:")
    click(app, "Validate syntax")
    assert "Line" in app.error[0].value
    app.text_area[0].set_value(original + "# saved\n")
    click(app, "Save source")
    page(app, "History")
    assert len(app.code) == 2
    click(app, "Restore earlier revision")
    library = Library(tmp_path / "data/library.sqlite3")
    versions = studio.history(library, 3)
    assert versions[4][0] == TEMPLATE
    assert versions[4][1]["Description"] == "Description test"
    page(app, "Transformations")
    app.text_input(key="start_value").set_value("4")
    next(s for s in app.selectbox if s.label == "Add operation").select("NOT")
    click(app, "Add stage")
    click(app, "Generate reverse pipeline")
    assert any("Verified recovery" in item.value for item in app.text)


def test_experiment_ui(tmp_path):
    app = start(tmp_path)
    page(app, "Experiments")
    app.text_area[0].set_value("Hello")
    app.text_input(key="case_1_key").set_value("3")
    app.text_input(key="case_1_name").set_value("Replay")
    click(app, "Save case")
    click(app, "Load case")
    assert app.text_input(key="case_1_key").value == ""
    app.text_input(key="case_1_key").set_value("3")
    click(app, "Run experiment")
    assert app.dataframe[0].value["Result"].tolist() == ["Completed", "Pass"]
    click(app, "Save measurements")
    page(app, "Notebook")
    click(app, "Attach latest results")
    app.text_input(key="note_Experiment title").set_value("Note")
    click(app, "Save experiment")
    click(app, "Link entry")
    page(app, "Export")
    click(app, "Prepare ZIP")
    assert app.get("download_button")
    library = Library(tmp_path / "data/library.sqlite3")
    assert studio.runs(library, 1)[0]["case"] == 1
    assert studio.links(library, 1) == [{"version": 1, "entry": 1}]


def test_saved_revision_pair_replay(tmp_path):
    library = Library(tmp_path / "data/library.sqlite3")
    source = library.history(1)[0]["source"]
    library.save(1, source + "\n# second revision", 1)
    library.save(1, source + "\n# third revision", 2)
    app = start(tmp_path)
    page(app, "Experiments")
    app.selectbox(key="case_1_revision").select(2).run()
    app.selectbox(key="case_1_compare").select(1).run()
    app.text_area[0].set_value("abc")
    app.checkbox(key="case_1_check").check().run()
    app.text_area(key="case_1_expected").set_value("def")
    app.text_input(key="case_1_name").set_value("Pair")
    click(app, "Save case")
    page(app, "History")
    page(app, "Experiments")
    click(app, "Load case")
    assert app.selectbox(key="case_1_revision").value == 2
    assert app.selectbox(key="case_1_compare").value == 1
    app.text_input(key="case_1_key").set_value("3")
    click(app, "Run experiment")
    assert app.dataframe[0].value["Result"].tolist() == ["Pass"] * 4
