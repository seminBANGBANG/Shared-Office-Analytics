import pandas as pd


def features(roster: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Reject overlapping or out-of-window sessions and retain empty cases."""
    if roster.isna().any().any() or not roster.case.is_unique or events.isna().any().any():
        raise ValueError("Missing values or duplicate cases")
    frame = events.merge(roster, on="case", validate="many_to_one").sort_values(["case", "entered"])
    if len(frame) != len(events):
        raise ValueError("Unknown case")
    previous = frame.groupby("case").left.shift()
    if ((frame.left <= frame.entered) | (frame.entered < previous) |
            (frame.entered < frame.start) | (frame.left > frame.start + pd.Timedelta(days=3))).any():
        raise ValueError("Invalid session interval")
    frame["hours"] = (frame.left - frame.entered).dt.total_seconds() / 3600
    summary = frame.groupby("case").hours.agg(count="size", mean="mean", low="min", high="max")
    result = roster.set_index("case").join(summary)
    result["count"] = result["count"].fillna(0).astype(int)
    result["spread"] = (result.high - result.low).where(result["count"] > 1)
    return result[["start", "count", "mean", "spread"]]


def split(frame: pd.DataFrame) -> tuple:
    """Freeze two calendar cutoffs before model fitting."""
    a, b = pd.Timestamp("2050-04-01"), pd.Timestamp("2050-06-30")
    return frame[frame.start < a], frame[(frame.start >= a) & (frame.start < b)], frame[frame.start >= b]
