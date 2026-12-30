import csv
from datetime import datetime, timezone
from io import StringIO
import json

FIELDS = ["Experiment title", "Research hypothesis", "Mathematical formulas",
          "Algorithm revision", "Observations", "Personal conclusions", "Markdown notes"]
RESULTS = "Functional test results"


def entries(library):
    with library.connection() as db:
        rows = db.execute("SELECT id, revision, document FROM notebooks ORDER BY id DESC")
        return {row["id"]: (row["revision"], json.loads(row["document"])) for row in rows}


def save(library, ident, revision, document):
    if not document[FIELDS[0]].strip():
        raise ValueError("Enter an experiment title.")
    payload = json.dumps({**document, "Saved UTC": datetime.now(timezone.utc).isoformat()})
    with library.connection() as db:
        if ident is None:
            return db.execute("INSERT INTO notebooks(revision, document) VALUES (1, ?)", (payload,)).lastrowid
        updated = db.execute("UPDATE notebooks SET document=?, revision=revision+1 WHERE id=? AND revision=?",
                             (payload, ident, revision))
        if updated.rowcount != 1:
            raise ValueError("Another session edited this entry. Reload before saving.")
        return ident


def export(document, kind):
    if kind == "JSON":
        return json.dumps(document, ensure_ascii=False, indent=2)
    rows = document.get(RESULTS, [])
    metadata = {k: v for k, v in document.items() if k != RESULTS}
    if kind == "CSV":
        buffer = StringIO(newline="")
        fields = list(metadata) + list(dict.fromkeys(k for row in rows for k in row))
        writer = csv.DictWriter(buffer, fieldnames=fields)
        writer.writeheader()
        for row in rows or [{}]:
            combined = {**metadata, **row}
            for k, v in combined.items():
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
                    combined[k] = "'" + v
            writer.writerow(combined)
        return buffer.getvalue()
    if kind != "Markdown":
        raise ValueError("Unknown export type.")
    parts = ["# " + metadata.pop(FIELDS[0])]
    for field, value in metadata.items():
        parts.extend(["## " + field, value])
    parts.append("## " + RESULTS)
    if rows:
        columns = list(dict.fromkeys(k for row in rows for k in row))
        parts.append("| " + " | ".join(columns) + " |\n| " + " | ".join(["---"] * len(columns)) + " |\n" +
                     "\n".join("| " + " | ".join(str(row.get(k, "")).replace("|", r"\|")
                                                 for k in columns) + " |" for row in rows))
    return "\n\n".join(parts)
