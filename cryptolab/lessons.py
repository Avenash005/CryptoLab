"""Lesson metadata and editable defaults."""
MODULAR = ["Modular reduction", "Modular addition", "Modular subtraction",
           "Modular multiplication", "Modular inverse", "Modular exponentiation"]
NUMBER = ["Prime check", "Prime factorization", "Euler totient", "GCD", "Extended Euclidean"]
BITS = ["XOR", "AND", "OR", "NOT", "Left shift", "Right shift", "Rotate left", "Rotate right"]
TEXT = ["Substitution", "Permutation", "Inverse permutation"]
BASE = "Base conversion"
OPERATIONS = MODULAR + NUMBER + [BASE] + BITS + TEXT

# Formula, application and domain guidance.
GUIDE = {
    "Modular reduction": ("r = a − m⌊a/m⌋", "Represent large intermediate integers as residues."),
    "Modular addition": ("r = (a + b) mod m", "Combine words in modular mixing steps."),
    "Modular subtraction": ("r = (a − b) mod m", "Undo modular addition in reversible transformations."),
    "Modular multiplication": ("r = ab mod m", "Multiply field elements when m is prime."),
    "Modular inverse": ("ax ≡ 1 (mod m)", "Divide by a unit in modular arithmetic. Requires gcd(a,m) = 1."),
    "Modular exponentiation": ("r = aᵉ mod m", "Compute powers in public-key protocols. Use a nonnegative 64-bit exponent. Exponent zero returns 1."),
    "Prime check": ("n > 1 and no divisor d with 2 ≤ d ≤ √n", "Illustrate primality checks used when choosing field parameters."),
    "Prime factorization": ("n = ∏ pᵢ", "Illustrate the distinction between a prime field modulus and a composite modulus."),
    "Euler totient": ("φ(n) = n ∏ (1 − 1/p), over distinct prime divisors", "Count invertible residues in modular groups."),
    "GCD": ("gcd(a,b) = gcd(b, a mod b)", "Check coprimality before modular division."),
    "Extended Euclidean": ("ax + by = gcd(a,b)", "Find Bézout coefficients for modular inverses."),
    BASE: ("n = Σ dᵢ bⁱ", "Inspect binary and hexadecimal representations of key material. Use unsigned 64-bit values without prefixes. Output uses uppercase digits and drops padding."),
    "XOR": ("rᵢ = (aᵢ + bᵢ) mod 2", "Combine a message with a keystream."),
    "AND": ("rᵢ = aᵢ bᵢ", "Select bits with a mask."),
    "OR": ("rᵢ = max(aᵢ, bᵢ)", "Combine fields in disjoint bit positions."),
    "NOT": ("r = 2ʷ − 1 − a", "Complement bits in Boolean mixing functions."),
    "Left shift": ("r = (a × 2ᵏ) mod 2ʷ", "Move bits into higher positions during word packing."),
    "Right shift": ("r = ⌊a / 2ᵏ⌋", "Extract high bits of a packed word."),
    "Rotate left": ("rᵢ = a[(i − k) mod w]", "Move bits cyclically across word positions in mixing rounds."),
    "Rotate right": ("rᵢ = a[(i + k) mod w]", "Undo a left rotation or move bits in hash functions."),
    "Substitution": ("out[i] = S(input[i])", "Model substitution tables. Use distinct source characters and equal alphabet lengths. Unlisted characters pass through."),
    "Permutation": ("out[i] = input[p[i]]", "Rearrange positions in a transposition layer. List each index once, from 0 to length − 1."),
    "Inverse permutation": ("q[p[i]] = i, out[i] = input[q[i]]", "Restore positions after a transposition. Supply the original order, with each index exactly once."),
}


def example(op):
    if op in MODULAR:
        params = {"m": "12"}
        if op in MODULAR[1:4]:
            params["b"] = "5"
        if op == "Modular exponentiation":
            params["exponent"] = "3"
            params["m"] = "17"
        return "7", params
    if op in BITS:
        params = {"width": "8"}
        if op in BITS[:3]:
            params["b"] = "51"
        elif op != "NOT":
            params["count"] = "3"
        return "149", params
    if op == BASE:
        return "42", {"source": "10", "target": "2"}
    if op == "Substitution":
        return "ABCA", {"source": "ABC", "target": "BCA"}
    if op in TEXT:
        return "ABCD", {"order": "2,0,3,1"}
    if op in ("GCD", "Extended Euclidean"):
        return "42", {"b": "30"}
    return "37" if op == "Prime check" else "60", {}


def limits(op):
    if op in BITS:
        return "Unsigned decimal words, width 1–64. Bit 0 is rightmost. Counts are unsigned 64-bit integers. Shifts zero-fill and clear the word at counts ≥ width. Rotations wrap modulo width."
    if op in TEXT:
        return "Count Unicode code points. Permutations accept 1–64 positions. Each field accepts up to 256 characters."
    if op in MODULAR:
        return "Modulus 2–1,000,000. Signed decimal inputs up to ±(2⁶⁴−1). Reversal requires a canonical input from 0 through m−1."
    if op in ("GCD", "Extended Euclidean"):
        return "Signed decimal inputs up to ±(2⁶⁴−1). At least one must be nonzero. Division starts with absolute values."
    if op == BASE:
        return "Bases 2, 10 and 16. Use up to 256 digits."
    if op == "Prime check":
        return "Enter a decimal integer from −(2⁶⁴−1) through 1,000,000. Values below two are nonprime."
    return "Use 1–1,000,000. Trial division is intended for small classroom examples."
