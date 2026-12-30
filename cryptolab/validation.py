"""Functional checks with separate display-only and reportable data."""
from time import perf_counter

from .engine import execute
from .references import encrypt, decrypt, MODERN, AuthenticationError
from .vectors import known_answer


def measure(rows, algorithm, operation, size, output_size, elapsed, passed):
    rows.append({"Algorithm": algorithm, "Operation": operation, "Result": "Pass" if passed else "Fail",
                 "Input (B)": size, "Output (B)": output_size, "Time (ms)": round(elapsed, 6)})


def reference_run(name, data, key, aad, decrypt_only=False):
    rows = []
    outputs = {}
    operations = [decrypt] if decrypt_only else [encrypt, decrypt]
    current = data
    for operation in operations:
        start = perf_counter()
        try:
            result = operation(name, current, key, aad)
        except ValueError as exc:
            measure(rows, name, operation.__name__, len(current), None,
                    (perf_counter() - start) * 1000, False)
            return rows, outputs, str(exc)
        elapsed = (perf_counter() - start) * 1000
        matched = decrypt_only or operation == encrypt or result == data
        measure(rows, name, operation.__name__, len(current), len(result), elapsed, matched)
        outputs[operation.__name__] = result
        current = result
    return rows, outputs, ""


def check_reference(name):
    rows = []
    start = perf_counter()
    try:
        passed = known_answer(name)
    except ValueError:
        passed = False
    measure(rows, name, "Known answer", None, None, (perf_counter()-start)*1000, passed)
    if name in MODERN:
        key = bytes(MODERN[name])
        packet = encrypt(name, b"validation", key, b"header")
        changed = packet[:-1] + bytes([packet[-1] ^ 1])
        for label, sample, aad in [("Changed tag", changed, b"header"),
                                   ("Changed AAD", packet, b"other")]:
            start = perf_counter()
            rejected = False
            try:
                decrypt(name, sample, key, aad)
            except AuthenticationError:
                rejected = True
            measure(rows, name, label + " rejected", len(sample), None,
                    (perf_counter() - start) * 1000, rejected)
    return rows


def custom_run(label, source, data, key, binary):
    rows = []
    outputs = {}
    current = data if binary else data.decode()
    for mode in ("encrypt", "decrypt"):
        result = execute(source, mode, current, key)
        size = len(current if binary else current.encode())
        if result.error:
            measure(rows, label, mode, size, None, result.ms, False)
            return rows, outputs, result.error
        raw = result.output if binary else result.output.encode()
        measure(rows, label, mode, size, len(raw), result.ms, mode == "encrypt" or raw == data)
        outputs[mode] = raw
        if result.intermediates is not None:
            outputs[mode + " intermediates"] = result.intermediates
        current = result.output
    return rows, outputs, ""
