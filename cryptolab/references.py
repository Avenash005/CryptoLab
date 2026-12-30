"""Built-in reference operations. The public encryption path owns nonce generation."""
import base64
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

VIG = "Vigenère"
XOR = "Repeating-key XOR"
CHACHA = "ChaCha20-Poly1305"
MODERN = {"AES-128-GCM": 16, "AES-256-GCM": 32, CHACHA: 32}
REFERENCES = [*MODERN, VIG, XOR]
FORMATS = ["UTF-8", "Hex", "Base64"]


class AuthenticationError(ValueError):
    """The library rejected the authentication tag."""


def decode(value, encoding):
    try:
        if encoding == "Hex":
            return bytes.fromhex(value)
        if encoding == "Base64":
            return base64.b64decode(value, validate=True)
        if encoding == "UTF-8":
            return value.encode()
    except ValueError as exc:
        raise ValueError(f"Invalid {encoding} input.") from exc
    raise ValueError("Unknown encoding.")


def encode(data, encoding):
    if encoding == "Hex":
        return data.hex()
    if encoding == "Base64":
        return base64.b64encode(data).decode("ascii")
    if encoding == "UTF-8":
        return data.decode()
    raise ValueError("Unknown encoding.")


def _primitive(name, key):
    size = MODERN[name]
    if len(key) != size:
        raise ValueError(f"{name} requires exactly {size} key bytes.")
    return ChaCha20Poly1305(key) if name == CHACHA else AESGCM(key)


def _educational(name, data, key, aad, direction):
    if aad:
        raise ValueError("Associated data requires an authenticated cipher.")
    if not key:
        raise ValueError("Provide a nonempty key.")
    if name == XOR:
        return bytes(byte ^ key[i % len(key)] for i, byte in enumerate(data))
    if name != VIG or not key.isalpha():
        raise ValueError("Vigenère requires an ASCII letter key.")
    word = key.upper()
    result = bytearray(data)
    position = 0
    for i, byte in enumerate(data):
        if 65 <= byte <= 90 or 97 <= byte <= 122:
            base = 65 if byte <= 90 else 97
            shift = word[position % len(word)] - 65
            result[i] = base + (byte - base + direction * shift) % 26
            position += 1
    return bytes(result)


def encrypt(name, data, key, aad=b""):
    if name not in REFERENCES:
        raise ValueError("Unknown cipher.")
    if name not in MODERN:
        return _educational(name, data, key, aad, 1)
    cipher = _primitive(name, key)
    nonce = secrets.token_bytes(12)
    return nonce + cipher.encrypt(nonce, data, aad)


def decrypt(name, packet, key, aad=b""):
    if name not in REFERENCES:
        raise ValueError("Unknown cipher.")
    if name not in MODERN:
        return _educational(name, packet, key, aad, -1)
    cipher = _primitive(name, key)
    if len(packet) < 28:
        raise ValueError("Incomplete packet. Include the 12-byte nonce and 16-byte tag.")
    try:
        return cipher.decrypt(packet[:12], packet[12:], aad)
    except InvalidTag as exc:
        raise AuthenticationError("Authentication failed. Check the packet, key and associated data.") from exc
