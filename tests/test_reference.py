import pytest

from cryptolab.examples.caesar import encrypt, decrypt
from cryptolab.lab import run_suite
from cryptolab.library import CAESAR


@pytest.mark.parametrize("message,key,cipher", [
    ("Hello, World!", "3", "Khoor, Zruog!"), ("AaZz", "-1", "ZzYy"),
    ("", "5", ""), ("éß中🙂\t\n", "56", "éß中🙂\t\n"),
    ("azAZ", "53", "baBA"),
])
def test_reference_pair(message, key, cipher):
    assert encrypt(message, key) == cipher
    assert decrypt(cipher, key) == message


def test_invalid_key():
    with pytest.raises(ValueError):
        encrypt("abc", "three")


def test_suite():
    rows = run_suite(CAESAR, "Hi 🌙", "3", "4", "Kl 🌙")
    assert [r["Result"] for r in rows].count("Pass") == 7
    wrong, = [r for r in rows if r["Case"] == "Incorrect key"]
    assert wrong["Detail"] == "Returned different text."
    assert rows[0]["Input (B)"] == rows[0]["Output (B)"] == 7
