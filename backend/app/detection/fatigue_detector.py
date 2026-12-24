"""Conservative transparent indicator scoring. Not a trained classifier or diagnosis."""
from dataclasses import dataclass

@dataclass
class FatigueEstimate:
    score: float | None
    level: str
    confidence: float | None
    contributions: dict[str, float]
    quality: str
    message: str

def estimate_fatigue(features: dict, calibration: dict | None = None) -> FatigueEstimate:
    required = ("ear",)
    if not features.get("face_detected", True) or any(features.get(k) is None for k in required):
        return FatigueEstimate(None, "insufficient_data", None, {}, "low", "Face tracking is unavailable; no estimate shown.")
    cal = calibration or {}
    threshold = float(cal.get("ear_threshold", 0.21))
    ear = float(features["ear"])
    closure = max(0.0, float(features.get("eye_closure_duration", 0) or 0))
    blink = max(0.0, float(features.get("blink_rate_per_minute", 0) or 0))
    mar = max(0.0, float(features.get("mar", 0) or 0))
    yawns = max(0.0, float(features.get("yawning_frequency_per_minute", 0) or 0))
    pitch = abs(float(features.get("head_pitch", 0) or 0))
    # Indicators are bounded weighted heuristics; no clinical or learned probability claim.
    contributions = {
        "eye_closure": min(1.0, max(0.0, (threshold - ear) / max(threshold, 0.05)) * 0.45 + min(closure / 3, 1) * 0.55),
        "blink_pattern": min(1.0, max(0.0, (blink - 28) / 32)) * 0.5 + max(0.0, (8 - blink) / 8) * 0.25,
        "yawning_indicator": min(1.0, max(0.0, (mar - 0.55) / 0.8) * 0.55 + min(yawns / 3, 1) * 0.45),
        "head_posture": min(1.0, pitch / 35),
    }
    weights = {"eye_closure": .46, "blink_pattern": .18, "yawning_indicator": .18, "head_posture": .18}
    score = round(100 * sum(contributions[k] * weights[k] for k in weights))
    level = "elevated" if score >= 65 else "potential" if score >= 35 else "low"
    quality = "good" if int(features.get("sample_count", 1) or 0) >= 8 else "limited"
    return FatigueEstimate(score, level, None, contributions, quality,
        "Estimated fatigue indicators only; this is not a medical assessment.")
