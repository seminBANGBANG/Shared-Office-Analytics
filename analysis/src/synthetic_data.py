"""Invented scenarios. No external data or fitted parameters."""
import numpy as np
import pandas as pd


def generate(seed: int = 73) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Make disjoint cohorts of quick visits and long work blocks."""
    rng = np.random.default_rng(seed)
    roster, events = [], []
    for period in range(3):
        for index in range(360):
            key = period * 360 + index
            start = pd.Timestamp("2050-01-01") + pd.Timedelta(days=period * 90 + index % 60)
            roster.append((key, start))
            if index % 19 == 0:
                continue
            count = int(rng.integers(2, 5)) if rng.random() < 0.5 else 1
            center = rng.choice([0.75, 3.8]) + period * 0.12
            for j in range(count):
                hours = float(np.clip(rng.normal(center, 0.55), 0.1, 6))
                entered = start + pd.Timedelta(hours=8 + 8 * j)
                events.append((key, entered, entered + pd.Timedelta(hours=hours)))
    return (pd.DataFrame(roster, columns=["case", "start"]),
            pd.DataFrame(events, columns=["case", "entered", "left"]))
