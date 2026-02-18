"""Statistical functions: intervals, tests, bootstrap, regression and power."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy.stats import chi2, norm
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    proportion_confint,
    proportion_effectsize,
    proportions_ztest,
)

ALPHA = 0.05
SEED = 42


def group_summary(df):
    """Users, conversions, rate and 95% Wilson interval per group."""
    rows = []
    for g in ["control", "treatment"]:
        x = df.loc[df["group"] == g, "converted"]
        lo, hi = proportion_confint(x.sum(), len(x), alpha=ALPHA, method="wilson")
        rows.append({"group": g, "users": len(x), "conversions": int(x.sum()),
                     "rate": x.mean(), "ci_low": lo, "ci_high": hi})
    return pd.DataFrame(rows).set_index("group")


def two_proportion_tests(summary):
    """Two-sided and one-sided z-tests plus lift with 95% confidence intervals."""
    c, t = summary.loc["control"], summary.loc["treatment"]
    counts = np.array([t["conversions"], c["conversions"]])
    nobs = np.array([t["users"], c["users"]])
    z2, p2 = proportions_ztest(counts, nobs, alternative="two-sided")
    z1, p1 = proportions_ztest(counts, nobs, alternative="larger")
    diff = t["rate"] - c["rate"]
    # Wald interval for the difference in proportions (treatment minus control)
    se = np.sqrt(t["rate"] * (1 - t["rate"]) / t["users"] + c["rate"] * (1 - c["rate"]) / c["users"])
    zc = norm.ppf(1 - ALPHA / 2)
    diff_ci = (diff - zc * se, diff + zc * se)
    # Relative lift CI: delta-method interval on the log risk ratio
    rr = t["rate"] / c["rate"]
    se_log = np.sqrt((1 - t["rate"]) / (t["rate"] * t["users"]) + (1 - c["rate"]) / (c["rate"] * c["users"]))
    rel_ci = (np.exp(np.log(rr) - zc * se_log) - 1, np.exp(np.log(rr) + zc * se_log) - 1)
    return {
        "z_two_sided": z2, "p_two_sided": p2,
        "z_one_sided": z1, "p_one_sided_new_better": p1,
        "abs_lift": diff, "abs_lift_ci": diff_ci,
        "rel_lift": rr - 1, "rel_lift_ci": rel_ci,
    }


def bootstrap_difference(df, n_boot=10_000, seed=SEED):
    """Bootstrap the treatment minus control difference in conversion rate.

    Each group is resampled independently. Resampled conversion counts are drawn
    from a binomial distribution with the observed rate, which is equivalent to
    resampling users with replacement and keeps the run vectorised.
    """
    rng = np.random.default_rng(seed)
    c = df.loc[df["group"] == "control", "converted"]
    t = df.loc[df["group"] == "treatment", "converted"]
    c_rates = rng.binomial(len(c), c.mean(), n_boot) / len(c)
    t_rates = rng.binomial(len(t), t.mean(), n_boot) / len(t)
    diffs = t_rates - c_rates
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"diffs": diffs, "ci_low": lo, "ci_high": hi, "mean": diffs.mean(),
            "share_positive": float((diffs > 0).mean())}


def logit_treatment(df):
    """Logit of conversion on treatment: odds ratio and 95% CI."""
    d = df.assign(treatment=(df["group"] == "treatment").astype(int))
    fit = smf.logit("converted ~ treatment", data=d).fit(disp=0)
    ci = np.exp(fit.conf_int().loc["treatment"])
    return {"model": fit, "odds_ratio": float(np.exp(fit.params["treatment"])),
            "or_ci": (float(ci[0]), float(ci[1])), "p_value": float(fit.pvalues["treatment"])}


def logit_time_controls(df):
    """Logit with day of week, test week and a treatment by test week interaction.

    Returns the main-effects model, the interaction model and a likelihood
    ratio test for the interaction terms.
    """
    d = df.assign(treatment=(df["group"] == "treatment").astype(int))
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    d["day_of_week"] = pd.Categorical(d["day_of_week"], categories=days)
    base = smf.logit("converted ~ treatment + C(day_of_week) + C(test_week)", data=d).fit(disp=0)
    inter = smf.logit("converted ~ treatment * C(test_week) + C(day_of_week)", data=d).fit(disp=0)
    lr = 2 * (inter.llf - base.llf)
    df_diff = int(inter.df_model - base.df_model)
    lr_p = chi2.sf(lr, df_diff)
    # Treatment effect (odds ratio) within each test week from the interaction model
    effects = []
    weeks = sorted(d["test_week"].unique())
    for w in weeks:
        vec = np.zeros(len(inter.params))
        names = list(inter.params.index)
        vec[names.index("treatment")] = 1
        key = f"treatment:C(test_week)[T.{w}]"
        if key in names:
            vec[names.index(key)] = 1
        res = inter.t_test(vec)
        est, se = float(res.effect[0]), float(res.sd[0][0])
        effects.append({"test_week": w, "odds_ratio": np.exp(est),
                        "ci_low": np.exp(est - 1.96 * se), "ci_high": np.exp(est + 1.96 * se),
                        "p_value": float(res.pvalue)})
    return {"base": base, "interaction": inter, "lr_stat": lr, "lr_df": df_diff,
            "lr_p": float(lr_p), "week_effects": pd.DataFrame(effects).set_index("test_week")}


def daily_trend(df):
    """Daily conversion rate and users by group."""
    out = (df.groupby(["date", "group"])["converted"].agg(["mean", "size"])
             .rename(columns={"mean": "rate", "size": "users"}).reset_index())
    return out


def power_summary(baseline, n_control, n_treatment, lift=0.005, alpha=ALPHA, power=0.8):
    """Required sample, achieved power and minimum detectable effect."""
    solver = NormalIndPower()
    es = proportion_effectsize(baseline + lift, baseline)
    n_req = solver.solve_power(effect_size=es, alpha=alpha, power=power, ratio=1.0, alternative="two-sided")
    ratio = n_treatment / n_control
    achieved = solver.power(effect_size=es, nobs1=n_control, alpha=alpha, ratio=ratio, alternative="two-sided")
    mde_es = solver.solve_power(nobs1=n_control, alpha=alpha, power=power, ratio=ratio, alternative="two-sided")
    # Convert the standardised effect size back to a rate difference (Cohen's h)
    mde_rate = np.sin((2 * np.arcsin(np.sqrt(baseline)) + mde_es) / 2) ** 2
    return {"baseline": baseline, "lift": lift, "effect_size": es, "n_required_per_arm": float(n_req),
            "achieved_power": float(achieved), "mde_abs": float(mde_rate - baseline),
            "mde_relative": float((mde_rate - baseline) / baseline)}


def power_curve(baseline, n_control, n_treatment, lifts=None, alpha=ALPHA):
    """Power for a range of absolute lifts using the actual sample sizes."""
    lifts = np.linspace(0.0005, 0.01, 60) if lifts is None else lifts
    solver = NormalIndPower()
    ratio = n_treatment / n_control
    powers = [solver.power(proportion_effectsize(baseline + l, baseline), nobs1=n_control,
                           alpha=alpha, ratio=ratio, alternative="two-sided") for l in lifts]
    return pd.DataFrame({"lift": lifts, "power": powers})
