import json
from .maths import calculate, OPERATIONS

MAX_STAGES = 12


def run(value, stages):
    if not 1 <= len(stages) <= MAX_STAGES:
        raise ValueError(f"Choose 1 to {MAX_STAGES} stages.")
    lessons = []
    for index, spec in enumerate(stages, 1):
        try:
            lesson = calculate(value, spec)
        except ValueError as exc:
            raise ValueError(f"Stage {index} · {spec['op']}\n{exc}") from exc
        lessons.append(lesson)
        value = lesson.output
    return lessons


def reverse_pipeline(value, stages):
    lessons = run(value, stages)
    if any(item.reverse is None for item in lessons):
        raise ValueError("Every stage must be reversible.")
    reverse = [item.reverse for item in reversed(lessons)]
    restored = run(lessons[-1].output, reverse)
    if restored[-1].output != value:
        raise ValueError("Reverse verification failed.")
    return reverse, restored


def save(library, name, value, stages):
    name = library.name(name)
    run(value, stages)
    with library.connection() as db:
        db.execute("INSERT INTO pipelines VALUES (?, ?) ON CONFLICT(name) "
                   "DO UPDATE SET payload=excluded.payload", (name, json.dumps([value, stages])))


def saved(library):
    with library.connection() as db:
        return dict(db.execute("SELECT name, payload FROM pipelines ORDER BY name"))


def load(payload):
    try:
        value, stages = json.loads(payload)
        if not isinstance(stages, list) or any(stage["op"] not in OPERATIONS for stage in stages):
            raise ValueError
        run(value, stages)
        return value, stages
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise ValueError("The saved pipeline is invalid.") from exc
