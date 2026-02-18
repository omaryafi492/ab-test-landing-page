"""Build the self-contained HTML experiment readout (dashboard/ab_test_report.html).

The page is laid out as an editorial research brief: the decision first, one lead
figure, numbered figures with captions, and a full results table at the end.
Colour carries identity only: blue is the old page, orange is the new page, and
everything that is not tied to a group is drawn in ink.
"""
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

from .style import CONTROL, TREATMENT

OUT_PATH = Path(__file__).resolve().parent.parent / "dashboard" / "ab_test_report.html"

PAPER = "#fbfaf7"
INK = "#141413"
INK_2 = "#52514e"
MUTED = "#898781"
GRID = "#e8e7e1"
BASELINE = "#c3c2b7"
LIGHT_INK = "#d6d5ce"
SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif'

GROUP_LABEL = {"control": "Old page", "treatment": "New page"}
GROUP_COLOUR = {"control": CONTROL, "treatment": TREATMENT}
PLOT_CONFIG = {"displayModeBar": False, "responsive": True}


def _style(fig, height, xtitle="", ytitle="", margin=None):
    """Apply the readout's chart styling: paper surface, hairline grid, sans labels."""
    fig.update_layout(
        height=height,
        paper_bgcolor=PAPER,
        plot_bgcolor=PAPER,
        font={"family": SANS, "size": 13, "color": INK_2},
        margin=margin or {"l": 64, "r": 24, "t": 12, "b": 56},
        showlegend=False,
        hoverlabel={"bgcolor": "#ffffff", "bordercolor": BASELINE, "font": {"family": SANS, "size": 13, "color": INK}},
        bargap=0.06,
    )
    axis = {"gridcolor": GRID, "gridwidth": 1, "zeroline": False, "linecolor": BASELINE, "ticks": "",
            "tickfont": {"color": INK_2, "size": 12}, "title_font": {"color": INK_2, "size": 13},
            "title_standoff": 14}
    fig.update_xaxes(title_text=xtitle, **axis)
    fig.update_yaxes(title_text=ytitle, **axis)
    return fig


def fig_conversion(r):
    """Dot plot with 95% Wilson intervals on a zoomed axis, so the overlap is visible."""
    s = r["summary"]
    fig = go.Figure()
    for g in ["control", "treatment"]:
        row = s.loc[g]
        fig.add_scatter(
            x=[row["rate"] * 100], y=[GROUP_LABEL[g]], mode="markers",
            marker={"size": 16, "color": GROUP_COLOUR[g], "line": {"color": PAPER, "width": 2}},
            error_x={"type": "data", "symmetric": False, "color": GROUP_COLOUR[g], "thickness": 2, "width": 0,
                     "array": [(row["ci_high"] - row["rate"]) * 100],
                     "arrayminus": [(row["rate"] - row["ci_low"]) * 100]},
            hovertemplate=(f"{GROUP_LABEL[g]}<br>Conversion {row['rate'] * 100:.2f}%<br>"
                           f"95% interval {row['ci_low'] * 100:.2f}% to {row['ci_high'] * 100:.2f}%<br>"
                           f"Users {int(row['users']):,}<extra></extra>"),
        )
        fig.add_annotation(x=row["ci_high"] * 100, y=GROUP_LABEL[g], xshift=14, xanchor="left", showarrow=False,
                           text=f"<b>{row['rate'] * 100:.2f}%</b>  ({row['ci_low'] * 100:.2f} to {row['ci_high'] * 100:.2f})",
                           font={"color": INK, "size": 13})
    _style(fig, 180, "Conversion rate (% of users), dots with 95% interval", "",
           margin={"l": 96, "r": 24, "t": 8, "b": 56})
    fig.update_xaxes(range=[11.55, 12.65], ticksuffix="%", dtick=0.1)
    fig.update_yaxes(autorange="reversed", showgrid=False, linecolor="rgba(0,0,0,0)", tickfont={"color": INK, "size": 14})
    return fig


def fig_bootstrap(r):
    """Histogram of resampled differences; bars inside the 95% interval in ink, tails in light grey."""
    b = r["boot"]
    diffs = b["diffs"] * 100
    edges = np.linspace(-0.65, 0.35, 81)
    counts, _ = np.histogram(diffs, bins=edges)
    mids = (edges[:-1] + edges[1:]) / 2
    inside = (mids >= b["ci_low"] * 100) & (mids <= b["ci_high"] * 100)
    fig = go.Figure(go.Bar(
        x=mids, y=counts, width=(edges[1] - edges[0]) * 0.86,
        marker={"color": np.where(inside, INK_2, LIGHT_INK).tolist(), "line": {"width": 0}},
        hovertemplate="Difference %{x:.2f} points<br>Resamples %{y:,}<extra></extra>",
    ))
    top = counts.max() * 1.12
    fig.add_shape(type="line", x0=0, x1=0, y0=0, y1=top, line={"color": TREATMENT, "width": 2})
    fig.add_annotation(x=0, y=top, text="No difference", showarrow=False, xanchor="left", xshift=6,
                       yanchor="top", font={"color": INK, "size": 12})
    for v, side in ((b["ci_low"] * 100, "right"), (b["ci_high"] * 100, "left")):
        fig.add_annotation(x=v, y=counts.max() * 0.5, text=f"{v:+.2f}", showarrow=False, xanchor=side,
                           xshift=-6 if side == "right" else 6, font={"color": INK_2, "size": 12})
    _style(fig, 330, "New page minus old page (percentage points)", "Resamples")
    fig.update_yaxes(range=[0, top], showgrid=True)
    fig.update_xaxes(range=[-0.65, 0.35], dtick=0.1, tickformat="+.1f")
    return fig


def fig_daily(r):
    d = r["daily"]
    fig = go.Figure()
    for g in ["control", "treatment"]:
        x = d[d["group"] == g]
        fig.add_scatter(
            x=x["date"], y=x["rate"] * 100, mode="lines+markers", name=GROUP_LABEL[g],
            line={"color": GROUP_COLOUR[g], "width": 2, "shape": "linear"},
            marker={"size": 8, "color": GROUP_COLOUR[g], "line": {"color": PAPER, "width": 2}},
            customdata=x["users"],
            hovertemplate="%{x|%d %b}<br>Conversion %{y:.2f}%<br>Users %{customdata:,}<extra>" + GROUP_LABEL[g] + "</extra>",
        )
    _style(fig, 340, "", "Daily conversion rate (%)")
    fig.update_layout(showlegend=True, hovermode="x unified",
                      legend={"orientation": "h", "x": 0, "y": 1.1, "xanchor": "left", "font": {"color": INK, "size": 13},
                              "bgcolor": "rgba(0,0,0,0)"},
                      margin={"l": 64, "r": 24, "t": 40, "b": 40})
    fig.update_xaxes(tickformat="%d %b", dtick=3 * 86400000, showgrid=False)
    fig.update_yaxes(ticksuffix="%")
    return fig


def fig_weekly(r):
    """Forest plot of the treatment odds ratio in each test week."""
    w = r["time_model"]["week_effects"]
    labels = [f"Week {i}" for i in w.index]
    fig = go.Figure(go.Scatter(
        x=w["odds_ratio"], y=labels, mode="markers",
        marker={"size": 12, "color": INK, "symbol": "square", "line": {"color": PAPER, "width": 2}},
        error_x={"type": "data", "symmetric": False, "color": INK, "thickness": 1.5, "width": 0,
                 "array": w["ci_high"] - w["odds_ratio"], "arrayminus": w["odds_ratio"] - w["ci_low"]},
        hovertemplate="%{y}<br>Odds ratio %{x:.3f}<extra></extra>",
    ))
    fig.add_shape(type="line", x0=1, x1=1, y0=-0.5, y1=len(w) - 0.5, line={"color": MUTED, "width": 1})
    fig.add_annotation(x=1, y=1, yref="paper", text="No effect", showarrow=False, yanchor="bottom", xanchor="center",
                       yshift=4, font={"color": INK_2, "size": 12})
    for lab, (_, row) in zip(labels, w.iterrows()):
        fig.add_annotation(x=row["ci_high"], y=lab, text=f"<b>{row['odds_ratio']:.3f}</b>", showarrow=False,
                           xanchor="left", xshift=10, font={"color": INK, "size": 13})
    _style(fig, 250, "Odds ratio, new page versus old page (95% interval)", "",
           margin={"l": 80, "r": 24, "t": 30, "b": 56})
    fig.update_xaxes(range=[0.93, 1.06], dtick=0.02)
    fig.update_yaxes(autorange="reversed", showgrid=False, linecolor="rgba(0,0,0,0)", tickfont={"color": INK, "size": 14})
    return fig


def fig_power(r):
    c, p = r["curve"], r["power"]
    x, y = c["lift"] * 100, c["power"] * 100
    fig = go.Figure()
    fig.add_scatter(x=x, y=y, mode="lines", line={"color": INK, "width": 2},
                    hovertemplate="True lift %{x:.2f} points<br>Power %{y:.1f}%<extra></extra>")
    fig.add_shape(type="line", x0=x.min(), x1=x.max(), y0=80, y1=80, line={"color": MUTED, "width": 1})
    fig.add_annotation(x=x.max(), y=80, text="80% power", showarrow=False, xanchor="right", yanchor="bottom",
                       font={"color": INK_2, "size": 12})
    mde = p["mde_abs"] * 100
    fig.add_scatter(x=[mde], y=[80], mode="markers", marker={"size": 10, "color": PAPER, "line": {"color": INK, "width": 2}},
                    hovertemplate="Minimum detectable effect %{x:.2f} points<extra></extra>")
    fig.add_annotation(x=mde, y=80, text=f"Detectable lift {mde:.2f} points", showarrow=False, xanchor="left",
                       yanchor="top", xshift=8, yshift=-4, font={"color": INK, "size": 12})
    lift, pw = p["lift"] * 100, p["achieved_power"] * 100
    fig.add_scatter(x=[lift], y=[pw], mode="markers", marker={"size": 11, "color": INK, "line": {"color": PAPER, "width": 2}},
                    hovertemplate="0.5 point lift<br>Power %{y:.1f}%<extra></extra>")
    fig.add_annotation(x=lift, y=pw, text=f"0.5 point lift: {pw:.1f}% power", showarrow=False, xanchor="left",
                       yanchor="top", xshift=10, yshift=-6, font={"color": INK, "size": 12})
    _style(fig, 330, "True absolute lift (percentage points)", "Statistical power (%)")
    fig.update_yaxes(range=[0, 104], ticksuffix="%", dtick=20)
    fig.update_xaxes(dtick=0.1)
    return fig


CSS = """
:root { --paper:#fbfaf7; --ink:#141413; --ink2:#52514e; --muted:#898781; --rule:#e1e0d9;
        --old:%(old)s; --new:%(new)s; }
* { box-sizing: border-box; }
html { background: var(--paper); }
body { margin: 0; color: var(--ink); background: var(--paper);
       font: 18px/1.62 Charter, "Iowan Old Style", "Palatino Linotype", Georgia, serif;
       -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; }
.sans, .meta, .result, figcaption, table, .key { font-family: %(sans)s; }
article { max-width: 880px; margin: 0 auto; padding: 80px 36px 104px; }
h1 { font-size: 48px; line-height: 1.06; font-weight: 600; letter-spacing: -0.02em; margin: 0 0 18px; }
.meta { font-size: 15px; color: var(--ink2); margin: 0; }
.meta span + span::before { content: ""; display: inline-block; width: 4px; height: 4px; border-radius: 50%%;
                            background: var(--muted); margin: 0 12px; vertical-align: middle; }
.decision { margin: 56px 0 0; padding-top: 28px; border-top: 2px solid var(--ink); }
.decision h2 { font-size: 34px; line-height: 1.15; font-weight: 600; letter-spacing: -0.015em; margin: 0 0 16px; }
.decision p { margin: 0 0 14px; max-width: 760px; }
.result { display: grid; grid-template-columns: 1.15fr 1fr; margin: 40px 0 0;
          border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); }
.hero { padding: 30px 32px 30px 0; }
.hero .num { font-size: 68px; font-weight: 600; letter-spacing: -0.03em; line-height: 1; color: var(--ink); }
.hero .num small { font-size: 26px; font-weight: 500; letter-spacing: 0; color: var(--ink2); margin-left: 6px; }
.hero .lbl { font-size: 15px; color: var(--ink); margin-top: 14px; }
.hero .sub { font-size: 14px; color: var(--ink2); margin-top: 4px; }
.stats { display: grid; grid-template-columns: 1fr 1fr; border-left: 1px solid var(--rule); }
.stat { padding: 22px 0 20px 24px; }
.stat:nth-child(n+3) { border-top: 1px solid var(--rule); }
.stat:nth-child(even) { border-left: 1px solid var(--rule); }
.stat .num { font-size: 30px; font-weight: 600; letter-spacing: -0.02em; line-height: 1.1; }
.stat .lbl { font-size: 13px; color: var(--ink2); margin-top: 6px; display: flex; align-items: center; gap: 8px; }
.dot { width: 10px; height: 10px; border-radius: 50%%; flex: none; }
section { margin-top: 72px; }
section h2 { font-size: 26px; line-height: 1.2; font-weight: 600; letter-spacing: -0.01em; margin: 0 0 10px; }
section > p { margin: 0 0 22px; color: var(--ink); max-width: 760px; }
figure { margin: 0; }
figcaption { font-size: 13px; line-height: 1.5; color: var(--ink2); margin-top: 6px; padding-top: 10px;
             border-top: 1px solid var(--rule); }
figcaption b { color: var(--ink); font-weight: 600; }
table { width: 100%%; border-collapse: collapse; font-size: 14px; border-top: 2px solid var(--ink);
        border-bottom: 2px solid var(--ink); margin-top: 8px; }
thead th { text-align: left; font-weight: 600; padding: 11px 0; border-bottom: 1px solid var(--ink); }
tbody th { text-align: left; font-weight: 400; color: var(--ink2); padding: 10px 24px 10px 0; width: 46%%; }
tbody td { padding: 10px 0; font-variant-numeric: tabular-nums; color: var(--ink); }
tbody tr + tr th, tbody tr + tr td { border-top: 1px solid #eeede8; }
@media (max-width: 760px) {
  article { padding: 48px 20px 72px; }
  h1 { font-size: 34px; }
  .result { grid-template-columns: 1fr; }
  .hero { padding-right: 0; }
  .stats { border-left: 0; border-top: 1px solid var(--rule); }
  .stat { padding-left: 0; }
  .stat:nth-child(even) { padding-left: 20px; }
}
"""


def _pct(x, d=2):
    return f"{x * 100:.{d}f}%"


def _pts(x, d=2):
    return f"{x * 100:+.{d}f}"


def _fig_html(fig, include_js):
    return fig.to_html(full_html=False, include_plotlyjs=include_js, config=PLOT_CONFIG)


def build_report(r, path=OUT_PATH):
    q, s, t, b, p, lg, tm = r["quality"], r["summary"], r["tests"], r["boot"], r["power"], r["logit"], r["time_model"]
    c, tr = s.loc["control"], s.loc["treatment"]
    figs = [fig_conversion(r), fig_bootstrap(r), fig_daily(r), fig_weekly(r), fig_power(r)]
    divs = [_fig_html(f, i == 0) for i, f in enumerate(figs)]

    piv = r["daily"].pivot(index="date", columns="group", values="rate")
    n_ahead, n_days = int((piv["treatment"] > piv["control"]).sum()), len(piv)
    rows = [
        ("Users analysed", f"{q['clean_rows']:,} ({q['control_n']:,} old page, {q['treatment_n']:,} new page)"),
        ("Records removed in cleaning", f"{q['total_removed']:,} ({q['mismatched_rows']:,} mismatched, "
                                        f"{q['duplicate_user_rows_after_mismatch_removal']:,} repeated user)"),
        ("Sample ratio check", f"chi-square p&nbsp;=&nbsp;{q['srm_p_value']:.3f}"),
        ("Conversion, old page", f"{_pct(c['rate'])} (95% CI {_pct(c['ci_low'])} to {_pct(c['ci_high'])})"),
        ("Conversion, new page", f"{_pct(tr['rate'])} (95% CI {_pct(tr['ci_low'])} to {_pct(tr['ci_high'])})"),
        ("Absolute lift", f"{_pts(t['abs_lift'])} points (95% CI {_pts(t['abs_lift_ci'][0])} to {_pts(t['abs_lift_ci'][1])})"),
        ("Relative lift", f"{t['rel_lift'] * 100:+.2f}% (95% CI {t['rel_lift_ci'][0] * 100:+.2f}% to {t['rel_lift_ci'][1] * 100:+.2f}%)"),
        ("Two-sided z-test", f"z = {t['z_two_sided']:.3f}, p&nbsp;=&nbsp;{t['p_two_sided']:.3f}"),
        ("One-sided z-test, new page better", f"p = {t['p_one_sided_new_better']:.3f}"),
        ("Bootstrap 95% interval of the difference", f"{_pts(b['ci_low'])} to {_pts(b['ci_high'])} points"),
        ("Logistic regression odds ratio", f"{lg['odds_ratio']:.3f} (95% CI {lg['or_ci'][0]:.3f} to {lg['or_ci'][1]:.3f}), p&nbsp;=&nbsp;{lg['p_value']:.3f}"),
        ("Treatment by week interaction", f"likelihood ratio test p&nbsp;=&nbsp;{tm['lr_p']:.3f}"),
        ("Users needed per arm for a 0.5 point lift", f"{p['n_required_per_arm']:,.0f}"),
        ("Power for a 0.5 point lift", _pct(p["achieved_power"], 1)),
        ("Minimum detectable effect at 80% power", f"{p['mde_abs'] * 100:.2f} points ({p['mde_relative'] * 100:.1f}% relative)"),
    ]
    table = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)
    css = CSS % {"old": CONTROL, "new": TREATMENT, "sans": SANS}

    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Landing Page A/B Test: Experiment Readout</title><style>{css}</style></head>
<body><article>

<h1>Landing page A/B test</h1>
<p class="meta"><span>Experiment readout</span><span>{q['window_start'].day} {q['window_start']:%B} to {q['window_end'].day} {q['window_end']:%B %Y}</span><span>{q['clean_rows']:,} users</span></p>

<div class="decision">
  <h2>Keep the old page. The new page did not improve conversion.</h2>
  <p>The new page converted {_pct(tr['rate'])} of users against {_pct(c['rate'])} for the old page. The difference is
  not statistically significant (two-sided p&nbsp;=&nbsp;{t['p_two_sided']:.3f}), and the test for the new page being better gives
  p&nbsp;=&nbsp;{t['p_one_sided_new_better']:.3f}.</p>
  <p>The test was large enough to trust this result: it had {_pct(p['achieved_power'], 1)} power to detect a 0.5 point
  lift, and the 95% interval rules out any gain larger than about {t['abs_lift_ci'][1] * 100:.1f} points.</p>
</div>

<div class="result">
  <div class="hero">
    <div class="num">{t['abs_lift'] * 100:+.2f}<small>points</small></div>
    <div class="lbl">Change in conversion, new page minus old page</div>
    <div class="sub">95% interval {_pts(t['abs_lift_ci'][0])} to {_pts(t['abs_lift_ci'][1])} points</div>
  </div>
  <div class="stats">
    <div class="stat"><div class="num">{_pct(c['rate'])}</div><div class="lbl"><span class="dot" style="background:var(--old)"></span>Old page conversion</div></div>
    <div class="stat"><div class="num">{_pct(tr['rate'])}</div><div class="lbl"><span class="dot" style="background:var(--new)"></span>New page conversion</div></div>
    <div class="stat"><div class="num">{t['p_two_sided']:.3f}</div><div class="lbl">Two-sided p-value</div></div>
    <div class="stat"><div class="num">{_pct(p['achieved_power'], 1)}</div><div class="lbl">Power for a 0.5 point lift</div></div>
  </div>
</div>

<section>
  <h2>The two pages convert at almost the same rate</h2>
  <p>Both rates sit near 12%, and their 95% intervals overlap almost entirely.</p>
  <figure>{divs[0]}<figcaption><b>Figure 1.</b> Conversion rate by landing page with 95% Wilson intervals,
  {q['control_n']:,} users on the old page and {q['treatment_n']:,} on the new page.</figcaption></figure>
</section>

<section>
  <h2>Zero sits well inside the range of plausible differences</h2>
  <p>Resampling users 10,000 times gives a 95% interval of {_pts(b['ci_low'])} to {_pts(b['ci_high'])} points.
  Only {b['share_positive'] * 100:.1f}% of resamples show the new page ahead.</p>
  <figure>{divs[1]}<figcaption><b>Figure 2.</b> Bootstrap distribution of the difference in conversion rate.
  Dark bars fall inside the 95% interval; the orange line marks no difference.</figcaption></figure>
</section>

<section>
  <h2>No novelty or primacy effect over the test window</h2>
  <p>Daily rates move together. The new page is ahead on {n_ahead} of {n_days} days, and the gap neither widens
  nor fades as the test runs.</p>
  <figure>{divs[2]}<figcaption><b>Figure 3.</b> Daily conversion rate by landing page, {q['window_start'].day} {q['window_start']:%B}
  to {q['window_end'].day} {q['window_end']:%B %Y}. The first and last days are partial.</figcaption></figure>
</section>

<section>
  <h2>The effect is the same in every week</h2>
  <p>A logistic regression with a treatment by week interaction, controlling for day of week, finds no change in the
  effect over time (likelihood ratio test p&nbsp;=&nbsp;{tm['lr_p']:.3f}).</p>
  <figure>{divs[3]}<figcaption><b>Figure 4.</b> Odds ratio of converting on the new page versus the old page in each
  test week, with 95% intervals. Values below 1 favour the old page.</figcaption></figure>
</section>

<section>
  <h2>The test could have detected a small real gain</h2>
  <p>With {q['control_n']:,} and {q['treatment_n']:,} users per arm, the test detects a lift of
  {p['mde_abs'] * 100:.2f} points with 80% power. A 0.5 point lift needs {p['n_required_per_arm']:,.0f} users per arm,
  less than half the sample collected.</p>
  <figure>{divs[4]}<figcaption><b>Figure 5.</b> Power of a two-sided test at alpha 0.05 for a range of true lifts,
  given the sample collected.</figcaption></figure>
</section>

<section>
  <h2>Full results</h2>
  <table><thead><tr><th>Measure</th><th>Result</th></tr></thead><tbody>{table}</tbody></table>
</section>

</article></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    return path
