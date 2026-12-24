"""Timestamp-safe rolling blink and eye closure tracker."""
from collections import deque
from dataclasses import dataclass
from typing import Deque

@dataclass
class BlinkEvent:
    duration_seconds: float
    timestamp: float

class BlinkTracker:
    def __init__(self, threshold: float = 0.21, window_seconds: float = 60.0, minimum_closed: float = 0.06, maximum_blink: float = 0.8):
        self.threshold, self.window_seconds = threshold, window_seconds
        self.minimum_closed, self.maximum_blink = minimum_closed, maximum_blink
        self.closed_since: float | None = None
        self.events: Deque[BlinkEvent] = deque()
        self.last_timestamp: float | None = None

    def update(self, ear: float | None, timestamp: float) -> dict:
        if self.last_timestamp is not None and timestamp <= self.last_timestamp:
            return self.snapshot(timestamp)
        self.last_timestamp = timestamp
        if ear is None or ear < 0:
            return self.snapshot(timestamp)
        if ear < self.threshold and self.closed_since is None:
            self.closed_since = timestamp
        elif ear >= self.threshold and self.closed_since is not None:
            duration = max(0.0, timestamp - self.closed_since)
            if self.minimum_closed <= duration <= self.maximum_blink:
                self.events.append(BlinkEvent(duration, timestamp))
            self.closed_since = None
        return self.snapshot(timestamp)

    def snapshot(self, now: float) -> dict:
        while self.events and now - self.events[0].timestamp > self.window_seconds:
            self.events.popleft()
        closure = max(0.0, now - self.closed_since) if self.closed_since is not None else 0.0
        return {"blink_count_window": len(self.events), "blink_rate_per_minute": len(self.events) * 60.0 / self.window_seconds,
                "eye_closure_duration": closure, "prolonged_closure": closure >= 1.5}
