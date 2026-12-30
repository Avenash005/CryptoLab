"""Insecure educational cipher. Shift ASCII letters and preserve other text."""


def encrypt(message, key):
    shift = int(key)
    letters = []
    for char in message:
        if "A" <= char <= "Z":
            base = ord("A")
        elif "a" <= char <= "z":
            base = ord("a")
        else:
            letters.append(char)
            continue
        letters.append(chr(base + (ord(char) - base + shift) % 26))
    return "".join(letters)


def decrypt(ciphertext, key):
    return encrypt(ciphertext, -int(key))
