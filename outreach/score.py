
"""Ranking: closings x recency x distance x price fit.

The four factors come from the project's design. The curve shapes and default
parameters below are this reference implementation's choices. They are
configurable, and they are documented so a sales leader can argue with them.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date


@dataclass
class ScoreConfig:
    as_of: date
    price_band: tuple = (300_000, 400_000)
    recency_half_life_days: int = 180
    distance_scale_miles: float = 10.0


def recency_factor(last_close, cfg: ScoreConfig) -> float:
    if not last_close:
        return 0.25  # unknown recency: keep, but behind anyone with a dated closing
    days = max(0, (cfg.as_of - last_close).days)
    return 0.5 ** (days / cfg.recency_half_life_days)


def distance_factor(miles, cfg: ScoreConfig) -> float:
    if miles is None:
        return 0.5
    return 1 / (1 + max(0.0, miles) / cfg.distance_scale_miles)


def price_fit_factor(avg_price, cfg: ScoreConfig) -> float:
    lo, hi = cfg.price_band
    if avg_price is None:
        return 0.5
    if lo <= avg_price <= hi:
        return 1.0
    gap = (lo - avg_price) if avg_price < lo else (avg_price - hi)
    return max(0.1, 1 - gap / (hi - lo))


def score(closings, last_close, miles, avg_price, cfg: ScoreConfig) -> float:
    c = closings or 0
    if c <= 0:
        return 0.0
    return round(math.log1p(c) * recency_factor(last_close, cfg) * distance_factor(miles, cfg)
                 * price_fit_factor(avg_price, cfg) * 100, 2)

