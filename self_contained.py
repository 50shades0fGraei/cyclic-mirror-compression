"""Self-contained, exact digit-string packets with no external metadata.

This envelope preserves the original digits verbatim. It is a framing and
integrity layer, not a compression format or a PIN-only reconstruction scheme.
"""

import re
import zlib


_PACKET_RE = re.compile(r"CM1\.(0|[1-9][0-9]*)\.([0-9]*)\.([0-9a-f]{8})\Z")


def encode_self_contained(seq: str) -> str:
    """Encode a digit string into a portable packet that contains its framing."""
    if not isinstance(seq, str) or any(ch not in "0123456789" for ch in seq):
        raise ValueError("Input must be a string containing only digits 0-9.")
    checksum = zlib.crc32(seq.encode("ascii")) & 0xFFFFFFFF
    return f"CM1.{len(seq)}.{seq}.{checksum:08x}"


def decode_self_contained(packet: str) -> str:
    """Validate and recover a digit string using only its packet string."""
    if not isinstance(packet, str):
        raise ValueError("Packet must be a string.")
    match = _PACKET_RE.fullmatch(packet)
    if match is None:
        raise ValueError("Invalid packet format or unsupported packet version.")

    length_text, payload, checksum_text = match.groups()
    if len(payload) != int(length_text):
        raise ValueError("Packet payload length does not match its declared length.")

    expected = int(checksum_text, 16)
    actual = zlib.crc32(payload.encode("ascii")) & 0xFFFFFFFF
    if actual != expected:
        raise ValueError("Packet checksum mismatch; data may be corrupted.")
    return payload
