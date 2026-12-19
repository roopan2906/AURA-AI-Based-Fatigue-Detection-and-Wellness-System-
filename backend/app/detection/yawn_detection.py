"""Mouth aspect ratio and sustained-opening event detection."""
from math import hypot
from typing import Sequence

def mouth_aspect_ratio(points: Sequence[Sequence[float]]) -> float:
    """Calculate MAR from eight points: corners, upper/lower lip pairs."""
    if len(points) != 8:
        raise ValueError("MAR requires exactly eight mouth points")
    dist = lambda a, b: hypot(float(a[0])-float(b[0]), float(a[1])-float(b[1]))
    width = dist(points[0], points[4])
    if width <= 1e-9:
        raise ValueError("Mouth width must be greater than zero")
    return (dist(points[1], points[7]) + dist(points[2], points[6]) + dist(points[3], points[5])) / (3 * width)
