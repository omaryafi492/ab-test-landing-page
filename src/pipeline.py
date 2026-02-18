"""Run the full analysis once and return every result in one dictionary."""
from . import data_prep as dp
from . import stats_tools as st


def run_all(path=dp.RAW_PATH):
    raw = dp.load_raw(path)
    clean, log = dp.clean(raw)
    clean = dp.add_time_features(clean)
    quality = dp.quality_report(raw, clean, log)
    summary = st.group_summary(clean)
    tests = st.two_proportion_tests(summary)
    boot = st.bootstrap_difference(clean)
    logit = st.logit_treatment(clean)
    time_model = st.logit_time_controls(clean)
    daily = st.daily_trend(clean)
    baseline = summary.loc["control", "rate"]
    power = st.power_summary(baseline, quality["control_n"], quality["treatment_n"])
    curve = st.power_curve(baseline, quality["control_n"], quality["treatment_n"])
    return {"raw": raw, "clean": clean, "quality": quality, "summary": summary,
            "tests": tests, "boot": boot, "logit": logit, "time_model": time_model,
            "daily": daily, "power": power, "curve": curve}
