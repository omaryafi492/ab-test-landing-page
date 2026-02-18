"""Data loading, quality checks and cleaning for the landing page A/B test."""
from pathlib import Path

import pandas as pd
from scipy.stats import chisquare

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "ab_data.csv"


def load_raw(path=RAW_PATH):
    """Read the raw CSV with parsed timestamps."""
    return pd.read_csv(path, parse_dates=["timestamp"])


def mismatch_mask(df):
    """True where the group and landing page assignment disagree."""
    expected = df["group"].map({"control": "old_page", "treatment": "new_page"})
    return df["landing_page"] != expected


def clean(df):
    """Drop mismatched rows, then keep the first visit of any repeated user.

    Returns the clean frame and a dict with the counts removed at each step.
    """
    n_raw = len(df)
    bad = mismatch_mask(df)
    step1 = df.loc[~bad]
    dup_after_mismatch = int(step1["user_id"].duplicated().sum())
    step2 = (
        step1.sort_values("timestamp")
        .drop_duplicates(subset="user_id", keep="first")
        .sort_index()
        .reset_index(drop=True)
    )
    log = {
        "raw_rows": n_raw,
        "mismatched_rows": int(bad.sum()),
        "duplicate_user_rows_after_mismatch_removal": dup_after_mismatch,
        "clean_rows": len(step2),
        "total_removed": n_raw - len(step2),
    }
    return step2, log


def add_time_features(df):
    """Add calendar date, day of week and test week (1 to 3).

    The test spans 23 calendar days. Days 1 to 7 form week 1, days 8 to 14
    week 2, and days 15 to 23 week 3 (the final partial week is merged into
    week 3 so that no period holds only a day or two of traffic).
    """
    out = df.copy()
    out["date"] = out["timestamp"].dt.normalize()
    day_index = (out["date"] - out["date"].min()).dt.days
    out["test_day"] = day_index + 1
    out["test_week"] = (day_index // 7).clip(upper=2) + 1
    out["day_of_week"] = out["timestamp"].dt.day_name()
    return out


def quality_report(raw, clean_df, log):
    """Collect the data quality checks as a flat dict."""
    group_sizes = clean_df["group"].value_counts().reindex(["control", "treatment"])
    chi2, p = chisquare(group_sizes.values)  # expects a 50/50 split
    return {
        **log,
        "missing_values": int(raw.isna().sum().sum()),
        "unique_users_raw": int(raw["user_id"].nunique()),
        "unique_users_clean": int(clean_df["user_id"].nunique()),
        "window_start": raw["timestamp"].min(),
        "window_end": raw["timestamp"].max(),
        "window_days": int((raw["timestamp"].max().normalize() - raw["timestamp"].min().normalize()).days + 1),
        "control_n": int(group_sizes["control"]),
        "treatment_n": int(group_sizes["treatment"]),
        "srm_chi2": float(chi2),
        "srm_p_value": float(p),
    }
