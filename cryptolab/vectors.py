"""Offline, public examples. Fixed nonces belong exclusively to these fixtures."""
from .references import CHACHA, VIG, XOR, MODERN, _primitive, encrypt, decrypt

# NIST GCM-AES128 and GCM-AES256, example 1.
_AES_KEY = bytes.fromhex("feffe9928665731c6d6a8f9467308308")
_IV = bytes.fromhex("cafebabefacedbaddecaf888")
# (key, plaintext, associated data, nonce, ciphertext with tag)
VECTORS = {
    "AES-128-GCM": (_AES_KEY, b"", b"", _IV, bytes.fromhex("3247184b3c4f69a44dbcd22887bbb418")),
    "AES-256-GCM": (_AES_KEY * 2, b"", b"", _IV, bytes.fromhex("fd2caa16a5832e76aa132c1453eeda7e")),
    # RFC 8439, section 2.8.2
    CHACHA: (
        bytes(range(128, 160)),
        b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it.",
        bytes.fromhex("50515253c0c1c2c3c4c5c6c7"), bytes.fromhex("070000004041424344454647"),
        bytes.fromhex(
            "d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d6"
            "3dbea45e8ca9671282fafb69da92728b1a71de0a9e060b2905d6a5b67ecd3b36"
            "92ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc"
            "3ff4def08e4b7a9de576d26586cec64b6116"
            "1ae10b594f09e26a7e902ecbd0600691")),
    VIG: (b"LEMON", b"ATTACKATDAWN", b"", b"", b"LXFOPVEFRNHR"),
    # Cryptopals set 1, challenge 5, first 16 bytes
    XOR: (b"ICE", b"Burning 'em, if ", b"", b"", bytes.fromhex("0b3637272a2b2e63622c2e69692a2369")),
}


def known_answer(name):
    key, message, aad, nonce, expected = VECTORS[name]
    if name in MODERN:
        actual = _primitive(name, key).encrypt(nonce, message, aad)
    else:
        actual = encrypt(name, message, key)
    recovered = decrypt(name, nonce + expected, key, aad)
    return actual == expected and recovered == message
