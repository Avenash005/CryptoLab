import streamlit as st

from . import composer
from .lessons import GUIDE, example, limits
from .maths import BASE, BITS, MODULAR, OPERATIONS, TEXT, calculate


def fields(spec, prefix):
    op = spec["op"]
    labels = {"m": "Modulus", "b": "Second operand", "order": "Position order",
              "source": "Source alphabet", "target": "Target alphabet"}
    values = {"op": op}
    params = example(op)[1]
    columns = st.columns(len(params) or 1)
    for column, name in zip(columns, params):
        key = f"{prefix}_{name}"
        if op == BASE:
            bases = ["2", "10", "16"]
            values[name] = column.selectbox(name.title() + " base", bases,
                                            index=bases.index(spec[name]), key=key)
        else:
            values[name] = column.text_input(labels.get(name, name.title()), spec[name],
                                             max_chars=256, key=key)
    return values


def guide(op):
    formula, application = GUIDE[op]
    st.code(formula, language=None)
    st.write(application)
    st.caption(limits(op))


def clock(value, modulus, result):
    import numpy as np
    from matplotlib.figure import Figure

    # Floating-point coordinates are used only for drawing.
    fig = Figure(figsize=(3.3, 3.3))
    ax = fig.subplots(subplot_kw={"projection": "polar"})
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ticks = sorted({i * modulus // min(12, modulus) for i in range(min(12, modulus))})
    ax.set_xticks([2 * np.pi * i / modulus for i in ticks], [str(i) for i in ticks], fontsize=8)
    ax.set_yticks([])
    ax.set_ylim(0, 1)
    for residue, radius, color in [(value % modulus, .63, "#999999"), (result, .94, "#161616")]:
        theta = 2 * np.pi * residue / modulus
        ax.plot([theta, theta], [0, radius], color=color, marker="o", linewidth=3)
    st.pyplot(fig, width=350)
    st.caption(f"Short hand · input residue {value % modulus}   /   Long hand · result {result}")


def details(lesson):
    st.code("\n".join(lesson.steps), language=None)
    st.text(("Reversible" if lesson.reverse else "Irreversible") + " · " + lesson.reason)
    if lesson.mapping:
        st.dataframe(lesson.mapping, hide_index=True)


def math_lab():
    st.header("Mathematical laboratory")
    op = st.selectbox("Operation", OPERATIONS)
    default, params = example(op)
    guide(op)
    left, right = st.columns([3, 2], gap="large")
    with left:
        value = st.text_input("Input", default, key="input_math_" + op, max_chars=256)
        spec = fields({"op": op, **params}, "lesson_" + op)
        try:
            lesson = calculate(value, spec)
        except ValueError as exc:
            st.error(str(exc))
            return
        st.subheader("Calculation")
        details(lesson)
    with right:
        st.subheader("Result")
        st.code(repr(lesson.output) if op in TEXT else lesson.output, language=None)
        if op in MODULAR:
            clock(int(value), int(spec["m"]), int(lesson.output))
        if op in BITS:
            width = int(spec["width"])
            st.code(f"Before  {int(value):0{width}b}\nAfter   {int(lesson.output):0{width}b}", language=None)
        if op == "XOR":
            st.write("XOR truth table")
            st.table([{"A": a, "B": b, "A XOR B": a ^ b} for a in range(2) for b in range(2)])


def trace(start, stages, lessons):
    rows = []
    for i, (spec, lesson) in enumerate(zip(stages, lessons), 1):
        params = ", ".join(f"{k}={v!r}" for k, v in spec.items() if k != "op")
        rows.append({"Step": i, "Operation": spec["op"], "Parameters": params,
                     "Input": repr(start), "Output": repr(lesson.output),
                     "Reversible": "Yes" if lesson.reverse else "No"})
        start = lesson.output
    st.dataframe(rows, hide_index=True, width="stretch")


def pipeline(library):
    st.header("Operation composer")
    state = st.session_state
    state.setdefault("stages", [])
    state.setdefault("generation", 0)
    saved = composer.saved(library)
    if saved:
        col, action = st.columns([3, 1], vertical_alignment="bottom")
        selected = col.selectbox("Saved pipelines", list(saved))
        if action.button("Load pipeline"):
            state.start_value, state.stages = composer.load(saved[selected])
            state.pipeline_name = selected
            state.generation += 1
    st.caption("Each stage reads the previous output as text. Numeric operations expect decimal digits unless a source base is selected. Up to 12 stages.")
    value = st.text_input("Starting value", key="start_value", max_chars=256)
    stages = state.stages
    choice, add = st.columns([3, 1], vertical_alignment="bottom")
    op = choice.selectbox("Add operation", OPERATIONS)
    if add.button("Add stage", disabled=len(stages) >= composer.MAX_STAGES):
        stages.append({"op": op, **example(op)[1]})
    if not stages:
        return

    move = None
    for i, spec in enumerate(stages):
        prefix = f"stage_{state.generation}_{i}"
        with st.container(border=True):
            label, up, down, remove = st.columns([5, 1, 1, 2])
            label.subheader(f"{i+1} · {spec['op']}")
            if up.button("↑", key=prefix+"up", disabled=i == 0):
                move = i, i-1
            if down.button("↓", key=prefix+"down", disabled=i == len(stages)-1):
                move = i, i+1
            if remove.button("Remove", key=prefix+"remove"):
                move = i, None
            stages[i] = fields(spec, prefix)
            with st.expander("Formula and domain"):
                guide(spec["op"])
    if move:
        previous, destination = move
        stage = stages.pop(previous)
        if destination is not None:
            stages.insert(destination, stage)
        state.generation += 1
        st.rerun()

    st.subheader("Intermediate values")
    lessons = []
    current = value
    for i, spec in enumerate(stages, 1):
        try:
            item = calculate(current, spec)
        except ValueError as exc:
            if lessons:
                trace(value, stages, lessons)
            st.error(f"Stage {i} · {spec['op']}\n{exc}")
            return
        lessons.append(item)
        current = item.output
    trace(value, stages, lessons)
    for i, lesson in enumerate(lessons, 1):
        if not lesson.reverse:
            st.warning(f"Irreversible stage {i} · {lesson.reason}")
        with st.expander(f"Calculation · {i}"):
            details(lesson)
    if st.button("Generate reverse pipeline", disabled=any(not item.reverse for item in lessons)):
        reverse, restored = composer.reverse_pipeline(value, stages)
        st.subheader("Reverse pipeline")
        trace(current, reverse, restored)
        st.text(f"Verified recovery · {restored[-1].output!r}")
    name = st.text_input("Pipeline name", key="pipeline_name", max_chars=80)
    if st.button("Replace saved pipeline" if name.strip() in saved else "Save pipeline"):
        composer.save(library, name, value, stages)
        state.notice = "Pipeline saved locally."
        st.rerun()
