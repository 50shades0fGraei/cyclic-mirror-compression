"""PIN A+B packet: rebuild without storing the mirror map.

Layout: length (4B) | candidate index (2B) | PIN A roots (4 bits each) |
PIN B roots (4 bits each) | takeout bitmap | adjustment bitmap.

Both tracks together nearly isolate the transformed stream, so the
candidate index is almost always 0. Raw size is ~0.75 bytes/digit;
entropy coding the fields is the next lever.
"""

from typing import List

from .codec import encode_sequence
from .compact import _pack_bits, _unpack_bits
from .pin_rebuild import list_candidates, pin_of
from .transforms import restore_369_takeout, undo_sequential_repeats


def _root_count(n: int, offset: int) -> int:
    return len(range(offset, n - 2, 2)) if n >= 3 else 0


def pin_packet_encode(seq: str) -> bytes:
    pkt = encode_sequence(seq)
    n = pkt.original_length
    transformed = list(reversed(pkt.mirror_map))
    pin_a, pin_b = pin_of(transformed, 0), pin_of(transformed, 1)
    candidates = list_candidates(n, pin_a, pin_b, limit=65536)
    index = candidates.index(transformed)
    takeout_set = set(pkt.takeout_indices)
    adj_set = {i for i, _ in pkt.repeat_adjustments}
    return (
        n.to_bytes(4, "big")
        + index.to_bytes(2, "big")
        + _pack_bits(pin_a, 4)
        + _pack_bits(pin_b, 4)
        + _pack_bits([1 if i in takeout_set else 0 for i in range(n)], 1)
        + _pack_bits([1 if i in adj_set else 0 for i in range(n)], 1)
    )


def pin_packet_decode(blob: bytes) -> str:
    n = int.from_bytes(blob[:4], "big")
    index = int.from_bytes(blob[4:6], "big")
    pos = 6
    pins: List[List[int]] = []
    for offset in (0, 1):
        count = _root_count(n, offset)
        size = (4 * count + 7) // 8
        pins.append(_unpack_bits(blob[pos : pos + size], 4, count))
        pos += size
    bitmap_len = (n + 7) // 8
    takeout_bits = _unpack_bits(blob[pos : pos + bitmap_len], 1, n)
    adj_bits = _unpack_bits(blob[pos + bitmap_len : pos + 2 * bitmap_len], 1, n)
    candidates = list_candidates(n, pins[0], pins[1], limit=index + 1)
    if index >= len(candidates):
        raise ValueError("Candidate index out of range for PIN A+B.")
    transformed = candidates[index]
    adjustments = [
        (i, 1 if transformed[i] in (2, 5, 8) else -1)
        for i, b in enumerate(adj_bits)
        if b
    ]
    after_repeat_undo = undo_sequential_repeats(transformed, adjustments)
    restored = restore_369_takeout(
        after_repeat_undo, [i for i, b in enumerate(takeout_bits) if b]
    )
    return "".join(str(d) for d in restored)


def pin_packet_entropy_encode(seq: str) -> bytes:
    """PIN A+B packet with arithmetic-coded fields (see entropy.py)."""
    from .entropy import encode_fields

    pkt = encode_sequence(seq)
    n = pkt.original_length
    transformed = list(reversed(pkt.mirror_map))
    pin_a, pin_b = pin_of(transformed, 0), pin_of(transformed, 1)
    candidates = list_candidates(n, pin_a, pin_b, limit=65536)
    index = candidates.index(transformed)
    takeout_set = set(pkt.takeout_indices)
    adj_set = {i for i, _ in pkt.repeat_adjustments}
    body = encode_fields(
        pin_a,
        pin_b,
        [1 if i in takeout_set else 0 for i in range(n)],
        [1 if i in adj_set else 0 for i in range(n)],
    )
    return n.to_bytes(4, "big") + index.to_bytes(2, "big") + body


def pin_packet_entropy_decode(blob: bytes) -> str:
    from .entropy import decode_fields

    n = int.from_bytes(blob[:4], "big")
    index = int.from_bytes(blob[4:6], "big")
    pin_a, pin_b, takeout_bits, adj_bits = decode_fields(
        blob[6:], _root_count(n, 0), _root_count(n, 1), n
    )
    candidates = list_candidates(n, pin_a, pin_b, limit=index + 1)
    if index >= len(candidates):
        raise ValueError("Candidate index out of range for PIN A+B.")
    transformed = candidates[index]
    adjustments = [
        (i, 1 if transformed[i] in (2, 5, 8) else -1)
        for i, b in enumerate(adj_bits)
        if b
    ]
    after_repeat_undo = undo_sequential_repeats(transformed, adjustments)
    restored = restore_369_takeout(
        after_repeat_undo, [i for i, b in enumerate(takeout_bits) if b]
    )
    return "".join(str(d) for d in restored)
