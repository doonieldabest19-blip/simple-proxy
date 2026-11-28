#!/usr/bin/env python3
"""Compile the Casio Basic sources in src/ into .g1m files for the fx-9750GII.

Usage: python3 build.py   -> writes g1m/<NAME>.g1m and g1m/ALL.g1m
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")
OUT = os.path.join(HERE, "g1m")

# Token table (fx-9860G family, which includes the fx-9750GII).
# Longest match wins, so multi-character entries are matched before single chars.
TOKENS = {
    # Program commands (SHIFT+VARS PRGM menu)
    "If": b"\xF7\x00", "Then": b"\xF7\x01", "Else": b"\xF7\x02", "IfEnd": b"\xF7\x03",
    "For": b"\xF7\x04", "To": b"\xF7\x05", "Step": b"\xF7\x06", "Next": b"\xF7\x07",
    "While": b"\xF7\x08", "WhileEnd": b"\xF7\x09", "Do": b"\xF7\x0A", "LpWhile": b"\xF7\x0B",
    "Return": b"\xF7\x0C", "Break": b"\xF7\x0D", "Stop": b"\xF7\x0E",
    "Locate": b"\xF7\x10", "ClrText": b"\xF7\x18",
    "Prog": b"\xED", "Getkey": b"\x7F\x8F",
    "Or": b"\x7F\xB1", "And": b"\x7F\xB0", "Not": b"\x7F\xB3",
    "Deg": b"\xDA", "Rad": b"\xDB",
    # Symbols
    "→": b"\x0E", "◢": b"\x0C", "ᴇ": b"\x0F", "⇒": b"\x13",
    "≤": b"\x10", "≠": b"\x11", "≥": b"\x12",
    "(-)": b"\x87", "+": b"\x89", "-": b"\x99", "×": b"\xA9", "÷": b"\xB9", "^": b"\xA8",
    "²": b"\x8B", "⁻¹": b"\x9B", "√": b"\x86", "π": b"\xD0", "θ": b"\xCE",
    # Functions
    "sin⁻¹": b"\x91", "cos⁻¹": b"\x92", "tan⁻¹": b"\x93",
    "sin": b"\x81", "cos": b"\x82", "tan": b"\x83",
    "ln": b"\x85", "log": b"\x95", "e^": b"\xA5", "Abs": b"\x97", "Int": b"\xA6",
}
# Characters allowed inside strings that map to tokens (what you get from the keypad)
STRING_TOKENS = {k: v for k, v in TOKENS.items() if len(k) == 1 or k in ("⁻¹",)}
KEYS = sorted(TOKENS, key=len, reverse=True)
ASCII_OK = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,()=<>?\":'%/![]{} ")


def tokenize_line(line, name, lineno):
    out = bytearray()
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == '"':  # string literal: copy characters until closing quote
            j = line.index('"', i + 1)
            text = line[i + 1:j]
            if len(text) > 21:
                print(f"warning {name}:{lineno}: string longer than 21 chars: {text}")
            out += b'"'
            for c in text:
                if c in STRING_TOKENS:
                    out += STRING_TOKENS[c]
                elif c in ASCII_OK:
                    out += c.encode()
                else:
                    sys.exit(f"{name}:{lineno}: bad char in string {c!r}")
            out += b'"'
            i = j + 1
            continue
        if ch == " ":
            i += 1
            continue
        for k in KEYS:
            if line.startswith(k, i):
                out += TOKENS[k]
                i += len(k)
                break
        else:
            if ch in ASCII_OK and not ch.islower():
                out += ch.encode()
                i += 1
            else:
                sys.exit(f"{name}:{lineno}: unknown token at {line[i:]!r}")
    return bytes(out)


def compile_program(path):
    name = os.path.splitext(os.path.basename(path))[0]
    lines = [l.rstrip("\n") for l in open(path, encoding="utf-8")]
    while lines and not lines[-1].strip():
        lines.pop()
    body = b"\x0D".join(tokenize_line(l, name, n + 1) for n, l in enumerate(lines))
    return name, body


def program_entry(name, body):
    # 10-byte program header: 8-byte password (none) + 2 zero bytes, then content,
    # zero-padded (at least one zero) so the whole entry is a multiple of 4 bytes.
    data = b"\x00" * 10 + body
    data += b"\x00" * (4 - len(data) % 4)
    hdr = (b"system".ljust(8, b"\x00") + name.encode().ljust(8, b"\x00")
           + b"\x01" + struct.pack(">I", len(data)) + b"\x00" * 3)
    return hdr + data


def make_g1m(progs):
    body = b"PROGRAM".ljust(16, b"\x00") + struct.pack(">I", len(progs))
    for name, code in progs:
        body += program_entry(name, code)
    size = 32 + len(body)
    hd = bytearray(b"USBPower" + b"\xF3" + b"\x00\x10\x00\x10\x00")
    hd += bytes([(size + 0x41) & 0xFF, 0x01]) + struct.pack(">I", size)
    hd += bytes([(size + 0xB8) & 0xFF]) + b"\x00" * 9 + struct.pack(">H", len(progs))
    assert len(hd) == 32
    return bytes(~b & 0xFF for b in hd) + body


def main():
    os.makedirs(OUT, exist_ok=True)
    progs = [compile_program(os.path.join(SRC, f)) for f in sorted(os.listdir(SRC)) if f.endswith(".txt")]
    for name, code in progs:
        assert len(name) <= 8, name
        open(os.path.join(OUT, name + ".g1m"), "wb").write(make_g1m([(name, code)]))
        print(f"{name:9s} {len(code):5d} bytes")
    open(os.path.join(OUT, "ALL.g1m"), "wb").write(make_g1m(progs))
    print(f"ALL.g1m with {len(progs)} programs")


if __name__ == "__main__":
    main()
