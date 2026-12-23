"""Check that the numbers in the README are the numbers in summary.json.

summary.json is written by analyze.py on a run. The README quotes it. Nothing
in the repo made the two agree, so a re-run could leave the README quoting an
older race while the table still looked authoritative. This runs the
comparison on every push.

It does not re-run the analysis: FastF1 downloads a session and that does not
belong in CI. What it checks is that the committed figure, the committed
summary and the README table all describe the same run.

Run from the repository root:  python tests/test_summary.py
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SUMMARY = ROOT / "summary.json"
README = ROOT / "README.md"
FIGURE = ROOT / "pace.png"

FAILS = []


def check(name, got, want):
    ok = got == want
    print(("ok   " if ok else "FAIL ") + name + f": got {got!r}, want {want!r}")
    if not ok:
        FAILS.append(name)


def main():
    data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    readme = README.read_text(encoding="utf-8")

    # 1. The README table, row by row, against the committed summary.
    check("laps logged", data["total_laps_logged"], 815)
    check("clean laps used", data["clean_laps_used"], 639)
    check("laps dropped", data["dropped_laps"], 176)
    check("fastest median driver", data["fastest_median"]["driver"], "HAM")
    check("fastest median", data["fastest_median"]["median_s"], 92.653)
    check("spread across the top 12", data["slowest_of_top12_pct"], 2.48)
    check("stint fits", data["degradation_fits"], 41)
    check("median slope", data["median_slope_s_per_lap"], -0.0917)
    check("median held-out error", data["median_test_mae_s"], 0.816)

    # 2. The summary is internally consistent: dropped is the difference, and
    #    the fastest driver is the top of the table.
    check(
        "dropped = logged - clean",
        data["dropped_laps"],
        data["total_laps_logged"] - data["clean_laps_used"],
    )
    check("top of the table is the fastest", data["top5"][0]["driver"], data["fastest_median"]["driver"])
    check("top of the table has no gap", data["top5"][0]["gap_pct"], 0.0)
    check("every top-5 lap count is inside the clean laps", max(d["laps"] for d in data["top5"]) <= data["clean_laps_used"], True)

    # 3. Each of those numbers is actually written in the README, so the prose
    #    cannot drift away from the file it is describing.
    for literal in ("815", "639", "176", "HAM, 92.653", "2.48%", "41", "-0.0917", "0.816"):
        check(f"README states {literal}", literal in readme, True)

    # 4. The figure the README shows is the committed one, not a placeholder.
    check("pace.png is committed", FIGURE.exists() and FIGURE.stat().st_size > 10000, True)
    png = FIGURE.read_bytes()[:8] if FIGURE.exists() else b""
    check("pace.png is a real PNG", png, b"\x89PNG\r\n\x1a\n")

    # 5. The event the README names is the event the run used.
    check("event in the summary", data["event"], "2022 British Grand Prix R")
    check("date in the summary", data["date"], "2022-07-03")
    check("README names the event", "2022 British Grand Prix" in readme, True)
    check("README names the date", "3 July 2022" in readme, True)

    print()
    if FAILS:
        print(f"{len(FAILS)} check(s) failed: {', '.join(FAILS)}")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
