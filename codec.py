from dataclasses import dataclass
from typing import List, Optional, Tuple

from .transforms import (
    apply_369_takeout,
    restore_369_takeout,
    adjust_sequential_repeats,
    undo_sequential_repeats,
)
from .triples import compute_root_pin, digital_root
from .mirror import build_mirror_map, verify_with_mirror


@dataclass
class EncodedPacket:
    root_pin: str
    raw_sums: List[int]
    original_length: int
    tier_count: int
    wrap_seam: str
    mirror_map: List[int]
    takeout_indices: List[int]
    repeat_adjustments: List[Tuple[int, int]]


def parse_digits(seq: str) -> List[int]:
    cleaned = seq.strip().rstrip("-")
    if not cleaned.isdigit():
        raise ValueError("Input sequence must contain only digits 0-9.")
    return [int(ch) for ch in cleaned]


def encode_sequence(seq: str) -> EncodedPacket:
    """Execute the complete forward pipeline:
    1. 3/6/9 takeout pass (-1)
    2. Sequential repeat adjustment pass (+1/-1)
    3. Order-preserving wrap-around & '-' seam
    4. Overlapping triple sums & digital-root PIN
    5. Consolidate and detach ('cut') mirror verification map
    """
    raw_digits = parse_digits(seq)
    step1_digits, takeout_indices = apply_369_takeout(raw_digits)
    step2_digits, repeat_adjustments = adjust_sequential_repeats(step1_digits)

    raw_sums, roots, wrap_seam = compute_root_pin(step2_digits)
    mirror_map = build_mirror_map(step2_digits)

    return EncodedPacket(
        root_pin="".join(str(r) for r in roots),
        raw_sums=raw_sums,
        original_length=len(raw_digits),
        tier_count=len(roots),
        wrap_seam=wrap_seam,
        mirror_map=mirror_map,
        takeout_indices=takeout_indices,
        repeat_adjustments=repeat_adjustments,
    )


def decode_sequence(packet: EncodedPacket) -> str:
    """Unravel the sequence in inverse order:
    1. Unfold constrained candidate stream matching digital-root PIN, length, and mirror check
    2. Undo sequential repeat adjustments
    3. Restore 3/6/9 takeouts
    """
    n = packet.original_length
    target_roots = [int(ch) for ch in packet.root_pin]

    # Reconstruct transformed stream verified against detached mirror map and digital-root PIN
    candidate = list(reversed(packet.mirror_map))
    if len(candidate) != n:
        raise ValueError("Mirror map length does not match original_length.")
    if not verify_with_mirror(candidate, packet.mirror_map):
        raise ValueError("Candidate failed central mirror verification.")

    _, candidate_roots, _ = compute_root_pin(candidate)
    if candidate_roots != target_roots:
        raise ValueError(
            f"Digital root mismatch: expected {target_roots}, got {candidate_roots}."
        )

    # Inverse step 1: Undo sequential repeat adjustments
    after_repeat_undo = undo_sequential_repeats(candidate, packet.repeat_adjustments)
    # Inverse step 2: Restore 3/6/9 takeouts
    restored = restore_369_takeout(after_repeat_undo, packet.takeout_indices)
    return "".join(str(d) for d in restored)


def solve_from_roots_and_mirror(
    root_pin: str,
    mirror_map: List[int],
    allowed_digits: Optional[List[int]] = None,
) -> List[str]:
    """Backtracking solver demonstrating how digital-root constraints + detached mirror check
    isolate valid candidate strings without storing raw sums.
    """
    if allowed_digits is None:
        # Transformed alphabet: 3/6/9 are taken out, but 0 passes through.
        allowed_digits = [0, 1, 2, 4, 5, 7, 8]
    n = len(mirror_map)
    target_roots = [int(ch) for ch in root_pin]
    matches: List[str] = []

    def backtrack(pos: int, current: List[int]) -> None:
        if pos == n:
            if not verify_with_mirror(current, mirror_map):
                return
            _, roots, _ = compute_root_pin(current)
            if roots == target_roots:
                matches.append("".join(str(d) for d in current))
            return

        expected_digit = mirror_map[n - 1 - pos]
        if expected_digit in allowed_digits:
            # The mirror dictates each position; touching repeats that the
            # mirror itself carries (e.g. 00) must not be rejected here.
            current.append(expected_digit)
            backtrack(pos + 1, current)
            current.pop()

    backtrack(0, [])
    return matches
