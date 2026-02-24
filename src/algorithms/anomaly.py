"""Anomaly detection on sentiment time series for shift alerts."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import numpy as np


@dataclass
class SentimentAnomaly:
    """A detected sentiment anomaly point."""
    date: datetime
    value: float
    z_score: float
    threshold: float
    direction: str  # "spike" or "drop"


def detect_sentiment_anomalies(
    dates: list[datetime],
    values: list[float],
    *,
    z_threshold: float = 2.0,
    min_values: int = 7,
    use_rolling: bool = True,
    window: int = 7,
) -> list[SentimentAnomaly]:
    """
    Flag days where sentiment is an outlier (high z-score).
    dates[i] and values[i] must align; values are e.g. daily mean sentiment score.
    """
    if len(dates) < min_values or len(values) < min_values:
        return []
    dates = list(dates)
    values = np.asarray(values, dtype=float)
    n = len(values)
    if use_rolling and n >= window:
        mean = np.convolve(values, np.ones(window) / window, mode="valid")
        std = np.array([
            np.std(values[max(0, i - window + 1) : i + 1]) if i >= 1 else 0.0
            for i in range(window - 1, n)
        ])
        # Avoid div by zero
        std[std < 1e-9] = 1e-9
        z = (values[window - 1 :] - mean) / std
        seg_dates = dates[window - 1 :]
    else:
        mean = np.mean(values)
        std = np.std(values) or 1e-9
        z = (values - mean) / std
        seg_dates = dates

    out: list[SentimentAnomaly] = []
    for i, (d, v, zi) in enumerate(zip(seg_dates, values[window - 1 :] if use_rolling and n >= window else values, z)):
        if abs(zi) < z_threshold:
            continue
        direction = "spike" if zi > 0 else "drop"
        out.append(SentimentAnomaly(date=d, value=float(v), z_score=float(zi), threshold=z_threshold, direction=direction))
    return out
