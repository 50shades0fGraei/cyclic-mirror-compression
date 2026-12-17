from typing import List, Tuple


def apply_369_takeout(digits: List[int]) -> Tuple[List[int], List[int]]:
    """Step 1 (Forward): Apply -1 to 3, 6, and 9; record affected indices."""
    out = []
    takeout_indices = []
    for idx, d in enumerate(digits):
        if d in (3, 6, 9):
            out.append(d - 1)
            takeout_indices.append(idx)
        else:
            out.append(d)
    return out, takeout_indices


def restore_369_takeout(digits: List[int], takeout_indices: List[int]) -> List[int]:
    """Step 2 (Inverse): Restore +1 to positions marked during 3/6/9 takeout."""
    out = list(digits)
    for idx in takeout_indices:
        if 0 <= idx < len(out):
            out[idx] += 1
    return out


def adjust_sequential_repeats(digits: List[int]) -> Tuple[List[int], List[Tuple[int, int]]]:
    """Step 2 (Forward): Adjust right-hand sequential repeats left-to-right.
    +1 for {1, 4, 7}; -1 for {2, 3, 5, 6, 8, 9}; skip if second digit is 0.
    Returns adjusted digits and list of (index, delta) adjustments.
    """
    if not digits:
        return [], []
    out = list(digits)
    adjustments: List[Tuple[int, int]] = []
    for i in range(1, len(out)):
        if out[i] == out[i - 1]:
            val = out[i]
            if val == 0:
                continue
            elif val in (1, 4, 7):
                out[i] = val + 1
                adjustments.append((i, 1))
            elif val in (2, 3, 5, 6, 8, 9):
                out[i] = val - 1
                adjustments.append((i, -1))
    return out, adjustments


def undo_sequential_repeats(digits: List[int], adjustments: List[Tuple[int, int]]) -> List[int]:
    """Step 1 (Inverse): Undo sequential repeat adjustments in reverse order."""
    out = list(digits)
    for idx, delta in reversed(adjustments):
        if 0 <= idx < len(out):
            out[idx] -= delta
    return out
