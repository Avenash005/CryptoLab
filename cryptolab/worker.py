"""Private subprocess entry point."""
import json
from pathlib import Path
import sys
import traceback


def main():
    destination = Path(sys.argv[1])
    source, mode, value, key, binary, parameters = json.load(sys.stdin.buffer)
    if binary:
        value, key = bytes.fromhex(value), bytes.fromhex(key)
    namespace = {"__name__": "algorithm"}
    if parameters is not None:
        namespace["PARAMETERS"] = parameters
    try:
        exec(compile(source, "algorithm.py", "exec"), namespace)
        output = namespace[mode](value, key)
        intermediates = None
        if isinstance(output, tuple) and len(output) == 2:
            output, intermediates = output
            if not isinstance(intermediates, dict):
                raise TypeError("Intermediate values must be a JSON object.")
            json.dumps(intermediates, allow_nan=False)
        if not isinstance(output, bytes if binary else str):
            expected = "bytes" if binary else "a string"
            result = {"kind": "contract", "error": f"{mode} must return {expected}."}
        else:
            if binary:
                output = output.hex()
            else:
                output.encode("utf-8")
            result = {"output": output, "intermediates": intermediates}
    except BaseException as exc:
        frames = [f for f in traceback.extract_tb(exc.__traceback__) if f.filename == "algorithm.py"]
        where = f" on line {frames[-1].lineno}" if frames else ""
        result = {"kind": "exception", "error": f"{type(exc).__name__}{where}: {exc}"}
    destination.write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
