# Cyclic Mirror Codec — Validation Report

Date: 2026-12-17
Author: Randall Lujan (Emurica co, GRAEI integrations)

## Run it

```
python3 -m code_2026_12_17.validate_system
# ALL VALIDATIONS PASSED (9999 checks)
```

## What the system is

- **3/6/9 takeout**: 3→2, 6→5, 9→8, affected indices recorded.
- **Sequential-repeat adjustment**: right-hand repeats adjusted (+1 for {1,4,7}, −1 for {2,3,5,6,8,9}; 0-runs skipped), adjustments recorded. After adjustment no touching repeats remain except 0-runs, by design.
- **Overlapping triples / root PIN**: step-2 windows sharing one hinge digit, staged sum `dr(a+b)+c`, immediate root resolve, no wrap window.
- **Mirror map**: reversed transformed stream.
- **Keyboard cipher**: 97 printable characters mapped to two-digit codes 01–97; unknown characters raise `ValueError`.
- **Self-contained packet**: verbatim digit payload with length and CRC32 (framing/integrity, not compression).

Worked example `124545424128757` → PIN **7441781**, staged sums [7, 13, 13, 10, 7, 8, 10].

## Packet forms (all exact round-trip)

| Form | Contents |
|---|---|
| Compact mirror packet (`compact.py`) | length + mirror at 3 bits/digit + takeout bitmap + adjustment bitmap; PIN/sums dropped as derivable |
| PIN A+B packet (`pin_packet.py`) | length + candidate index + PIN A/B roots at 4 bits + bitmaps; **no mirror stored** — stream rebuilt from both root tracks |
| Entropy PIN packet (`entropy.py`) | same fields, adaptive arithmetic coding (root context: track + previous root; bitmap context: previous bit) |

PIN candidate counts (worked example, 15 digits): PIN A alone 251,066 candidates (44,220 with 0 excluded); PIN A+B 7 (6 with 0 excluded); A+B+seed exactly 1. Both tracks together nearly isolate the stream: unique in 192/200 random trials at n=25 and n=30, max 3 candidates.

## Measured sizes (exact rebuild in every case)

| Case | Digits | Compact | PIN A+B | Entropy PIN | zlib on digits |
|---|---:|---:|---:|---:|---:|
| Random digits | 6,000 | 3,754 B | 4,506 B | 3,501 B | 3,071 B |
| Random digits | 50,000 | 31,254 B | 37,506 B | 28,849 B | 24,666 B |
| Worked example | 15 | 14 B | 17 B | 13 B | 21 B |
| Pattern ×400 | 6,000 | 3,754 B | 4,506 B | 1,203 B | 47 B |
| English via keyboard cipher | 11,700 | 7,318 B | 8,782 B | 4,835 B | 118 B |

## Honest limits

- Entropy PIN packet on random digits: **0.577 bytes/digit** — beats the compact mirror packet (0.625) but remains above packed BCD (0.5) and zlib on the digit string (~0.49).
- Structured data is weak without an LZ-style repetition layer (pattern and English rows above).
- The rebuild-from-PIN mechanism is proven exact; further size wins need the bitmaps/root fields to carry less information or repetition handling on top.
