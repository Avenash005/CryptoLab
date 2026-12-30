"""Validate without importing. Run only explicit requests in a child interpreter."""
import ast
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter


def validate(source):
    try:
        tree = ast.parse(source, filename="algorithm.py")
        compile(tree, "algorithm.py", "exec")
    except SyntaxError as exc:
        raise ValueError(f"Line {exc.lineno}, column {exc.offset}: {exc.msg}") from exc
    functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    for name, argument in (("encrypt", "message"), ("decrypt", "ciphertext")):
        node = functions.get(name)
        if node:
            args = node.args
            if ([p.arg for p in args.posonlyargs + args.args] == [argument, "key"]
                    and not (args.vararg or args.kwarg or args.kwonlyargs)):
                continue
        raise ValueError(f"Define def {name}({argument}, key) with two positional parameters.")


@dataclass(frozen=True)
class Result:
    output: str | bytes = ""
    error: str = ""
    ms: float = 0
    kind: str = ""
    intermediates: dict | None = None


def execute(source, mode, value, key, timeout=3.0, *, parameters=None):
    start = perf_counter()

    def failure(kind, message):
        return Result(error=message, ms=(perf_counter() - start) * 1000, kind=kind)

    try:
        validate(source)
        if mode not in ("encrypt", "decrypt"):
            raise ValueError("Choose encrypt or decrypt.")
    except ValueError as exc:
        return failure("validation", str(exc))
    binary = isinstance(value, bytes)
    if binary != isinstance(key, bytes):
        return failure("contract", "Use matching input and key types.")
    if binary:
        value, key = value.hex(), key.hex()
    with tempfile.TemporaryDirectory() as folder:
        reply = Path(folder) / "result.json"
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(Path(__file__).with_name("worker.py")), str(reply)],
                input=json.dumps([source, mode, value, key, binary, parameters]).encode("ascii"),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                cwd=folder, timeout=timeout, check=False,
            )
            if proc.returncode or not reply.exists():
                return failure("worker", f"Worker stopped without a result (exit {proc.returncode}).")
            data = json.loads(reply.read_text(encoding="utf-8"))
            if binary and "output" in data:
                data["output"] = bytes.fromhex(data["output"])
            return Result(**data, ms=(perf_counter() - start) * 1000)
        except subprocess.TimeoutExpired:
            return failure("timeout", f"Execution exceeded {timeout:g} seconds. Worker stopped.")
        except (OSError, ValueError) as exc:
            return failure("worker", f"Worker error: {exc}")
