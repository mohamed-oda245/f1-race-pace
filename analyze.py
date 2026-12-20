#!/usr/bin/env python3
"""Race pace analysis from real Formula 1 timing data.

Data: FastF1, which reads the official timing feed. Seasons up to 2022 load without
an F1 account; 2023 and later require one, so this script pins itself to 2022.

What it produces:
  1. clean-lap pace per driver, with in/out laps, safety-car laps and outliers removed
  2. a stint-by-stint degradation fit per driver and compound, on a held-out second half
     of each stint, so the number is a test and not a description
  3. one figure and one markdown summary
"""
import sys, warnings, json
from datetime import timedelta
import numpy as np
import pandas as pd
import fastf1
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

YEAR, EVENT, SESSION = 2022, "British Grand Prix", "R"
CACHE = "/tmp/ff1cache"
OUT = "/downloads/projects/fastf1-pace"


def load():
    fastf1.Cache.enable_cache(CACHE)
    s = fastf1.get_session(YEAR, EVENT, SESSION)
    s.load(telemetry=False, weather=False, messages=False)
    return s


def clean_laps(session):
    laps = session.laps.copy()
    laps["LapSeconds"] = laps["LapTime"].dt.total_seconds()
    # drop in/out laps, pit laps and laps under safety car or VSC
    keep = (
        laps["PitInTime"].isna() & laps["PitOutTime"].isna()
        & laps["TrackStatus"].astype(str).isin(["1"])
        & laps["LapSeconds"].notna()
    )
    clean = laps[keep].copy()
    # outlier filter: within 107% of the driver's own median
    med = clean.groupby("Driver")["LapSeconds"].transform("median")
    clean = clean[clean["LapSeconds"] <= med * 1.07]
    return laps, clean


def pace_table(clean):
    g = clean.groupby("Driver")["LapSeconds"]
    t = pd.DataFrame({
        "laps": g.count(),
        "median": g.median(),
        "best": g.min(),
        "spread": g.quantile(0.9) - g.quantile(0.1),
    }).sort_values("median")
    t["gap_to_fastest_pct"] = (t["median"] / t["median"].min() - 1) * 100
    return t


def degradation(clean, min_laps=5):
    """Fit lap time against tyre age on the first half of each stint, test on the second."""
    rows = []
    for (drv, stint), st in clean.groupby(["Driver", "Stint"]):
        st = st.sort_values("LapNumber")
        if len(st) < min_laps:
            continue
        x = st["TyreLife"].astype(float).values
        y = st["LapSeconds"].values
        cut = len(st) // 2
        if cut < 2:
            continue
        # linear fit on the first half, evaluated on the second
        a, b = np.polyfit(x[:cut], y[:cut], 1)
        pred = a * x[cut:] + b
        mae = float(np.mean(np.abs(pred - y[cut:])))
        rows.append({
            "driver": drv, "stint": int(stint), "compound": str(st["Compound"].iloc[0]),
            "laps": len(st), "deg_s_per_lap": float(a), "test_mae_s": mae,
        })
    return pd.DataFrame(rows)


def figure(clean, pace, deg, path):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), dpi=140)
    order = pace.index.tolist()[:12]
    data = [clean.loc[clean["Driver"] == d, "LapSeconds"].values for d in order]
    ax1.boxplot(data, labels=order, showfliers=False)
    ax1.set_title(f"{YEAR} {EVENT}, {SESSION}: clean-lap pace (top 12)")
    ax1.set_ylabel("lap time (s)")
    ax1.set_xlabel("driver, ordered by median")
    ax1.grid(axis="y", alpha=0.3)

    if len(deg):
        d = deg[deg["laps"] >= 8].sort_values("deg_s_per_lap")
        colors = {"SOFT": "#d62728", "MEDIUM": "#ff7f0e", "HARD": "#1f77b4",
                  "INTERMEDIATE": "#2ca02c", "WET": "#17becf"}
        ax2.barh([f'{r.driver} s{r.stint} {r.compound[:3]}' for r in d.itertuples()],
                 d["deg_s_per_lap"], color=[colors.get(c, "#888") for c in d["compound"]])
        ax2.axvline(0, color="black", linewidth=0.8)
        ax2.set_title("fitted lap-time slope per stint, s/lap")
        ax2.set_xlabel("s per lap; negative = faster as the stint goes on (fuel burn), positive = tyre loss\nfirst half of stint fitted, second half tested")
        ax2.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    return path


def main():
    s = load()
    laps, clean = clean_laps(s)
    pace = pace_table(clean)
    deg = degradation(clean)
    fig_path = figure(clean, pace, deg, f"{OUT}/pace.png")

    summary = {
        "event": f"{YEAR} {EVENT} {SESSION}",
        "date": str(s.event["EventDate"].date()),
        "total_laps_logged": int(len(laps)),
        "clean_laps_used": int(len(clean)),
        "dropped_laps": int(len(laps) - len(clean)),
        "fastest_median": {"driver": pace.index[0], "median_s": round(float(pace["median"].iloc[0]), 3)},
        "slowest_of_top12_pct": round(float(pace["gap_to_fastest_pct"].iloc[min(11, len(pace)-1)]), 2),
        "top5": [{"driver": d, "median_s": round(float(r["median"]), 3),
                  "gap_pct": round(float(r["gap_to_fastest_pct"]), 3), "laps": int(r["laps"])}
                 for d, r in pace.head(5).iterrows()],
        "degradation_fits": int(len(deg)),
        "median_slope_s_per_lap": round(float(deg["deg_s_per_lap"].median()), 4) if len(deg) else None,
        "median_test_mae_s": round(float(deg["test_mae_s"].median()), 3) if len(deg) else None,
        "figure": fig_path,
    }
    with open(f"{OUT}/summary.json", "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
