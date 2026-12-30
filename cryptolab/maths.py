"""Bounded integer and text lessons shared by the two Streamlit pages."""
from dataclasses import dataclass, field
from math import gcd
import re

from .lessons import BASE, BITS, MODULAR, NUMBER, OPERATIONS, TEXT, example

LIMIT = 2**64 - 1
SMALL = 1_000_000


@dataclass
class Lesson:
    output: str
    steps: list[str]
    reason: str
    reverse: dict | None = None
    mapping: list[dict] = field(default_factory=list)


def integer(raw, label="Input", low=-LIMIT, high=LIMIT):
    if not isinstance(raw, str) or not re.fullmatch(r"-?[0-9]{1,20}", raw):
        raise ValueError(f"{label} requires a decimal integer of up to 20 digits.")
    n = int(raw)
    if not low <= n <= high:
        raise ValueError(f"{label} must be between {low} and {high}.")
    return n


def euclid(a, b, steps):
    r, s = abs(a), abs(b)
    x, u = (-1 if a < 0 else 1), 0
    y, v = 0, (-1 if b < 0 else 1)
    while s:
        q, remainder = divmod(r, s)
        steps.append(f"{r} = {q} × {s} + {remainder}   |   coefficients ({x}, {y}) − {q} × ({u}, {v}) = ({x-q*u}, {y-q*v})")
        r, s = s, remainder
        x, u = u, x - q*u
        y, v = v, y - q*v
    steps.append(f"gcd = {r} = ({x}) × {a} + ({y}) × {b}")
    return r, x, y


def factors(n, steps):
    primes = []
    divisor = 2
    start = divisor
    while divisor * divisor <= n:
        if n % divisor:
            divisor += 1
            continue
        if start < divisor:
            steps.append(f"No divisor from {start} through {divisor-1} divides {n}.")
        steps.append(f"{n} ÷ {divisor} = {n // divisor}")
        n //= divisor
        primes.append(divisor)
        start = divisor
    if start < divisor:
        steps.append(f"No divisor from {start} through {divisor-1} divides {n}.")
    if n > 1:
        steps.append(f"{divisor}² > {n}. Remaining prime = {n}.")
        primes.append(n)
    return primes


def number_lesson(op, a, params):
    steps = []
    if op in ("GCD", "Extended Euclidean"):
        b = integer(params["b"], "Second integer")
        if a == b == 0:
            raise ValueError("Choose at least one nonzero integer.")
        d, x, y = euclid(a, b, steps)
        output = str(d) if op == "GCD" else f"gcd = {d}, x = {x}, y = {y}"
        return Lesson(output, steps, "Different inputs can yield the same gcd or coefficient triple.")
    if op == "Prime check" and a < 2:
        return Lesson("False", [f"{a} < 2. Primes are integers greater than one."],
                      "Many integers share each truth value.")
    if not 1 <= a <= SMALL:
        raise ValueError(f"Use an integer from 1 through {SMALL}.")
    primes = factors(a, steps)
    if a == 1:
        steps.append("1 is a unit. Its prime factor list is empty.")
    if op == "Prime check":
        steps.append(f"Count of prime factors with multiplicity = {len(primes)}.")
        return Lesson(str(len(primes) == 1), steps, "Many integers share each truth value.")
    if op == "Prime factorization":
        product = " × ".join(map(str, primes)) or "1"
        steps.append(f"{a} = {product}")
        return Lesson(product, steps, "Multiplying the factors recovers the positive integer.",
                      {"op": "Multiply factors"})
    result = a
    for p in sorted(set(primes)):
        steps.append(f"{result} − {result} ÷ {p} = {result - result // p}")
        result -= result // p
    return Lesson(str(result), steps, "Distinct integers can have equal counts of coprime residues.")


def modular(op, a, params):
    m = integer(params["m"], "Modulus", 2, SMALL)
    steps = [f"{a} = {a // m} × {m} + {a % m}"]
    reverse = None
    reason = "Reducing arbitrary integers merges values differing by the modulus."
    if op == "Modular reduction":
        return Lesson(str(a % m), steps, reason)
    if op == "Modular inverse":
        d, x, _ = euclid(a, m, steps)
        if d != 1:
            raise ValueError("\n".join(steps + [f"No inverse exists because gcd = {d}."]))
        result = x % m
        steps.append(f"{x} mod {m} = {result}. Check ({a} × {result}) mod {m} = 1.")
        reverse = {"op": op, **params}
        reason = "Inversion undoes itself on coprime residues."
    elif op == "Modular exponentiation":
        exponent = integer(params["exponent"], "Exponent", 0, LIMIT)
        result = 1
        steps.append(f"Read exponent {exponent:b} from left to right. Start at 1.")
        for bit in f"{exponent:b}":
            square = result * result % m
            steps.append(f"Bit {bit} → {result}² mod {m} = {square}")
            result = square
            if bit == "1":
                result = square * a % m
                steps.append(f"  {square} × {a} mod {m} = {result}")
        reason = "This power map merges residues on the full residue domain."
        if exponent == 1:
            reverse = {"op": op, **params}
            reason = "Exponent 1 leaves each residue unchanged."
        elif exponent > 1:
            primes = factors(m, [])
            if len(set(primes)) == len(primes):
                phi = m
                for p in primes:
                    phi -= phi // p
                if gcd(exponent, phi) == 1:
                    undo = pow(exponent, -1, phi) if phi > 1 else 1
                    reverse = {"op": op, "m": str(m), "exponent": str(undo)}
                    reason = f"Square-free modulus and gcd(exponent, φ) = 1. Inverse exponent = {undo}."
    else:
        b = integer(params["b"], "Operand")
        if op == "Modular multiplication":
            raw = a * b
            symbol = "×"
            reason = "A multiplier sharing a factor with the modulus merges residues."
            if gcd(b, m) == 1:
                reverse = {"op": op, "m": str(m), "b": str(pow(b, -1, m))}
                reason = "A coprime multiplier has a unique modular inverse."
        else:
            add = op == "Modular addition"
            raw = a + b if add else a - b
            symbol = "+" if add else "−"
            reverse = {"op": "Modular subtraction" if add else "Modular addition", **params}
            reason = "The opposite translation restores each residue."
        result = raw % m
        steps.append(f"({a} {symbol} {b}) mod {m} = {raw} mod {m} = {result}")
    if not 0 <= a < m:
        reverse = None
        reason = "The input lies outside 0…m−1. Reduction loses its quotient."
    return Lesson(str(result), steps, reason, reverse)


def bits(op, value, params):
    width = integer(params["width"], "Width", 1, 64)
    mask = (1 << width) - 1
    a = integer(value, "Word", 0, mask)
    steps = [f"Mask = 2^{width} − 1 = {mask}", f"Input   {a:0{width}b}"]
    reverse = {"op": op, **params}
    reason = "Repeating this operation restores every bit."
    positions = list(range(width))
    if op in ("XOR", "AND", "OR"):
        b = integer(params["b"], "Operand", 0, mask)
        result = {"XOR": a ^ b, "AND": a & b, "OR": a | b}[op]
        steps.append(f"{op:<8}{b:0{width}b}")
        if (op == "AND" and b != mask) or (op == "OR" and b):
            reverse = None
            reason = "The mask forces some output bits regardless of their original values."
    elif op == "NOT":
        result = a ^ mask
        steps.append(f"XOR     {mask:0{width}b}")
    else:
        count = integer(params["count"], "Count", 0, LIMIT)
        left = op in ("Left shift", "Rotate left")
        rotation = op.startswith("Rotate")
        distance = count % width if rotation else min(count, width)
        offset = distance if left else -distance
        positions = [i + offset for i in positions]
        if rotation:
            positions = [i % width for i in positions]
            reverse["op"] = "Rotate right" if left else "Rotate left"
            reason = "Rotate in the opposite direction by the same count."
            steps.append(f"Wrap distance = {count} mod {width} = {distance}")
        else:
            steps.append(f"Discard {distance} bits and fill with zeros.")
            if count:
                reverse = None
                reason = "Discarded bits cannot be inferred from the shifted word."
        word = f"{a:0{width}b}"
        result = int("".join(word[i] if 0 <= i < width else "0" for i in positions), 2)
    steps.append(f"Output  {result:0{width}b} = {result}")
    mapping = [{"Output bit": width-1-i, "Source bit": str(width-1-j) if 0 <= j < width else "zero fill",
                "Result": (result >> (width-1-i)) & 1} for i, j in enumerate(positions)]
    return Lesson(str(result), steps, reason, reverse, mapping)


def convert(value, params):
    bases = {"2": "01", "10": "0123456789", "16": "0123456789ABCDEF"}
    src, dst = params["source"], params["target"]
    if src not in bases or dst not in bases:
        raise ValueError("Select base 2, 10 or 16.")
    if not value or not value.isascii() or any(c not in bases[src] for c in value.upper()):
        raise ValueError(f"Enter unsigned base-{src} digits without a prefix.")
    n = 0
    steps = []
    for c in value.upper():
        digit = bases[src].index(c)
        steps.append(f"{n} × {src} + {digit} = {n * int(src) + digit}")
        n = n * int(src) + digit
        if n > LIMIT:
            raise ValueError("Value exceeds 64 bits.")
    output = ""
    while n or not output:
        q, r = divmod(n, int(dst))
        steps.append(f"{n} = {q} × {dst} + {r} → prepend {bases[dst][r]}")
        output = bases[dst][r] + output
        n = q
    reverse = {"op": BASE, "source": dst, "target": src}
    reason = "Swap the bases to restore canonical digits."
    if value != value.upper() or (len(value) > 1 and value.startswith("0")):
        reverse = None
        reason = "Leading zeros and letter case are lost during normalization."
    return Lesson(output, steps, reason, reverse)


def text_lesson(op, value, params):
    if op == "Substitution":
        source, target = params["source"], params["target"]
        if not source or len(set(source)) != len(source) or len(source) != len(target):
            raise ValueError("Use unique source characters and an equally long target.")
        table = dict(zip(source, target))
        mapping = [{"Source": repr(c), "Target": repr(d)} for c, d in table.items()]
        output = "".join(table.get(c, c) for c in value)
        steps = [f"{i}   {c!r} → {d!r}" for i, (c, d) in enumerate(zip(value, output))]
        reverse = None
        reason = "Duplicate targets or collisions with unchanged characters lose information."
        if set(source) == set(target):
            reverse = {"op": op, "source": target, "target": source}
            reason = "The target rearranges the source alphabet. Swap the alphabets to undo."
        return Lesson(output, steps or ["Empty text maps to empty text."], reason, reverse, mapping)
    order = [integer(token.strip(), "Index", 0, 63) for token in params["order"].split(",")]
    if sorted(order) != list(range(len(value))):
        raise ValueError("List each zero-based input position exactly once, separated by commas.")
    inverse = [0] * len(order)
    steps = []
    for i, j in enumerate(order):
        inverse[j] = i
        steps.append(f"inverse[{j}] = {i}")
    if op == "Inverse permutation":
        order = inverse
    mapping = [{"Output position": i, "Input position": j, "Character": repr(value[j])}
               for i, j in enumerate(order)]
    steps.extend(f"out[{i}] = input[{j}] = {value[j]!r}" for i, j in enumerate(order))
    reverse = {"op": "Inverse permutation" if op == "Permutation" else "Permutation", **params}
    return Lesson("".join(value[j] for j in order), steps,
                  "Each position occurs once. The inverse swaps input and output positions.", reverse, mapping)


def calculate(value, spec):
    if not isinstance(spec, dict) or spec.get("op") not in OPERATIONS + ["Multiply factors"]:
        raise ValueError("Unknown operation.")
    op = spec["op"]
    params = {k: v for k, v in spec.items() if k != "op"}
    required = {} if op == "Multiply factors" else example(op)[1]
    if params.keys() != required.keys():
        raise ValueError(f"Invalid parameters for {op}.")
    if not isinstance(value, str) or len(value) > 256 or any(
            not isinstance(v, str) or len(v) > 256 for v in params.values()):
        raise ValueError("Each field accepts at most 256 characters.")
    if op in BITS:
        lesson = bits(op, value, params)
    elif op in TEXT:
        return text_lesson(op, value, params)
    elif op == BASE:
        return convert(value, params)
    elif op == "Multiply factors":
        product = 1
        steps = []
        for token in value.split(" × "):
            factor = integer(token, "Factor", 1, SMALL)
            steps.append(f"{product} × {factor} = {product * factor}")
            product *= factor
            if product > SMALL:
                raise ValueError("Product exceeds the factorization limit.")
        return Lesson(str(product), steps, "Reconstruct the original product.", {"op": "Prime factorization"})
    elif op in MODULAR:
        lesson = modular(op, integer(value), params)
    elif op in NUMBER:
        lesson = number_lesson(op, integer(value), params)
    else:
        raise ValueError("Unknown operation.")
    if value != str(int(value)):
        lesson.reverse = None
        lesson.reason = "Decimal normalization loses leading zeros or the sign of zero."
    return lesson
