from datetime import datetime, timezone
import secrets

import streamlit as st

from . import notebook
from .references import REFERENCES, MODERN, FORMATS, VIG, decode, encode
from .validation import check_reference, reference_run, custom_run


def record_results(label, rows):
    stamp = datetime.now(timezone.utc).isoformat()
    st.session_state.latest_validation = label, [{**row, "Run UTC": stamp} for row in rows]


def show_outputs(outputs, name, encoding, plain_format):
    for field, value in outputs.items():
        if isinstance(value, dict):
            st.write(field.capitalize())
            st.json(value)
            continue
        encrypted = field == "encrypt"
        fmt = encoding if encrypted else plain_format
        try:
            display = encode(value, fmt)
        except UnicodeDecodeError:
            fmt = "Hex"
            display = value.hex()
        st.caption(f"{'Encrypted' if encrypted else 'Recovered'} · {fmt} · {len(value)} bytes")
        st.code("\n" + display + "\n", language=None)
        if encrypted and name in MODERN:
            with st.expander("Packet components · hex"):
                st.code(f"Nonce       {value[:12].hex()}\nCiphertext  {value[12:-16].hex()}\nTag         {value[-16:].hex()}")


def validation_page(library):
    st.header("Functional validation")
    st.caption("Functional checks establish behavior on tested inputs. They cannot establish cryptographic security.")
    name = st.selectbox("Reference cipher", REFERENCES)
    modern = name in MODERN
    if modern:
        st.caption("Authenticated encryption · cryptography library · 12-byte random nonce, ciphertext, 16-byte tag")
    else:
        st.warning("Educational and insecure. This reference provides no authentication.")
    if st.button("Run reference checks"):
        rows = check_reference(name)
        record_results(name, rows)
        st.dataframe(rows, hide_index=True)
    decrypt_only = st.radio("Action", ["Encrypt and verify", "Decrypt packet"], horizontal=True) == "Decrypt packet"
    left, right = st.columns(2)
    plain_format = left.selectbox("Plaintext format", FORMATS)
    encoding = right.selectbox("Packet format", ["Base64", "Hex"])
    # Allow a full UTF-8 input plus packet overhead to round-trip as hex.
    value = st.text_area("Encoded packet" if decrypt_only else "Plaintext",
                         max_chars=2 * (4 * 262144 + 28) if decrypt_only else 262144)
    key_format = "Hex" if modern else st.selectbox("Reference key format", FORMATS)
    key_id = "reference_key_" + name
    if modern:
        if st.button("Generate test key"):
            st.session_state[key_id] = secrets.token_hex(MODERN[name])
        label = f"Reference key · {MODERN[name]} bytes in hex"
    else:
        label = "Reference key · ASCII letters" if name == VIG else "Reference key"
    key = st.text_input(label, type="password", key=key_id, max_chars=4096)
    aad = b""
    if modern:
        aad_format = st.selectbox("Associated data format", FORMATS)
        aad_input = st.text_input("Associated data", max_chars=65536)
    compare = not decrypt_only and st.checkbox("Compare a saved algorithm revision")
    if compare:
        st.caption("Run only trusted local code. The three-second subprocess timeout is not a security sandbox.")
        items = {row["id"]: row["name"] for row in library.items()}
        ident = st.selectbox("Local algorithm", list(items), format_func=items.get)
        versions = {r["version"]: r["source"] for r in library.history(ident)}
        revision = st.selectbox("Revision", list(versions))
        binary = st.checkbox("Use bytes for local inputs, key and return value")
        local_key = st.text_input("Local key in hex" if binary else "Local text key", type="password")
        st.caption("Only the reference receives associated data. The local algorithm receives its own key.")
    if not st.button("Decrypt" if decrypt_only else "Run validation", type="primary"):
        return
    data = decode(value, encoding if decrypt_only else plain_format)
    if modern:
        aad = decode(aad_input, aad_format)
    rows, outputs, error = reference_run(name, data, decode(key, key_format), aad, decrypt_only)
    title = name
    st.subheader(name)
    show_outputs(outputs, name, encoding, plain_format)
    if error:
        st.error(error)
    if compare:
        local = f"{items[ident]} · ID {ident} · revision {revision}"
        title += " / " + local
        st.subheader(local)
        try:
            selected_key = decode(local_key, "Hex") if binary else local_key
            local_rows, local_outputs, error = custom_run(local, versions[revision], data, selected_key, binary)
            rows.extend(local_rows)
            show_outputs(local_outputs, local, encoding, plain_format)
            if error:
                st.error(error)
        except ValueError as exc:
            st.error(str(exc))
            rows.append({"Algorithm": local, "Operation": "Input decoding", "Result": "Fail"})
    record_results(title, rows)
    st.dataframe(rows, hide_index=True)
    st.caption("Encryption measures completion. Round-trip decryption checks exact byte equality. Local timings include worker startup. Sizes exclude transport encoding.")


def notebook_page(library):
    st.header("Research notebook")
    state = st.session_state
    books = notebook.entries(library)
    state.setdefault("entry_id", None)
    state.setdefault("entry_revision", 0)
    state.setdefault("attached", [])

    def populate(ident):
        state.entry_id = ident
        version, doc = books[ident] if ident else (0, {})
        state.entry_revision = version
        state.attached = doc.get(notebook.RESULTS, [])
        for field in notebook.FIELDS:
            state["note_" + field] = doc.get(field, "")

    if books:
        selected = st.selectbox("Saved experiments", list(books),
                                format_func=lambda i: f"{i} · {books[i][1]['Experiment title']}")
        if st.button("Open experiment"):
            populate(selected)
    if st.button("New experiment"):
        populate(None)
    if state.entry_id and "note_Experiment title" not in state:
        populate(state.entry_id)
    st.caption("Save before leaving. Entries are stored locally in plain text. Keep secrets out of your notes.")
    if "latest_validation" in state:
        label, recent = state.latest_validation
        st.text("Latest run · " + label)
        if st.button("Attach latest results"):
            state.attached = recent
            state["note_Algorithm revision"] = label
    if state.attached:
        if st.button("Detach results"):
            state.attached = []
        else:
            st.dataframe(state.attached, hide_index=True)
    doc = {}
    for field in notebook.FIELDS:
        widget = st.text_input if field in ("Experiment title", "Algorithm revision") else st.text_area
        doc[field] = widget(field, key="note_" + field, max_chars=20000)
    doc[notebook.RESULTS] = state.attached
    if st.button("Save experiment", type="primary"):
        state.entry_id = notebook.save(library, state.entry_id, state.entry_revision, doc)
        state.entry_revision += 1
        state.notice = "Experiment saved."
        st.rerun()
    if state.entry_id:
        st.caption("Export the last saved entry")
        saved = books[state.entry_id][1]
        for col, kind, ext in zip(st.columns(3), ["JSON", "CSV", "Markdown"], ["json", "csv", "md"]):
            col.download_button(kind, notebook.export(saved, kind).encode(),
                                file_name=f"experiment-{state.entry_id}.{ext}",
                                mime={"json": "application/json", "csv": "text/csv", "md": "text/markdown"}[ext])
