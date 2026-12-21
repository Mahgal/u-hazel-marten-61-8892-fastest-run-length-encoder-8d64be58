"""Fastest Run-Length Encoder.

Draft: a plain per-letter loop appending (letter, count) pairs to a
list. Correct, but on lines where almost every run has length 1 it
does Python-level work for every letter.
Revision (second pass, after timing): sample the first 8 KiB. If repeats are rare (<20%), expand
in C instead: interleave the line with b"1" via bytearray slice
assignment, then repair only the runs longer than 1, which a single
regex finds. If repeats are common, a tight bytearray loop wins
because the repair list would be huge. A single-run line (the
900,000-letter case) is caught by a C-level count first. Locally
timed on alternating / alphabet / two-letter / 26-letter / long-run
lines, this hybrid beat loop, groupby, finditer and re.sub variants
on every shape. Deterministic: output depends only on input bytes.
"""

import os
import re

_RUN = re.compile(rb"(.)\1+")


def encode(s: bytes) -> bytes:
    if not s:
        return b""
    if s.count(s[:1]) == len(s):
        return s[:1] + str(len(s)).encode()
    sample = s[:8192]
    repeats = sum(a == b for a, b in zip(sample, sample[1:]))
    if repeats * 5 < len(sample):
        out = bytearray(2 * len(s))
        out[::2] = s
        out[1::2] = b"1" * len(s)
        runs = [(m.start(), m.end(), m.group(1)) for m in _RUN.finditer(s)]
        if not runs:
            return bytes(out)
        res = bytearray()
        prev = 0
        for a, b, ch in runs:
            res += out[prev * 2:a * 2]
            res += ch
            res += str(b - a).encode()
            prev = b
        res += out[prev * 2:]
        return bytes(res)
    out = bytearray()
    ap = out.append
    c = s[0]
    n = 1
    for ch in s[1:]:
        if ch == c:
            n += 1
        else:
            ap(c)
            if n < 10:
                ap(48 + n)
            else:
                out += str(n).encode()
            c = ch
            n = 1
    ap(c)
    if n < 10:
        ap(48 + n)
    else:
        out += str(n).encode()
    return bytes(out)


def main() -> None:
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = [n for n in os.listdir(in_dir) if n.endswith(".in")][0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read().strip()
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-2] + "out"), "wb") as fh:
        fh.write(encode(data) + b"\n")


if __name__ == "__main__":
    main()
