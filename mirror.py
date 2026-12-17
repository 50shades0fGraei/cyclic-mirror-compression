from typing import List


def build_mirror_map(digits: List[int]) -> List[int]:
    """Consolidate and detach ('cut') the mirror image centered around the wraparound seam."""
    return list(reversed(digits))


def central_wrap_layout(digits: List[int]) -> str:
    """Visualize the central wraparound meeting its consolidated mirror image."""
    mirror = build_mirror_map(digits)
    left = "".join(str(d) for d in digits)
    right = "".join(str(d) for d in mirror)
    return f"{left}-{right}"


def verify_with_mirror(candidate: List[int], mirror_map: List[int]) -> bool:
    """Verify candidate sequence against the detached consolidated mirror reference."""
    return list(reversed(candidate)) == mirror_map
