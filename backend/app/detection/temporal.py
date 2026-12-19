"""Lightweight rolling feature aggregation independent of camera hardware."""
from collections import deque
from statistics import mean

class TemporalFeatures:
    def __init__(self, window_seconds=30.0):
        self.window_seconds = window_seconds
        self.samples = deque()
    def add(self, timestamp: float, **features):
        if self.samples and timestamp <= self.samples[-1][0]:
            return self.snapshot(timestamp)
        self.samples.append((timestamp, features))
        while self.samples and timestamp - self.samples[0][0] > self.window_seconds:
            self.samples.popleft()
        return self.snapshot(timestamp)
    def snapshot(self, now=None):
        if not self.samples:
            return {"sample_count": 0}
        keys = set.intersection(*(set(row.keys()) for _, row in self.samples))
        result = {key: mean(float(row[key]) for _, row in self.samples if row[key] is not None) for key in keys
                  if all(row[key] is not None for _, row in self.samples)}
        result["sample_count"] = len(self.samples)
        return result
