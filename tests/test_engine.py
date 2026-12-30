import os

import pytest

from cryptolab.engine import execute, validate
from cryptolab.library import CAESAR, TEMPLATE


def test_subprocess_and_print_capture():
    source = CAESAR + "\ndef encrypt(message, key):\n    print('log')\n    return str(__import__('os').getpid())"
    result = execute(source, "encrypt", "", "")
    assert not result.error and result.ms > 0
    assert int(result.output) != os.getpid()


@pytest.mark.parametrize("source,problem", [
    ("def encrypt(:", "Line 1"), ("x = 1", "Define def encrypt"),
    (CAESAR + "\nreturn 1", "outside function"),
])
def test_invalid_source(source, problem):
    result = execute(source, "encrypt", "", "")
    assert result.kind == "validation" and problem in result.error


def test_no_execution_during_validation():
    validate("raise SystemExit(1)\n" + CAESAR)


def test_timeout_and_recovery():
    result = execute("while True: pass\n" + CAESAR, "encrypt", "", "", timeout=0.4)
    assert result.kind == "timeout" and "0.4 seconds" in result.error
    assert execute(CAESAR, "encrypt", "abc", "3").output == "def"


@pytest.mark.parametrize("mode", ["encrypt", "decrypt"])
def test_unimplemented_template(mode):
    result = execute(TEMPLATE, mode, "data", "key")
    assert result.kind == "exception"
    assert "NotImplementedError on line" in result.error


def test_return_contract():
    source = CAESAR + "\ndef encrypt(message, key): return 123"
    assert execute(source, "encrypt", "", "").kind == "contract"
