import csv
from io import StringIO
import json

import pytest

from cryptolab import notebook
from cryptolab.library import Library, TEMPLATE
from cryptolab.references import MODERN, REFERENCES, VIG, XOR, encrypt, decrypt, encode, decode
from cryptolab.validation import check_reference, reference_run, custom_run
from cryptolab.vectors import VECTORS, known_answer


@pytest.mark.parametrize("name", REFERENCES)
def test_public_vector(name, monkeypatch):
    key, message, aad, nonce, expected = VECTORS[name]
    assert known_answer(name)
    assert all(row["Result"] == "Pass" for row in check_reference(name))
    if name in MODERN:
        monkeypatch.setattr("cryptolab.references.secrets.token_bytes", lambda count: nonce)
    assert encrypt(name, message, key, aad) == nonce + expected
    assert decrypt(name, nonce + expected, key, aad) == message


@pytest.mark.parametrize("name", REFERENCES)
@pytest.mark.parametrize("message", [b"", "🌙 தமிழ் é".encode(), bytes(range(256))])
def test_round_trip(name, message):
    key = VECTORS[name][0]
    aad = b"\x00header" if name in MODERN else b""
    rows, outputs, error = reference_run(name, message, key, aad)
    assert not error and outputs["decrypt"] == message
    assert rows[0]["Output (B)"] == len(message) + (28 if name in MODERN else 0)
    assert rows[1]["Output (B)"] == len(message)
    assert all(row["Time (ms)"] >= 0 and row["Result"] == "Pass" for row in rows)
    for encoding in ("Base64", "Hex"):
        assert decode(encode(outputs["encrypt"], encoding), encoding) == outputs["encrypt"]


@pytest.mark.parametrize("name", MODERN)
def test_authentication_and_nonce(name):
    key = bytes(MODERN[name])
    packet = encrypt(name, b"test", key, b"aad")
    assert packet[:12] != encrypt(name, b"test", key, b"aad")[:12]
    for index in (0, 12, len(packet)-1):
        corrupt = bytearray(packet)
        corrupt[index] ^= 1
        with pytest.raises(ValueError, match="Authentication failed"):
            decrypt(name, bytes(corrupt), key, b"aad")
    for wrong, aad in [(key, b""), (b"x"*len(key), b"aad")]:
        with pytest.raises(ValueError, match="Authentication failed"):
            decrypt(name, packet, wrong, aad)
    with pytest.raises(ValueError, match="Incomplete"):
        decrypt(name, packet[:27], key)
    for length in (0, 15, 16, 24, 32, 33):
        if length != len(key):
            for call in (encrypt, decrypt):
                with pytest.raises(ValueError, match="exactly"):
                    call(name, packet, bytes(length))


def test_educational_and_encoding_errors():
    for name in (VIG, XOR):
        with pytest.raises(ValueError):
            encrypt(name, b"", b"")
        with pytest.raises(ValueError):
            encrypt(name, b"data", b"abc", b"aad")
    with pytest.raises(ValueError):
        encrypt(VIG, b"data", b"key1")
    for fmt in ("Hex", "Base64"):
        with pytest.raises(ValueError):
            decode("!!", fmt)


def test_explicit_values_and_binary_contract():
    source = """def encrypt(message, key):
    return message, {"input bytes": len(message)}

def decrypt(ciphertext, key):
    return ciphertext
"""
    rows, outputs, error = custom_run("Test", source, b"\xff\x00", b"k", True)
    assert not error and rows[-1]["Result"] == "Pass"
    assert outputs["encrypt intermediates"] == {"input bytes": 2}
    assert outputs["decrypt"] == b"\xff\x00"
    assert "NotImplementedError" in custom_run("Template", TEMPLATE, b"", "", False)[2]


def test_notebook_storage_and_export(tmp_path):
    library = Library(tmp_path / "notes.db")
    doc = {k: "Test, 🌙\nSecond line" for k in notebook.FIELDS}
    key = b"PRIVATE_TEST_KEY"
    rows, _, _ = reference_run("AES-128-GCM", b"private message", key, b"private header")
    doc[notebook.RESULTS] = rows
    ident = notebook.save(library, None, 0, doc)
    doc["Markdown notes"] = "## Updated"
    notebook.save(library, ident, 1, doc)
    with pytest.raises(ValueError, match="Another session"):
        notebook.save(library, ident, 1, doc)
    version, entry = notebook.entries(Library(library.path))[ident]
    assert version == 2
    assert json.loads(notebook.export(entry, "JSON")) == entry
    table = list(csv.DictReader(StringIO(notebook.export(entry, "CSV"))))
    assert len(table) == 2 and table[0]["Experiment title"] == doc["Experiment title"]
    assert "## Updated" in notebook.export(entry, "Markdown")
    for kind in ["CSV", "Markdown", "JSON"]:
        report = notebook.export(entry, kind)
        for secret in (key.decode(), key.hex(), "private message", "private header"):
            assert secret not in report
