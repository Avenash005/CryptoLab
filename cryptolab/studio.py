"""Project history, explicit functional experiments and local research archives."""
import ast
from datetime import datetime, timezone
import difflib
from io import BytesIO
import json
from zipfile import ZipFile, ZIP_DEFLATED

from .engine import execute
from .references import decode

FIELDS = ("Description", "Mathematical specification", "Design assumptions", "Supported input types",
          "Key format and length", "Research notes", "Known limitations")
STATUSES = ("Draft", "In development", "Testing", "Archived")
DEFAULTS = {**dict.fromkeys(FIELDS, ""), "Status": STATUSES[0], "Parameters": {}}


def parameters(text):
    try:
        obj = json.loads(text)
        if not isinstance(obj, dict):
            raise ValueError
        json.dumps(obj, allow_nan=False)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Parameters must be a finite JSON object.") from exc
    return obj


def history(library, ident):
    with library.connection() as db:
        specs = dict(db.execute("SELECT version,document FROM specifications WHERE algorithm=?", (ident,)))
        rows = db.execute("SELECT version,source FROM revisions WHERE algorithm=? ORDER BY version", (ident,))
        result = {}
        active = DEFAULTS
        for revision, source in rows:
            if revision in specs:
                active = json.loads(specs[revision])
            result[revision] = (source, active)
        return result


def restore(library, ident, revision, current):
    source, spec = history(library, ident)[revision]
    return library.save(ident, source, current, specification=spec)


def section(source, function):
    """Retain every line outside the selected top-level function verbatim."""
    if function == "Full source":
        return "", source, ""
    nodes = [node for node in ast.parse(source).body
             if isinstance(node, ast.FunctionDef) and node.name == function]
    if len(nodes) != 1:
        raise ValueError("Use Full source for multiple definitions of the same function.")
    node = nodes[0]
    lines = source.splitlines(keepends=True)
    start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
    end = node.end_lineno
    return "".join(lines[:start]), "".join(lines[start:end]), "".join(lines[end:])


def differences(before, after):
    left, right = before.splitlines(), after.splitlines()
    pairs = []
    for tag, i, j, k, end in difflib.SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        for offset in range(max(j-i, end-k)):
            old = f"{i+offset+1:4}  {left[i+offset]}" if i+offset < j else ""
            new = f"{k+offset+1:4}  {right[k+offset]}" if k+offset < end else ""
            mark = " " if tag == "equal" else "-"
            pairs.append((mark + old if old else "", (" " if tag == "equal" else "+") + new if new else ""))
    return tuple("\n".join(pair[col] for pair in pairs) for col in (0, 1))


def cases(library, ident):
    with library.connection() as db:
        rows = db.execute("SELECT id,document FROM studio_cases WHERE algorithm=? ORDER BY id DESC", (ident,))
        return {i: json.loads(doc) for i, doc in rows}


def case_values(case):
    binary = case["binary"]
    value = decode(case["input"], "Hex") if binary else case["input"]
    expected = case["expected"]
    if expected is not None and binary:
        expected = decode(expected, "Hex")
    return value, expected


def save_case(library, ident, case):
    case_values(case)
    stored = {field: case[field] for field in ("mode", "binary", "input", "expected", "revision", "compare", "boundary")}
    stored["name"] = library.name(case["name"])
    with library.connection() as db:
        return db.execute("INSERT INTO studio_cases(algorithm,document) VALUES (?,?)",
                          (ident, json.dumps(stored))).lastrowid


def size(value):
    return len(value if isinstance(value, bytes) else value.encode())


def experiment(versions, case, key):
    value, expected = case_values(case)
    if case["binary"]:
        key = decode(key, "Hex")
    samples = [("Selected", value, expected)]
    if case["boundary"]:
        edge = b"\x00\xff" if case["binary"] else "é🌙\x00"
        samples.extend([("Empty", value[:0], None), ("Boundary", edge, None)])
    rows, details = [], []
    for rev in dict.fromkeys([case["revision"], case["compare"]]):
        if rev is None:
            continue
        source, spec = versions[rev]
        for label, sample, target in samples:
            current = sample
            modes = ["encrypt", "decrypt"] if case["mode"] == "Round trip" else [case["mode"].lower()]
            for operation in modes:
                result = execute(source, operation, current, key, parameters=spec["Parameters"])
                wanted = sample if len(modes) == 2 and operation == "decrypt" else target
                status = "Completed"
                if result.error:
                    status = "Error"
                elif wanted is not None:
                    status = "Pass" if result.output == wanted else "Fail"
                rows.append({"Revision": rev, "Sample": label, "Operation": operation, "Result": status,
                             "Input (B)": size(current), "Output (B)": None if result.error else size(result.output),
                             "Time (ms)": round(result.ms, 3)})
                details.append((wanted, result))
                if result.error:
                    break
                current = result.output
            if result.kind == "timeout":
                return rows, details
    return rows, details


def save_run(library, ident, case_id, rows):
    columns = ("Revision", "Sample", "Operation", "Result", "Input (B)", "Output (B)", "Time (ms)")
    safe_rows = [{key: row[key] for key in columns} for row in rows]
    run = {"case": case_id, "utc": datetime.now(timezone.utc).isoformat(), "results": safe_rows}
    with library.connection() as db:
        db.execute("INSERT INTO studio_runs(algorithm,document) VALUES (?,?)", (ident, json.dumps(run)))


def runs(library, ident):
    with library.connection() as db:
        return [json.loads(row[0]) for row in db.execute(
            "SELECT document FROM studio_runs WHERE algorithm=? ORDER BY id DESC", (ident,))]


def link(library, ident, revision, entry):
    with library.connection() as db:
        db.execute("INSERT OR IGNORE INTO notebook_links SELECT ?,?,? "
                   "WHERE EXISTS(SELECT 1 FROM revisions WHERE algorithm=? AND version=?) "
                   "AND EXISTS(SELECT 1 FROM notebooks WHERE id=?)", (ident, revision, entry, ident, revision, entry))


def links(library, ident):
    with library.connection() as db:
        return [dict(row) for row in db.execute(
            "SELECT version, entry FROM notebook_links WHERE algorithm=? ORDER BY version,entry", (ident,))]


def package(library, ident, include_data=False):
    history_map = history(library, ident)
    latest = max(history_map)
    documents = cases(library, ident)
    if not include_data:
        for case in documents.values():
            case["has_expected"] = case["expected"] is not None
            del case["input"], case["expected"]
    project = next(row for row in library.items() if row["id"] == ident)
    manifest = {"project": ident, "name": project["name"], "current_revision": latest,
                "revisions": list(history_map), "notebook_links": links(library, ident),
                "includes_case_values": include_data}
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("algorithm.py", history_map[latest][0])
        files = {"project": manifest, "specification": history_map[latest][1],
                 "functional_cases": documents, "functional_results": runs(library, ident)}
        for revision, (source, spec) in history_map.items():
            archive.writestr(f"history/{revision}.py", source)
            files[f"history/{revision}"] = spec
        for name, doc in files.items():
            archive.writestr(name + ".json", json.dumps(doc, ensure_ascii=False, indent=2))
    return buffer.getvalue()
