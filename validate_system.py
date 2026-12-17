"""Validation suite for the whole system. Run from the parent folder:

    python3 -m code_2026_12_17.validate_system
"""

import random
import string

from . import (
    KeyboardCipher,
    compact_decode,
    compact_encode,
    decode_self_contained,
    decode_sequence,
    encode_self_contained,
    encode_sequence,
)
from .codec import solve_from_roots_and_mirror
from .transforms import adjust_sequential_repeats, apply_369_takeout


def main() -> None:
    random.seed(42)
    checks = 0

    # 1. Codec round-trip: every length, all digits, exact.
    for n in list(range(1, 40)) + [100, 1000, 6000]:
        for _ in range(200 if n < 100 else 20):
            seq = "".join(random.choice(string.digits) for _ in range(n))
            assert decode_sequence(encode_sequence(seq)) == seq, seq
            checks += 1

    # 2. Settled worked example: 15 digits -> 7 triples -> PIN 7441781.
    pkt = encode_sequence("124545424128757")
    assert pkt.root_pin == "7441781", pkt.root_pin
    assert pkt.raw_sums == [7, 13, 13, 10, 7, 8, 10], pkt.raw_sums
    checks += 1

    # 3. Solver isolates the transformed stream from PIN + mirror.
    for seq in ["124545424128757", "112", "1002", "5555", "369369", "0123456789"]:
        pkt = encode_sequence(seq)
        sols = solve_from_roots_and_mirror(pkt.root_pin, pkt.mirror_map)
        assert len(sols) == 1, (seq, sols)
        checks += 1

    # 4. No touching repeats after adjustment (0-runs excepted by design).
    for _ in range(1000):
        seq = [random.randrange(10) for _ in range(50)]
        taken, _ = apply_369_takeout(seq)
        adjusted, _ = adjust_sequential_repeats(taken)
        assert all(
            adjusted[i] != adjusted[i - 1] or adjusted[i] == 0
            for i in range(1, len(adjusted))
        )
        checks += 1

    # 5. Keyboard cipher: full charset round-trips, unknown chars raise.
    kc = KeyboardCipher()
    assert len(kc.CHARSET) == 97
    assert kc.digits_to_text(kc.text_to_digits(kc.CHARSET)) == kc.CHARSET
    try:
        kc.text_to_digits("aé")
        raise AssertionError("unknown character was silently dropped")
    except ValueError:
        pass
    checks += 1

    # 6. Self-contained packet: exact, including empty and leading zeros.
    for seq in ["", "0", "007", "9" * 100]:
        assert decode_self_contained(encode_self_contained(seq)) == seq
        checks += 1

    # 7. Compact packet: exact, 0.625 bytes/digit.
    for n in [1, 15, 100, 6000]:
        seq = "".join(random.choice(string.digits) for _ in range(n))
        blob = compact_encode(seq)
        assert compact_decode(blob) == seq
        assert len(blob) == 4 + (3 * n + 7) // 8 + 2 * ((n + 7) // 8)
        checks += 1

    # 8. PIN-only candidates: both tracks nearly isolate the stream.
    from .pin_rebuild import count_candidates, list_candidates, pin_of

    pkt = encode_sequence("124545424128757")
    transformed = list(reversed(pkt.mirror_map))
    assert count_candidates(15, pin_of(transformed, 0), pin_of(transformed, 1)) == 7
    assert count_candidates(
        15, pin_of(transformed, 0), pin_of(transformed, 1), tuple(transformed[:2])
    ) == 1
    for n in [21, 30, 100]:
        seq = "".join(random.choice(string.digits) for _ in range(n))
        pkt = encode_sequence(seq)
        transformed = list(reversed(pkt.mirror_map))
        cands = list_candidates(
            n, pin_of(transformed, 0), pin_of(transformed, 1), limit=16
        )
        assert transformed in cands
        checks += 1

    # 9. PIN A+B packet: exact rebuild with no mirror stored.
    from .pin_packet import pin_packet_decode, pin_packet_encode

    for n in list(range(3, 40)) + [100, 6000]:
        for _ in range(20 if n < 100 else 3):
            seq = "".join(random.choice(string.digits) for _ in range(n))
            assert pin_packet_decode(pin_packet_encode(seq)) == seq
            checks += 1

    # 10. Entropy-coded PIN packet: exact, beats fixed-width fields.
    from .pin_packet import pin_packet_entropy_decode, pin_packet_entropy_encode

    for n in list(range(3, 40)) + [100, 6000]:
        for _ in range(10 if n < 100 else 2):
            seq = "".join(random.choice(string.digits) for _ in range(n))
            assert pin_packet_entropy_decode(pin_packet_entropy_encode(seq)) == seq
            checks += 1

    print(f"ALL VALIDATIONS PASSED ({checks} checks)")


if __name__ == "__main__":
    main()
