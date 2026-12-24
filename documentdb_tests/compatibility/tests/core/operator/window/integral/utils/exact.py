"""Exact sums of $integral areas, used to compute expected values.

Each area is computed in doubles step by step, ((y1 + y2) * (x2 - x1)) / 2;
their sum is then exact (fractions), rounded once to a double.
"""

from __future__ import annotations

import random
from fractions import Fraction


def double_area(x1: float, y1: float, x2: float, y2: float) -> float:
    """((y1 + y2) * (x2 - x1)) / 2 with one double rounding per step."""
    return ((y1 + y2) * (x2 - x1)) / 2


def rounded_exact_sum(areas: list[float]) -> float:
    """The exact sum of the double areas, rounded once to a double."""
    return float(sum((Fraction(a) for a in areas), Fraction(0)))


def frame_results(points: list[tuple[float, float]], lower: int | None) -> list:
    """The expected row of each point for a documents frame [lower, 0], or ["unbounded", 0]
    when lower is None: int32 0 for a frame of one point, else the rounded exact sum."""
    rows: list[dict[str, float]] = []
    for i in range(len(points)):
        first = 0 if lower is None else max(0, i + lower)
        frame = points[first : i + 1]
        if len(frame) == 1:
            rows.append({"result": 0})
            continue
        areas = [double_area(*frame[j - 1], *frame[j]) for j in range(1, len(frame))]
        rows.append({"result": rounded_exact_sum(areas)})
    return rows


def random_points(seed: int, count: int, wide: bool) -> list[tuple[float, float]]:
    """Seeded points at x 0, 1, 2, ... with random double y: in [-50, 50), or over 30 decades
    when `wide`, with an occasional 1e17 spike."""
    rng = random.Random(seed)
    points = []
    for i in range(count):
        if wide:
            y = (rng.random() - 0.5) * 10.0 ** rng.randint(-15, 15)
            if rng.random() < 0.02:
                y = 1e17
        else:
            y = (rng.random() - 0.5) * 100
        points.append((float(i), y))
    return points
