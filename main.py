"""Fastest run-length encoder.

Reads the single /input/<id>.in file (one line of lowercase letters)
and writes its run-length encoding to /output/<id>.out, e.g.
aaabbc -> a3b2c1.

Strategy, chosen from a repeat-rate estimate over an 8 KiB sample:

* Mostly single-letter runs: interleave the letters with b"1" using
  slice assignment, then patch the few longer runs found through a
  big-int XOR mask (byte i of the mask is data[i] ^ data[i+1], so a
  zero byte marks a repeated letter).
* Mostly longer runs: itertools.groupby with a prebuilt table of
  letter+count byte strings for counts below 16.
"""

from os import listdir


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as fh:
        data = fh.read().rstrip(b"\r\n")
    n = len(data)
    if n == 0:
        result = b""
    else:
        sample = data[:8192]
        x = int.from_bytes(sample, "little")
        mask = (x ^ (x >> 8)).to_bytes(len(sample), "little")
        if mask.count(0) * 4 < len(sample):
            # Interleave path: assume every run has length 1, then fix
            # the exceptions.
            out = bytearray(b"1" * (2 * n))
            out[0::2] = data
            x = int.from_bytes(data, "little")
            mask = (x ^ (x >> 8)).to_bytes(n, "little")
            find = mask.find
            i = find(0)
            if i < 0:
                result = bytes(out)
            else:
                pieces = []
                append = pieces.append
                prev = 0
                while i >= 0:
                    j = i + 1
                    while mask[j] == 0:
                        j += 1
                    # Zeros at i..j-1: one run of length j-i+1, spanning
                    # data[i:j+1]; everything before it keeps count 1.
                    append(bytes(out[prev:2 * i]))
                    append(bytes((data[i],)) + str(j - i + 1).encode())
                    prev = 2 * (j + 1)
                    i = find(0, j + 1)
                append(bytes(out[prev:]))
                result = b"".join(pieces)
        else:
            # Groupby path with a small lookup table.
            from itertools import groupby

            rows = [None] * 128
            for c in range(97, 123):
                rows[c] = [bytes((c,)) + str(k).encode() for k in range(16)]
            result = b"".join(
                rows[k][m] if (m := len(list(g))) < 16
                else bytes((k,)) + str(m).encode()
                for k, g in groupby(data)
            )
    with open("/output/" + name.rsplit(".", 1)[0] + ".out", "wb") as fh:
        fh.write(result)


main()
