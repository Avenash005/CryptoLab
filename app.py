from pathlib import Path
import sqlite3

import streamlit as st

from cryptolab.engine import execute, validate
from cryptolab.lab import run_suite
from cryptolab.library import Library
from cryptolab.math_ui import math_lab, pipeline
from cryptolab.research_ui import validation_page, notebook_page, record_results
from cryptolab.studio_ui import studio_page

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="AV CryptoLab", layout="wide")
library = Library(ROOT / "data" / "library.sqlite3")
state = st.session_state


def refresh(message, selected=None):
    state["notice"] = message
    if selected is not None:
        state["next_algorithm"] = selected
    st.rerun()


def dashboard():
    st.header("Dashboard")
    mode = st.radio("Operation", ["Encrypt", "Decrypt"], horizontal=True)
    field = "Plaintext" if mode == "Encrypt" else "Ciphertext"
    value = st.text_area(field, key="input_" + field)
    key = st.text_input("Key", type="password", key="dashboard_key")
    run, clear = st.columns([1, 1])

    def clear_fields():
        for label in ("input_Plaintext", "input_Ciphertext", "dashboard_key"):
            state[label] = ""
        state.pop("output", None)

    if run.button(mode, type="primary"):
        state.output = (ident, version, mode, execute(source, mode.lower(), value, key))
    clear.button("Clear inputs", on_click=clear_fields)
    if "output" in state and state.output[:3] == (ident, version, mode):
        result = state.output[3]
        if result.error:
            st.error(result.error)
        else:
            st.subheader("Output")
            if result.output:
                # Streamlit strips one boundary newline on each side of a code block.
                st.code("\n" + result.output + "\n", language=None)
                st.caption("Use the copy control in the output box.")
            else:
                st.caption("Returned an empty string.")
            st.caption(f"{len(result.output.encode())} UTF-8 bytes · {result.ms:.2f} ms")
            if result.intermediates is not None:
                st.json(result.intermediates)


def editor():
    st.header("Algorithm editor")
    draft = f"draft_{ident}"
    base = f"base_{ident}"
    if draft not in state:
        state[draft] = source
        state[base] = version
    edited = st.text_area("Python source", height=360, key=draft)
    a, b, c = st.columns(3)
    if a.button("Save revision", type="primary"):
        state[base] = library.save(ident, edited, state[base])
        refresh("Source saved.")
    if b.button("Validate source"):
        validate(edited)
        st.success("Syntax and function signatures are valid.")
    c.download_button("Export draft", edited.encode("utf-8"), file_name=f"algorithm_{ident}.py",
                      mime="text/x-python")
    with st.expander("Revision history and reset"):
        revisions = {row["version"]: row["source"] for row in history}
        selected = st.selectbox("Saved revision", list(revisions), key=f"history_{ident}")
        st.code(revisions[selected], language="python")

        def load_revision():
            state[draft] = revisions[selected]
            state[base] = version

        st.button("Load revision into editor", on_click=load_revision)
        st.caption("Reset saves the original source as the current revision and replaces the draft.")
        def reset():
            try:
                state[base] = library.save(ident, revisions[1], state[base])
                state[draft] = revisions[1]
                state.notice = "Original source restored."
            except ValueError as exc:
                state.notice = str(exc)
        st.button("Reset to original", on_click=reset)
    with st.expander("Manage algorithms"):
        new_name = st.text_input("Algorithm name", key=f"name_{ident}")
        uploaded = st.file_uploader("Python file to import", type=["py"])
        if st.button("Create from template"):
            refresh("Algorithm created.", library.create(new_name))
        if st.button("Import as new algorithm", disabled=uploaded is None):
            imported = uploaded.getvalue().decode("utf-8-sig")
            refresh("Algorithm imported.", library.create(new_name or Path(uploaded.name).stem, imported))
        if st.button("Rename selected algorithm"):
            library.rename(ident, new_name)
            refresh("Algorithm renamed.")


def laboratory():
    st.header("Testing laboratory")
    text = st.text_area("Test plaintext", value="Hello, World!")
    left, right = st.columns(2)
    key = left.text_input("Correct key", value="3", type="password")
    wrong = right.text_input("Incorrect key", value="4", type="password")
    expected = None
    if st.checkbox("Check a known plaintext / ciphertext pair"):
        expected = st.text_area("Expected ciphertext",
                                value="Khoor, Zruog!" if family == "caesar" else "")
    if st.button("Run tests", type="primary"):
        if key == wrong:
            st.error("Enter two distinct keys.")
        else:
            with st.spinner("Running individual operations…"):
                state.report = (ident, version, run_suite(source, text, key, wrong, expected))
                label = f"{items[ident]['name']} · ID {ident} · revision {version}"
                record_results(label, [{k: v for k, v in row.items() if k != "Detail"}
                                       for row in state.report[2]])
    if "report" in state and state.report[:2] == (ident, version):
        import numpy as np
        from matplotlib.figure import Figure

        rows = state.report[2]
        st.subheader("Last test run")
        st.dataframe(rows, hide_index=True, width="stretch")
        times = np.array([row["Time (ms)"] for row in rows if "Time (ms)" in row])
        st.caption(f"Median operation time {np.median(times):.2f} ms, including worker startup. "
                   "Sizes use UTF-8. Incorrect-key behavior is reported as an observation.")
        with st.expander("Operation timings"):
            timed = [row for row in rows if "Time (ms)" in row]
            fig = Figure(figsize=(7, 3.5), layout="constrained")
            ax = fig.subplots()
            ax.barh(np.arange(len(timed)), times, color="#444444")
            ax.set_yticks(np.arange(len(timed)), [r["Case"] + " · " + r["Operation"] for r in timed])
            ax.invert_yaxis()
            ax.set_xlabel("Elapsed time (ms)")
            st.pyplot(fig)


items = {row["id"]: row for row in library.items()}
with st.sidebar:
    st.title("AV CryptoLab")
    pages = {"Dashboard": dashboard, "Algorithm editor": editor, "Testing laboratory": laboratory,
             "Mathematical laboratory": math_lab, "Operation composer": lambda: pipeline(library),
             "Functional validation": lambda: validation_page(library),
             "Research notebook": lambda: notebook_page(library),
             "Design studio": lambda: studio_page(library)}
    page = st.radio("Workspace", list(pages))
    if page in ("Dashboard", "Algorithm editor", "Testing laboratory"):
        st.divider()
        if "next_algorithm" in state:
            state.algorithm = state.pop("next_algorithm")
        ident = st.selectbox("Algorithm", list(items), format_func=lambda i: items[i]["name"], key="algorithm")
        history = library.history(ident)
        version, source = history[0]["version"], history[0]["source"]
        family = items[ident]["family"]
        st.caption(f"Saved revision {version}")
        if family == "caesar":
            st.warning("Caesar cipher is insecure. Educational use only.")
        st.divider()
        st.caption("Run only trusted local Python. A subprocess enforces a timeout but is not a security sandbox.")
if "notice" in state:
    st.info(state.pop("notice"))
try:
    pages[page]()
except sqlite3.IntegrityError:
    st.error("That algorithm name already exists.")
except ValueError as exc:
    st.error(str(exc))
