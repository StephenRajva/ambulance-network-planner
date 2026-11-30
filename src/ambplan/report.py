"""Run the full planning study and write tables, charts and a summary."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from .city import HOURLY_PROFILE, City, zone_site_times  # noqa: E402
from .fleet import ambulances_needed, erlang_c  # noqa: E402
from .placement import coverage_matrix, greedy, mclp  # noqa: E402
from .simulate import simulate  # noqa: E402

TARGET_MIN = 10.0
COVERAGE_GOAL = 0.90
CALLS_PER_DAY = 70
JOB_MIN = 65.0        # mean job cycle used for Erlang-C (simulation draws its own)
PEAK_HOUR = 18


def run(out_dir: Path, calls_per_day: float = CALLS_PER_DAY) -> dict:
    fig_dir = out_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    city = City()
    w = city.demand_weight

    # 1. Coverage curve: best k stations for peak and off-peak travel speeds
    cov_peak = coverage_matrix(zone_site_times(city, PEAK_HOUR), TARGET_MIN)
    cov_off = coverage_matrix(zone_site_times(city, 3), TARGET_MIN)
    rows = []
    for k in range(1, 13):
        s_peak, c_peak = mclp(w, cov_peak, k)
        _, c_greedy = greedy(w, cov_peak, k)
        _, c_off = mclp(w, cov_off, k)
        rows.append({"stations": k, "peak_coverage": c_peak, "peak_greedy": c_greedy, "offpeak_coverage": c_off, "sites": s_peak})
    curve = pd.DataFrame(rows)
    meets = curve[curve["peak_coverage"] >= COVERAGE_GOAL]
    k_star = int(meets["stations"].iloc[0]) if len(meets) else int(curve["stations"].iloc[-1])
    sites = curve.loc[curve["stations"] == k_star, "sites"].iloc[0]

    # 2. Erlang-C staffing by hour
    lam = calls_per_day * HOURLY_PROFILE
    staffing = pd.DataFrame({"hour": range(24), "calls_per_h": lam,
                             "ambulances_needed": [ambulances_needed(l, JOB_MIN, 0.10) for l in lam]})
    staffing["p_wait"] = [erlang_c(l, JOB_MIN, c) for l, c in zip(lam, staffing["ambulances_needed"])]
    peak_need = int(staffing["ambulances_needed"].max())

    # 3. Simulation scenarios (k_star stations, varying fleet)
    sims = []
    for n in sorted({k_star, k_star + 1, k_star + 2, k_star + 4, k_star + 6, peak_need, peak_need + 2} - set(range(k_star))):
        r = simulate(city, sites, n, calls_per_day)
        sims.append({"ambulances": n, "pct_within_10": r.pct_within(TARGET_MIN), "p90_min": r.p90(),
                     "median_min": float(np.median(r.response_min)), "pct_waited": float(r.waited.mean()),
                     "utilisation": r.utilisation})
    sims = pd.DataFrame(sims)
    ok = sims[sims["pct_within_10"] >= COVERAGE_GOAL]
    n_star = int(ok["ambulances"].iloc[0]) if len(ok) else None
    # what if we keep fewer stations? (shows the geography limit)
    alt_k = max(2, k_star - 3)
    alt_sites = curve.loc[curve["stations"] == alt_k, "sites"].iloc[0]
    alt_n = int(sims["ambulances"].max())
    alt = simulate(city, alt_sites, alt_n, calls_per_day)

    # Charts
    fig, ax = plt.subplots(figsize=(6, 5.4))
    im = ax.imshow(w.reshape(city.size_km, city.size_km), origin="lower", extent=(0, city.size_km, 0, city.size_km), cmap="Reds")
    ax.scatter(city.site_x[sites], city.site_y[sites], marker="^", s=120, c="#2c3e50", edgecolors="white", label=f"{k_star} chosen stations")
    ax.scatter(city.site_x, city.site_y, marker=".", s=10, c="#7f8c8d", label="candidate sites")
    ax.set_title("Call demand by zone and optimal stations (peak)")
    ax.set_xlabel("km")
    ax.set_ylabel("km")
    ax.legend(loc="upper right", fontsize=8)
    fig.colorbar(im, ax=ax, label="share of calls")
    fig.tight_layout()
    fig.savefig(fig_dir / "demand_and_stations.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(curve["stations"], curve["peak_coverage"] * 100, marker="o", label="Peak traffic (MILP optimum)")
    ax.plot(curve["stations"], curve["peak_greedy"] * 100, ls=":", label="Peak traffic (greedy)")
    ax.plot(curve["stations"], curve["offpeak_coverage"] * 100, marker="s", label="Off-peak (MILP optimum)")
    ax.axhline(COVERAGE_GOAL * 100, ls="--", color="#7f8c8d")
    ax.set_xlabel("Number of stations")
    ax.set_ylabel("% of demand reachable in 10 min")
    ax.set_title("How many stations does a 10-minute promise need?")
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "coverage_curve.png", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(sims["ambulances"], sims["pct_within_10"] * 100, marker="o", label="% calls reached in 10 min")
    ax.plot(sims["ambulances"], sims["utilisation"] * 100, marker="s", label="Fleet utilisation %")
    ax.axhline(COVERAGE_GOAL * 100, ls="--", color="#7f8c8d")
    ax.set_xlabel(f"Ambulances (with {k_star} stations)")
    ax.set_ylabel("%")
    ax.set_title("Simulated service level vs fleet size")
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "fleet_tradeoff.png", dpi=130)
    plt.close(fig)

    curve.drop(columns="sites").round(4).to_csv(out_dir / "coverage_curve.csv", index=False)
    staffing.round(3).to_csv(out_dir / "staffing_by_hour.csv", index=False)
    sims.round(4).to_csv(out_dir / "simulation_scenarios.csv", index=False)

    pct = lambda v: f"{v * 100:.1f}%"  # noqa: E731
    lines = [
        "# Ambulance network plan (synthetic city)",
        "",
        f"> Generated by `python run_analysis.py`. Synthetic 10 × 10 km service area, {calls_per_day:.0f} calls/day, 10-minute response target.",
        "",
        "## 1. Stations (Maximal Covering Location Problem, MILP)",
        f"- **{k_star} stations** are the minimum that put ≥{pct(COVERAGE_GOAL)} of demand within 10 minutes at *peak* speed "
        f"({pct(curve.loc[curve.stations == k_star, 'peak_coverage'].iloc[0])}). Off-peak, the same number covers "
        f"{pct(curve.loc[curve.stations == k_star, 'offpeak_coverage'].iloc[0])}.",
        f"- 1 station covers {pct(curve.peak_coverage.iloc[0])} at peak; 5 stations {pct(curve.peak_coverage.iloc[4])}. Coverage rises fast and then flattens.",
        f"- The greedy heuristic is within {(curve.peak_coverage - curve.peak_greedy).max() * 100:.1f} points of the MILP optimum at every k.",
        "",
        "## 2. Fleet size (Erlang-C, P(all busy) ≤ 10%)",
        f"- Peak hour: {lam.max():.1f} calls/h × {JOB_MIN:.0f}-min job cycle → **{peak_need} ambulances** on shift; overnight trough needs "
        f"{int(staffing.ambulances_needed.min())}.",
        "",
        "## 3. Dispatch simulation (14 days, nearest-free-ambulance)",
        "| Ambulances | % within 10 min | Median (min) | P90 (min) | % calls waited | Utilisation |",
        "|---|---|---|---|---|---|",
        *[f"| {r.ambulances} | {pct(r.pct_within_10)} | {r.median_min:.1f} | {r.p90_min:.1f} | {pct(r.pct_waited)} | {pct(r.utilisation)} |" for r in sims.itertuples()],
        "",
        (f"- **Recommendation:** {k_star} stations and **{n_star} ambulances** is the smallest tested fleet that reaches ≥90% of calls in 10 minutes."
         if n_star else "- No tested fleet reached 90% in 10 minutes; add stations before adding vehicles."),
        f"- Geography beats fleet size: with only {alt_k} stations and {alt_n} ambulances, the service level is "
        f"{pct(alt.pct_within(TARGET_MIN))}. Extra vehicles can't fix stations that are too far away.",
        "",
        "Charts: `reports/figures/`. Tables: `reports/*.csv`.",
    ]
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n")
    return {"curve": curve, "k_star": k_star, "staffing": staffing, "sims": sims, "n_star": n_star, "alt": alt}
