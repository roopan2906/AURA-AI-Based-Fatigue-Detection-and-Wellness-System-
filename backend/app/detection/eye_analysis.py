"""Geometry helpers for normalized MediaPipe eye landmark points."""
from math import hypot
from typing import Sequence

def _distance(a: Sequence[float], b: Sequence[float]) -> float:
    return hypot(float(a[0]) - float(b[0]), float(a[1]) - float(b[1]))

def eye_aspect_ratio(points: Sequence[Sequence[float]]) -> float:
    """Calculate EAR from six points ordered p1..p6 around the eye."""
    if len(points) != 6:
        raise ValueError("EAR requires exactly six eye points")
    horizontal = _distance(points[0], points[3])
    if horizontal <= 1e-9:
        raise ValueError("Eye width must be greater than zero")
    return (_distance(points[1], points[5]) + _distance(points[2], points[4])) / (2.0 * horizontal)
