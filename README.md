# Race pace from real F1 timing data

[![checks](https://github.com/mohamed-oda245/f1-race-pace/actions/workflows/checks.yml/badge.svg)](https://github.com/mohamed-oda245/f1-race-pace/actions/workflows/checks.yml)

One script, one figure, one number set, all from the official timing feed rather than fixtures.

**Event:** 2022 British Grand Prix, race, 3 July 2022. Chosen because FastF1 loads seasons up to 2022 without an F1 account; 2023 and later now demand a login, and no account is created for this work.

![Clean-lap pace per driver](pace.png)

That figure is `pace.png` from the committed run, not a mock-up.

## What it does

1. Loads the session through FastF1 (MIT) and keeps every logged lap.
2. Drops the laps that would poison a pace comparison: pit in and pit out laps, and every lap run under a safety car or virtual safety car.
3. Drops outliers per driver, keeping laps within 107% of that driver's own median.
4. Reports clean-lap pace per driver: median, best, 10th-to-90th percentile spread, and gap to the fastest median.
5. Fits lap time against tyre age on the first half of every stint and tests that fit on the second half, so the reported error is a held-out error and not a description of the same points.

## The numbers this run produced

| | |
|---|---|
| laps logged | 815 |
| clean laps used | 639 |
| laps dropped | 176 |
| fastest median | HAM, 92.653 s |
| spread across the top 12 | 2.48% |
| stint fits | 41 |
| median slope | -0.0917 s/lap |
| median held-out error | 0.816 s |

## What it does not do, and one trap it avoids

- The slope is **not** degradation. It mixes two effects the script does not separate: fuel burning off makes the car faster every lap, tyre wear makes it slower. A negative slope means the fuel effect dominated over that stint. Labelling it "tyre degradation" is the standard mistake in F1 analysis posts, and it is why the axis is labelled as a slope.
- No fuel correction, no track-evolution model, no traffic or dirty-air adjustment. Those are the next three things a real analysis needs.
- No telemetry: this is lap-time data only, no speed traces or throttle.
- Safety car detection depends on FastF1's track-status field, which was complete for 2022. In seasons where it is missing, the filter silently keeps those laps.
- One race. Nothing here generalises to a season until it is run across one.

## Run it, no hosted demo

There is no hosted page for this one. It is a script that writes a figure and a summary, so the way to see it is to run it.

```sh
python3 -m pip install --user fastf1 matplotlib pandas
python3 analyze.py     # writes pace.png and summary.json
```

Data is cached under /tmp/ff1cache; the first run downloads the session, later runs are offline.

The numbers in the table above are checked on every push: `tests/test_summary.py` (27 checks) compares the README against the committed `summary.json` and fails if a re-run left the README quoting an older race. It does not re-run the analysis, because that downloads a session and does not belong in CI.

## Licence

MIT, Copyright (c) 2026 Mohamed Ouda. See `LICENSE`. That covers the code here, not the timing data.

FastF1 is MIT. The timing data itself comes from Formula 1's official feed and is subject to their terms; this is analysis for study, not redistribution of the feed.
