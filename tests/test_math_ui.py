from pathlib import Path
import shutil

from streamlit.testing.v1 import AppTest
from cryptolab.maths import OPERATIONS


def workspace(tmp_path, page):
    filename = tmp_path / "app.py"
    shutil.copyfile(Path(__file__).resolve().parents[1] / "app.py", filename)
    app = AppTest.from_file(str(filename), default_timeout=30).run()
    app.sidebar.radio[0].set_value(page).run()
    return app


def select(app, label, value):
    next(widget for widget in app.selectbox if widget.label == label).select(value).run()


def click(app, label):
    next(b for b in app.button if b.label == label).click().run()
    assert not app.exception


def test_lessons(tmp_path):
    app = workspace(tmp_path, "Mathematical laboratory")
    for op in OPERATIONS:
        select(app, "Operation", op)
        assert not app.exception and not app.error, op
        assert len(app.code) >= 3
        if op == "XOR":
            assert app.table and app.dataframe
    select(app, "Operation", "Modular inverse")
    app.text_input[0].set_value("6").run()
    assert "No inverse" in app.error[0].value


def test_composer(tmp_path):
    app = workspace(tmp_path, "Operation composer")
    app.text_input(key="start_value").set_value("5")
    select(app, "Add operation", "Rotate left")
    click(app, "Add stage")
    app.text_input(key="stage_0_0_count").set_value("1").run()
    select(app, "Add operation", "NOT")
    click(app, "Add stage")
    assert app.dataframe[0].value["Output"].tolist() == ["'10'", "'245'"]
    click(app, "Generate reverse pipeline")
    assert any("Verified recovery" in t.value for t in app.text)
    app.text_input(key="pipeline_name").set_value("Test")
    click(app, "Save pipeline")
    click(app, "↓")
    assert app.dataframe[0].value["Operation"].tolist() == ["NOT", "Rotate left"]
    click(app, "Remove")
    click(app, "Load pipeline")
    assert app.dataframe[0].value["Output"].tolist() == ["'10'", "'245'"]
    select(app, "Add operation", "Right shift")
    click(app, "Add stage")
    assert any("Irreversible stage 3" in warning.value for warning in app.warning)
    assert next(b for b in app.button if b.label == "Generate reverse pipeline").disabled
