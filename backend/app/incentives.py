PERFORMANCE_THRESHOLD = 60.0
ELIGIBLE_BONUS_AT_THRESHOLD = 20.0
MAX_BONUS_PERCENTAGE = 50.0
BONUS_SLOPE = (
    MAX_BONUS_PERCENTAGE - ELIGIBLE_BONUS_AT_THRESHOLD
) / (100.0 - PERFORMANCE_THRESHOLD)


def calculate_bonus(performance_percentage: float) -> dict:
    """Calculate the salary bonus; threshold, starting bonus, cap, and slope are configurable."""
    p = max(0.0, float(performance_percentage))
    if p < PERFORMANCE_THRESHOLD:
        b = 0.0
    else:
        b = ELIGIBLE_BONUS_AT_THRESHOLD + (p - PERFORMANCE_THRESHOLD) * BONUS_SLOPE
        b = min(MAX_BONUS_PERCENTAGE, b)
    band = (
        "Below Threshold"
        if p < PERFORMANCE_THRESHOLD
        else "Average"
        if p < 75
        else "Good"
        if p < 85
        else "Excellent"
    )
    return {
        "performance_percentage": round(p, 2),
        "bonus_percentage": round(b, 2),
        "eligible": b > 0,
        "band": band,
        "explanation": f"Score {p:.0f}% → {b:.0f}% salary bonus",
    }
