"""Toy audience-demand model used for simulated ticketing. Replace with a fitted model later."""

from __future__ import annotations

import random
from datetime import datetime


def demand_multiplier(starts_at: datetime) -> float:
    m = 1.0
    if 18 <= starts_at.hour < 23:
        m *= 1.2
    elif starts_at.hour < 14:
        m *= 0.75
    if starts_at.weekday() >= 5:
        m *= 1.15
    return m


def simulate_attendance(
    capacity: int, expected_demand: int, starts_at: datetime, rng: random.Random
) -> int:
    """Draw how many tickets a screening sells, capped by capacity."""
    mean = expected_demand * demand_multiplier(starts_at)
    sold = round(rng.gauss(mean, max(mean * 0.25, 1)))
    return max(0, min(capacity, sold))
