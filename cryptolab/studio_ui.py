import json

import streamlit as st
from streamlit_ace import st_ace

from . import notebook, studio
from .engine import validate
from .math_ui import pipeline
from .research_ui import notebook_page, record_results


def refresh(message):
    st.session_state.notice = message
    st.rerun()


def profile(library, ident, name, latest, versions):
    source, spec = versions[latest]
    with st.form(f"profile_{ident}_{latest}"):
        title = st.text_input("Algorithm name", name, max_chars=80)
        status = st.selectbox("Development status", studio.STATUSES, index=studio.STATUSES.index(spec["Status"]))
        updated = {label: st.text_area(label, spec[label], max_chars=20000) for label in studio.FIELDS}
        updated["Status"] = status
        st.caption("Nonsecret JSON settings are available as PARAMETERS during studio experiments.")
        settings = st.text_area("Configurable parameters", json.dumps(spec["Parameters"], indent=2), max_chars=10000)
        if st.form_submit_button("Save project", type="primary"):
            updated["Parameters"] = studio.parameters(settings)
            revision = library.save(ident, source, latest, specification=updated, name=title)
            refresh(f"Project saved at revision {revision}.")


def source_editor(library, ident, latest, versions):
    source = versions[latest][0]
    view = st.radio("Editing view", ["Full source", "encrypt", "decrypt"], horizontal=True)
    before, code, after = studio.section(source, view)
    st.caption("Save before changing views. Only saved source runs in Experiments.")
    key = f"studio_source_{ident}_{latest}_{view}"
    if st.checkbox("Plain text editor"):
        edited = st.text_area("Python source", value=code, height=360, key=key + "_text")
    else:
        st.caption("Use Apply in the highlighted editor to submit your changes before validation or saving.")
        edited = st_ace(value=code, language="python", theme="textmate", height=360, key=key)
    draft = before + edited + after
    save, check, export = st.columns(3)
    if save.button("Save source", type="primary"):
        revision = library.save(ident, draft, latest)
        refresh(f"Saved revision {revision}.")
    if check.button("Validate syntax"):
        validate(draft)
        st.success("Valid Python and function signatures.")
    export.download_button("Export source", draft.encode(), f"project-{ident}.py", "text/x-python")


def compare(library, ident, latest, versions):
    choices = sorted(versions, reverse=True)
    left, right = st.columns(2)
    old = left.selectbox("Earlier revision", choices, index=min(1, len(choices)-1))
    new = right.selectbox("Comparison revision", choices)
    for index, label in enumerate(("Python source", "Specification")):
        st.subheader(label)
        a, b = versions[old][index], versions[new][index]
        if index:
            a, b = [json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) for doc in (a, b)]
        if a == b:
            st.caption("Identical")
            continue
        for column, revision, diff in zip(st.columns(2), (old, new), studio.differences(a, b)):
            column.caption(f"Revision {revision}")
            column.code(diff, language="diff")
    st.caption("Restore copies the earlier source and specification into the current project. History is retained.")
    if st.button("Restore earlier revision", disabled=old == latest):
        version = studio.restore(library, ident, old, latest)
        refresh(f"Restored revision {old} at revision {version}.")


def display_run(rows, details):
    st.dataframe(rows, hide_index=True)
    for row, (expected, result) in zip(rows, details):
        title = f"Revision {row['Revision']} · {row['Sample']} · {row['Operation']} · {row['Result']}"
        with st.expander(title, expanded=bool(result.error) or row["Result"] == "Fail"):
            if result.error:
                st.error(result.error)
                continue
            if expected is not None:
                st.text("Expected")
                st.code(repr(expected), language=None)
            st.text("Actual")
            st.code(repr(result.output), language=None)
            if result.intermediates is not None:
                st.json(result.intermediates)
    if details[-1][1].kind == "timeout":
        st.warning("The time limit stopped this run. Remaining operations were skipped.")


def experiments(library, ident, latest, versions):
    state = st.session_state
    saved = studio.cases(library, ident)
    prefix = f"case_{ident}_"
    if saved:
        selected = st.selectbox("Saved cases", list(saved), key=prefix+"chosen",
                                format_func=lambda i: f"{i} · {saved[i]['name']}")
        if st.button("Load case"):
            case = saved[selected]
            for field, value in case.items():
                state[prefix+field] = "" if field == "expected" and value is None else value
            state[prefix+"check"] = case["expected"] is not None
            state[prefix+"key"] = ""
    left, right = st.columns(2)
    choices = sorted(versions, reverse=True)
    revision = left.selectbox("Revision to run", choices, key=prefix+"revision")
    other = right.selectbox("Compare with", [None] + [v for v in choices if v != revision],
                            format_func=lambda i: "Single revision" if i is None else str(i), key=prefix+"compare")
    mode = st.radio("Operation", ["Round trip", "Encrypt", "Decrypt"], horizontal=True, key=prefix+"mode")
    binary = st.checkbox("Binary mode · enter hex for input, key and expected value", key=prefix+"binary")
    data = st.text_area("Test input", key=prefix+"input", max_chars=65536)
    key = st.text_input("Test key", type="password", key=prefix+"key", max_chars=4096)
    check = st.checkbox("Check expected output", key=prefix+"check")
    expected = None
    if check:
        label = "Expected ciphertext" if mode != "Decrypt" else "Expected plaintext"
        expected = st.text_area(label, key=prefix+"expected", max_chars=131072)
    boundary = st.checkbox("Also test empty input and Unicode or binary boundary values", key=prefix+"boundary")
    name = st.text_input("Case name", key=prefix+"name", max_chars=80)
    case = dict(name=name, revision=revision, compare=other, binary=binary, mode=mode,
                input=data, expected=expected, boundary=boundary)
    st.caption("Save case stores input and expected output locally in plain text. Re-enter the key for replay. "
               "Round trips check recovered input. Completed means no expected value was specified.")
    run, save = st.columns(2)
    if save.button("Save case"):
        number = studio.save_case(library, ident, case)
        refresh(f"Saved case {number}.")
    if run.button("Run experiment", type="primary"):
        with st.spinner("Running saved revisions…"):
            rows, details = studio.experiment(versions, case, key)
        case_id = next((i for i, existing in saved.items() if existing == case), None)
        state.studio_run = (ident, case_id, rows, details)
        label = f"Project {ident} · revisions " + ", ".join(str(v) for v in (revision, other) if v is not None)
        record_results(label, rows)
    if state.get("studio_run", (None,))[0] == ident:
        _, case_id, rows, details = state.studio_run
        st.subheader("Last run")
        st.caption(f"Saved case {case_id}" if case_id else "Ad hoc input · save a case before running to link it")
        display_run(rows, details)
        if st.button("Save measurements"):
            studio.save_run(library, ident, case_id, rows)
            st.success("Measurements saved.")
    for run in studio.runs(library, ident):
        with st.expander(f"Saved run · {run['utc']} · case {run['case'] or 'ad hoc'}"):
            st.dataframe(run["results"], hide_index=True)


def research(library, ident, versions):
    books = notebook.entries(library)
    if books:
        entry = st.selectbox("Notebook entry", list(books),
                             format_func=lambda i: f"{i} · {books[i][1]['Experiment title']}")
        revision = st.selectbox("Link to revision", sorted(versions, reverse=True))
        if st.button("Link entry"):
            studio.link(library, ident, revision, entry)
        for link in studio.links(library, ident):
            title = books[link["entry"]][1]["Experiment title"]
            st.text(f"Revision {link['version']} · Entry {link['entry']} · {title}")
    st.divider()
    notebook_page(library)


def archive(library, ident):
    st.subheader("Research package")
    st.write("The ZIP contains source and specifications for every revision, project notes, limitations, "
             "notebook links, case definitions and saved measurements.")
    st.caption("Source, parameters, project notes and case names are exported verbatim. Keep them free of secrets. "
               "Raw notebook entries and test keys are excluded.")
    include = st.checkbox("Include saved test inputs and expected outputs")
    if st.button("Prepare ZIP"):
        payload = studio.package(library, ident, include)
        st.download_button("Download research package", payload, f"project-{ident}.zip", "application/zip")


def studio_page(library):
    st.header("Custom algorithm design studio")
    st.warning("Custom algorithms are experimental and unsuitable for sensitive information without independent security evaluation.")
    st.caption("Execute only trusted local code. A subprocess timeout is not a security sandbox.")
    with st.expander("Create project"):
        name = st.text_input("New project name", max_chars=80)
        if st.button("Create project"):
            st.session_state.studio_project = library.create(name)
            refresh("Project created with the unimplemented template.")
    names = {row["id"]: row["name"] for row in library.items()}
    ident = st.selectbox("Project", list(names), key="studio_project", format_func=names.get)
    versions = studio.history(library, ident)
    latest = max(versions)
    st.caption(f"Project ID {ident} · Revision {latest} · {versions[latest][1]['Status']}")
    pages = ["Project details", "Source", "History", "Transformations", "Experiments", "Notebook", "Export"]
    page = st.radio("Studio", pages, horizontal=True)
    if page == "Project details":
        profile(library, ident, names[ident], latest, versions)
    elif page == "Source":
        source_editor(library, ident, latest, versions)
    elif page == "History":
        compare(library, ident, latest, versions)
    elif page == "Transformations":
        st.caption("Manual stages use the shared pipeline library. They do not edit project source.")
        pipeline(library)
    elif page == "Experiments":
        experiments(library, ident, latest, versions)
    elif page == "Notebook":
        research(library, ident, versions)
    else:
        archive(library, ident)
