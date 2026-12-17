"""Compact binary packet encoding.

Fields kept: length, mirror map (3 bits/digit over the transformed
alphabet {0,1,2,4,5,7,8}), 3/6/9 takeout bitmap, repeat-adjustment
bitmap. PIN and staged sums are derivable from the mirror and are not
stored. Adjustment sign is derivable from the adjusted digit value.

Size: 0.625 bytes per digit before any entropy coding.
"""

from typing import List

from .codec import EncodedPacket, decode_sequence, encode_sequence
from .triples import compute_root_pin

_ALPHABET = [0, 1, 2, 4, 5, 7, 8]
_INDEX = {d: i for i, d in enumerate(_ALPHABET)}


def _pack_bits(values: List[int], width: int) -> bytes:
    out = bytearray()
    acc = 0
    bits = 0
    for v in values:
        acc = (acc << width) | v
        bits += width
        while bits >= 8:
            bits -= 8
            out.append((acc >> bits) & 0xFF)
        acc &= (1 << bits) - 1
    if bits:
        out.append((acc << (8 - bits)) & 0xFF)
    return bytes(out)


def _unpack_bits(data: bytes, width: int, count: int) -> List[int]:
    vals: List[int] = []
    acc = 0
    bits = 0
    pos = 0
    for _ in range(count):
        while bits < width:
            acc = (acc << 8) | data[pos]
            pos += 1
            bits += 8
        bits -= width
        vals.append((acc >> bits) & ((1 << width) - 1))
        acc &= (1 << bits) - 1
    return vals


def compact_encode(seq: str) -> bytes:
    pkt = encode_sequence(seq)
    n = pkt.original_length
    takeout_set = set(pkt.takeout_indices)
    adj_set = {i for i, _ in pkt.repeat_adjustments}
    return (
        n.to_bytes(4, "big")
        + _pack_bits([_INDEX[d] for d in pkt.mirror_map], 3)
        + _pack_bits([1 if i in takeout_set else 0 for i in range(n)], 1)
        + _pack_bits([1 if i in adj_set else 0 for i in range(n)], 1)
    )


def compact_decode(blob: bytes) -> str:
    n = int.from_bytes(blob[:4], "big")
    mirror_len = (3 * n + 7) // 8
    bitmap_len = (n + 7) // 8
    mirror = [_ALPHABET[i] for i in _unpack_bits(blob[4 : 4 + mirror_len], 3, n)]
    takeout_bits = _unpack_bits(
        blob[4 + mirror_len : 4 + mirror_len + bitmap_len], 1, n
    )
    adj_bits = _unpack_bits(
        blob[4 + mirror_len + bitmap_len : 4 + mirror_len + 2 * bitmap_len], 1, n
    )
    candidate = list(reversed(mirror))
    adjustments = [
        (i, 1 if candidate[i] in (2, 5, 8) else -1)
        for i, b in enumerate(adj_bits)
        if b
    ]
    _, roots, _ = compute_root_pin(candidate)
    pkt = EncodedPacket(
        root_pin="".join(str(r) for r in roots),
        raw_sums=[],
        original_length=n,
        tier_count=len(roots),
        wrap_seam="",
        mirror_map=mirror,
        takeout_indices=[i for i, b in enumerate(takeout_bits) if b],
        repeat_adjustments=adjustments,
    )
    return decode_sequence(pkt)
