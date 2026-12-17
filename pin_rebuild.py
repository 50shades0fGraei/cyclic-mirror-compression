"""PIN-only candidate counting and rebuild.

Candidate space: transformed-stream digits over {0,1,2,4,5,7,8} with no
touching repeats (0-runs excepted). Track A windows start at even indices,
Track B at odd indices; each window's staged-sum digital root must match
the PIN. Both tracks together nearly always isolate a single candidate
(measured 2026-12-17: unique in 192/200 random trials at n=25 and n=30,
max 3 candidates; PIN A alone leaves ~10^0.32n candidates).
"""

from collections import defaultdict
from typing import Dict, List, Optional, Tuple

from .triples import digital_root, staged_sum

ALPHABET = [0, 1, 2, 4, 5, 7, 8]


def pin_of(digits: List[int], offset: int) -> List[int]:
    return [
        digital_root(staged_sum(tuple(digits[i : i + 3])))
        for i in range(offset, len(digits) - 2, 2)
    ]


def _window_ok(pos: int, triple: Tuple[int, int, int],
               pin_a: List[int], pin_b: Optional[List[int]]) -> bool:
    if pos % 2 == 0:
        w = pos // 2 - 1
        if 0 <= w < len(pin_a) and digital_root(staged_sum(triple)) != pin_a[w]:
            return False
    if pin_b is not None and pos % 2 == 1:
        w = (pos - 3) // 2
        if 0 <= w < len(pin_b) and digital_root(staged_sum(triple)) != pin_b[w]:
            return False
    return True


def _dp_table(n: int, pin_a: List[int], pin_b: Optional[List[int]],
              seed: Optional[Tuple[int, int]]) -> List[Dict[Tuple[int, int], int]]:
    starts = [seed] if seed else [
        (a, b) for a in ALPHABET for b in ALPHABET if a != b or a == 0
    ]
    table: List[Dict[Tuple[int, int], int]] = []
    dp: Dict[Tuple[int, int], int] = defaultdict(int)
    for s in starts:
        dp[s] += 1
    table.append(dict(dp))
    for pos in range(2, n):
        ndp: Dict[Tuple[int, int], int] = defaultdict(int)
        for (p2, p1), c in dp.items():
            for d in ALPHABET:
                if d == p1 and d != 0:
                    continue
                if not _window_ok(pos, (p2, p1, d), pin_a, pin_b):
                    continue
                ndp[(p1, d)] += c
        dp = ndp
        table.append(dict(dp))
    return table


def count_candidates(n: int, pin_a: List[int], pin_b: Optional[List[int]] = None,
                     seed: Optional[Tuple[int, int]] = None) -> int:
    if n < 2:
        return sum(1 for a in ALPHABET if not seed or seed[0] == a)
    return sum(_dp_table(n, pin_a, pin_b, seed)[-1].values())


def list_candidates(n: int, pin_a: List[int], pin_b: Optional[List[int]] = None,
                    seed: Optional[Tuple[int, int]] = None,
                    limit: int = 16) -> List[List[int]]:
    """Enumerate up to `limit` candidate transformed streams."""
    if n < 2:
        return [[a] for a in ALPHABET if not seed or seed[0] == a][:limit]
    table = _dp_table(n, pin_a, pin_b, seed)
    results: List[List[int]] = []
    # Iterative DFS from the end state back to the seed pair, with the
    # suffix held as a linked list so large n stays linear.
    stack = [
        (n - 1, state, (state[0], (state[1], None))) for state in table[-1]
    ]
    while stack and len(results) < limit:
        pos, (p1, d), node = stack.pop()
        if pos == 1:
            digits = []
            while node is not None:
                digits.append(node[0])
                node = node[1]
            results.append(digits)
            continue
        for p2 in ALPHABET:
            if (p2, p1) not in table[pos - 2]:
                continue
            if p2 == p1 and p2 != 0:
                continue
            if not _window_ok(pos, (p2, p1, d), pin_a, pin_b):
                continue
            stack.append((pos - 1, (p2, p1), (p2, node)))
    return results
