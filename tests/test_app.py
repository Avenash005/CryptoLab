from pathlib import Path
import shutil

from streamlit.testing.v1 import AppTest

from cryptolab.library import TEMPLATE


def button(app, label):
    return next(b for b in app.button if b.label == label)


def test_workbench(tmp_path):
    filename = tmp_path / "app.py"
    shutil.copyfile(Path(__file__).resolve().parents[1] / "app.py", filename)
    app = AppTest.from_file(str(filename), default_timeout=30).run()
    app.text_area[0].set_value("\nHello\n")
    app.text_input[0].set_value("3")
    button(app, "Encrypt").click().run()
    assert app.code[0].value == "\nKhoor\n"
    button(app, "Clear inputs").click().run()
    assert app.text_area[0].value == "" and not app.code
    app.sidebar.radio[0].set_value("Algorithm editor").run()
    app.text_input[0].set_value("Trial")
    button(app, "Create from template").click().run()
    assert app.text_area[0].value == TEMPLATE
    app.text_area[0].set_value("def encrypt(:")
    button(app, "Save revision").click().run()
    assert "Line 1" in app.error[0].value
    app.text_area[0].set_value(TEMPLATE + "\n# revision two")
    button(app, "Save revision").click().run()
    assert app.selectbox[0].value == 2
    button(app, "Reset to original").click().run()
    assert app.text_area[0].value == TEMPLATE
    app.sidebar.selectbox[0].select(1).run()
    app.sidebar.radio[0].set_value("Testing laboratory").run()
    button(app, "Run tests").click().run()
    assert not app.exception
    assert len(app.dataframe[0].value) == 7
