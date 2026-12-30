import math
import pytest

from cryptolab.maths import calculate, MODULAR, OPERATIONS, BITS, LIMIT
from cryptolab.lessons import example, GUIDE
from cryptolab.composer import run, reverse_pipeline, save, saved, load
from cryptolab.library import Library


def evaluate(op, value, **params):
    return calculate(str(value), {"op": op, **{k: str(v) for k, v in params.items()}})


@pytest.mark.parametrize("op", OPERATIONS)
def test_examples(op):
    value, params = example(op)
    spec = {"op": op, **params}
    lesson = calculate(value, spec)
    assert lesson.steps and lesson.reason and all(GUIDE[op])
    if lesson.reverse:
        assert reverse_pipeline(value, [spec])[1][-1].output == value


def test_euclidean_identities():
    for a in range(-10, 11):
        for b in range(-10, 11):
            if a == b == 0:
                continue
            d = math.gcd(a, b)
            assert evaluate("GCD", a, b=b).output == str(d)
            result = evaluate("Extended Euclidean", a, b=b)
            divisor, x, y = [int(part.split("=")[1]) for part in result.output.split(",")]
            assert divisor == d == x*a + y*b


def test_number_lessons():
    assert evaluate("Prime check", 0).output == "False"
    assert evaluate("Prime check", -7).output == "False"
    for n in range(1, 301):
        prime = n > 1 and all(n % d != 0 for d in range(2, n))
        assert evaluate("Prime check", n).output == str(prime)
        factors = evaluate("Prime factorization", n).output
        assert math.prod(map(int, factors.split(" × "))) == n
        count = sum(math.gcd(n, i) == 1 for i in range(n))
        assert evaluate("Euler totient", n).output == str(count)
    assert evaluate("Prime factorization", 60).output == "2 × 2 × 3 × 5"
    assert evaluate("Prime check", 999983).output == "True"
    assert evaluate("Euler totient", 1000000).output == "400000"


def test_modular_residues():
    for m in range(2, 23):
        for a in range(-2, m+1):
            for op, raw in zip(MODULAR, [a, a-3, a+3, -3*a]):
                params = {} if op == "Modular reduction" else {"b": -3}
                assert evaluate(op, a, m=m, **params).output == str(raw % m)
            if math.gcd(a, m) == 1:
                result = evaluate("Modular inverse", a, m=m)
                assert int(result.output)*a % m == 1
            else:
                with pytest.raises(ValueError, match="No inverse"):
                    evaluate("Modular inverse", a, m=m)


def test_power_domains():
    for m in range(2, 30):
        for exponent in range(8):
            results = [pow(a, exponent, m) for a in range(m)]
            for a in range(m):
                lesson = evaluate("Modular exponentiation", a, m=m, exponent=exponent)
                assert int(lesson.output) == results[a]
                assert bool(lesson.reverse) == (len(set(results)) == m)
                if lesson.reverse:
                    assert calculate(lesson.output, lesson.reverse).output == str(a)
    assert evaluate("Modular exponentiation", -3, m=997, exponent=LIMIT).output == str(pow(-3, LIMIT, 997))


@pytest.mark.parametrize("width", [1, 4, 8, 32, 64])
def test_words(width):
    mask = 2**width-1
    a, b = 149 & mask, 51 & mask
    for op, expected in zip(BITS, [a ^ b, a & b, a | b, mask ^ a]):
        lesson = evaluate(op, a, width=width, **({} if op == "NOT" else {"b": b}))
        assert int(lesson.output) == expected
        assert len(lesson.mapping) == width
    for k in (0, 1, width, width+1, LIMIT):
        shift = min(width, k)
        r = k % width
        expected = [(a << shift) & mask, a >> shift,
                    ((a << r) | (a >> (width-r))) & mask,
                    ((a >> r) | (a << (width-r))) & mask]
        for op, output in zip(BITS[4:], expected):
            lesson = evaluate(op, a, count=k, width=width)
            assert int(lesson.output) == output
            assert bool(lesson.reverse) == (op.startswith("Rotate") or k == 0)


def test_conversion_and_mapping():
    for n in (0, 1, 15, 1000, LIMIT):
        formats = {2: f"{n:b}", 10: str(n), 16: f"{n:X}"}
        for src, value in formats.items():
            for dst, expected in formats.items():
                assert evaluate("Base conversion", value, source=src, target=dst).output == expected
    assert evaluate("Permutation", "a🙂cd", order="2,0,3,1").output == "cad🙂"
    assert evaluate("Inverse permutation", "cad🙂", order="2,0,3,1").output == "a🙂cd"
    assert evaluate("Substitution", "a🙂!", source="a🙂", target="🙂a").output == "🙂a!"


@pytest.mark.parametrize("op,value,params", [
    ("Prime check", "1000001", {}), ("Prime factorization", "1000001", {}),
    ("Euler totient", "-1", {}), ("GCD", "0", {"b": 0}),
    ("Modular reduction", "7", {"m": 1}), ("Modular exponentiation", "2", {"m": 7, "exponent": -1}),
    ("NOT", "-1", {"width": 8}), ("NOT", "256", {"width": 8}),
    ("Rotate left", "1", {"width": 65, "count": 1}), ("Right shift", "1", {"width": 4, "count": -1}),
    ("Substitution", "xx", {"source": "xx", "target": "ab"}),
    ("Permutation", "ab", {"order": "1,1"}), ("Inverse permutation", "abc", {"order": "0,1"}),
    ("Base conversion", "12", {"source": 2, "target": 10}), ("GCD", "3.1", {"b": 2}),
    ("Prime check", "9"*257, {}),
])
def test_invalid(op, value, params):
    with pytest.raises(ValueError):
        evaluate(op, value, **params)


@pytest.mark.parametrize("value,spec", [
    ("007", {"op": "XOR", "width": "8", "b": "0"}),
    ("A", {"op": "Substitution", "source": "A", "target": "B"}),
    ("20", {"op": "Modular addition", "m": "7", "b": "1"}),
    ("4", {"op": "Modular multiplication", "m": "6", "b": "2"}),
    ("0", {"op": "AND", "width": "4", "b": "3"}),
    ("ff", {"op": "Base conversion", "source": "16", "target": "10"}),
])
def test_reject_loss(value, spec):
    with pytest.raises(ValueError, match="reversible"):
        reverse_pipeline(value, [spec])


def test_save_and_restore(tmp_path):
    lib = Library(tmp_path / "test.db")
    specs = [{"op": "Modular addition", "m": "13", "b": "8"},
             {"op": "Base conversion", "source": "10", "target": "2"}]
    save(lib, "Stages", "9", specs)
    start, stages = load(saved(Library(lib.path))["Stages"])
    assert [item.output for item in run(start, stages)] == ["4", "100"]
    assert reverse_pipeline(start, stages)[1][-1].output == start
    with pytest.raises(ValueError):
        run(start, stages*7)
    with pytest.raises(ValueError):
        load("invalid")
