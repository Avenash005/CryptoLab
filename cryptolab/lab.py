from .engine import execute


def run_suite(source, message, key, wrong_key, expected=None):
    rows = []

    def record(case, mode, value, test_key, target=None, wrong=False):
        result = execute(source, mode, value, test_key)
        status = "Fail" if result.error else "Pass"
        detail = result.error or "Returned text."
        if wrong and (not result.error or result.kind == "exception"):
            status = "Observed"
            detail = result.error or ("Recovered original text." if result.output == message
                                      else "Returned different text.")
        elif not result.error and target is not None:
            matched = result.output == target
            status = "Pass" if matched else "Fail"
            detail = "Exact match." if matched else f"Expected {target!r}, received {result.output!r}."
        rows.append({"Case": case, "Operation": mode, "Result": status,
                     "Time (ms)": round(result.ms, 2), "Input (B)": len(value.encode()),
                     "Output (B)": None if result.error else len(result.output.encode()), "Detail": detail})
        return result

    for case, value in (("Selected input", message), ("Empty input", ""),
                        ("Unicode & symbols", "नमस्ते 🌙 é e\u0301\n\t!@#{}")):
        enc = record(case, "encrypt", value, key, expected if case == "Selected input" else None)
        if enc.error:
            rows.append({"Case": case, "Operation": "round trip", "Result": "Skipped",
                         "Detail": "Encryption produced no ciphertext."})
        else:
            record(case + " round trip", "decrypt", enc.output, key, value)
            if case == "Selected input":
                record("Incorrect key", "decrypt", enc.output, wrong_key, wrong=True)
    if expected is not None:
        record("Known ciphertext", "decrypt", expected, key, message)
    return rows
