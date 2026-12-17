from typing import List, Tuple


def digital_root(n: int) -> int:
    """Compute single-digit digital root (1..9 for positive integers, 0 for 0)."""
    if n <= 0:
        return 0
    return 1 + (n - 1) % 9


def mark_wrap_seam(digits: List[int]) -> str:
    """Render sequence with '-' marking the last digit as the wraparound seam."""
    if not digits:
        return "-"
    return "".join(str(d) for d in digits) + "-"


def overlapping_triples(digits: List[int]) -> List[Tuple[int, int, int]]:
    """Group sequence into overlapping triples sharing 1 hinge element (step=2).

    Windows start at indices 0, 2, 4, ... and never wrap: a trailing digit
    that cannot complete a window stays as the final hinge. This matches the
    settled worked example (15 digits -> 7 triples, PIN 7441781).
    """
    n = len(digits)
    if n == 0:
        return []
    if n < 3:
        padded = [digits[i % n] for i in range(3)]
        return [(padded[0], padded[1], padded[2])]
    return [
        (digits[idx], digits[idx + 1], digits[idx + 2])
        for idx in range(0, n - 2, 2)
    ]


def staged_sum(triple: Tuple[int, int, int]) -> int:
    """Staged window sum: consolidate the first pair, then add the third.

    dr(a + b) + c, running 2..17 for digits {1,2,4,5,7,8}; the fixed
    left-to-right order with immediate root resolve is the one-way lock.
    """
    a, b, c = triple
    return digital_root(a + b) + c


def compute_root_pin(digits: List[int]) -> Tuple[List[int], List[int], str]:
    """Compute staged triple sums, digital-root PIN digits, and wrap-seam marker."""
    triples = overlapping_triples(digits)
    raw_sums = [staged_sum(t) for t in triples]
    roots = [digital_root(s) for s in raw_sums]
    seam_repr = mark_wrap_seam(digits)
    return raw_sums, roots, seam_repr
