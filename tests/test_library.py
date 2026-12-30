import sqlite3

import pytest

from cryptolab.library import Library, TEMPLATE, CAESAR


def test_revision_lifecycle(tmp_path):
    path = tmp_path / "library.db"
    lib = Library(path)
    ident = lib.create("Draft")
    lib.save(ident, CAESAR, 1)
    lib.rename(ident, "Experiment")
    with pytest.raises(ValueError, match="newer revision"):
        lib.save(ident, TEMPLATE, 1)
    with pytest.raises(sqlite3.IntegrityError):
        lib.create("experiment")
    with pytest.raises(ValueError, match="Line"):
        lib.save(ident, "def wrong(:", 2)
    assert lib.save(ident, CAESAR, 2) == 2
    lib.save(ident, TEMPLATE, 2)
    assert [r["source"] for r in Library(path).history(ident)] == [TEMPLATE, CAESAR, TEMPLATE]
