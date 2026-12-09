# The fastest F1 speeds of 2026 — sources & method

**Data:** OpenF1 (https://openf1.org), CC BY-NC-SA 4.0 — non-commercial; credit "Data: OpenF1 (CC BY-NC-SA 4.0)" shown in the outro.
Cross-check of driver/team entries: Jolpica (Ergast-compatible) results, e.g. Mexico City GP round 19 (Haas: #50 HIR, #87 BEA).

## Method (scripts: shorts/speeds/2026/method/fetch.py + analyse.py; data in gitignored shorts/data/speed26)
- Every 2026 championship session (FP, sprint quali, sprint, quali, race); pre-season testing excluded.
  Bahrain and Saudi Arabia have no data (races cancelled). China FP1 has no car telemetry → speed traps only.
- Sources per session: lap speed traps (`st_speed`), intermediate traps (`i1_speed`, `i2_speed`) and car telemetry (`car_data.speed`, ~3.7 Hz).
- Telemetry spikes/freezes are rejected: a sample counts only if a neighbour within 0.7 s is within 4 km/h,
  there is no flat run of ≥4 identical samples within ±8 samples (frozen feed), and ≥6 samples exist within ±1.6 s.
  (This rejected a frozen 357 km/h stair-step for SAI in Budapest.)
- Per driver: the single highest validated value of the season. Ties share a rank ("=3").

## Top 10 (one entry per driver)
| # | Driver | Team | km/h | Where | Source |
|---|---|---|---|---|---|
| 1 | ANT | Mercedes | 363 | Las Vegas, race | car telemetry |
| 2 | HAD | Red Bull | 362 | Mexico City, race | car telemetry |
| =3 | GAS | Alpine | 361 | Mexico City, race | car telemetry |
| =3 | LAW | Racing Bulls | 361 | Mexico City, race | car telemetry |
| =3 | HIR | Haas | 361 | Mexico City, race (lap 65) | speed trap |
| 6 | BOR | Audi | 359 | Barcelona, race | car telemetry |
| =7 | OCO | Haas | 358 | Barcelona, race | car telemetry |
| =7 | HUL | Audi | 358 | Mexico City, race | speed trap |
| =9 | LIN | Racing Bulls | 356 | Lusail, race (lap 3) | speed trap |
| =9 | BEA | Haas | 356 | Mexico City, race | speed trap |
| =9 | LEC | Ferrari | 356 | Las Vegas, race | car telemetry |

## Plausibility checks
- Top telemetry values checked as smooth acceleration profiles (no single-sample spike), e.g.
  ANT Las Vegas …→363; HAD Mexico 355→362→brake; BOR Barcelona 350→359→brake.
- Press: Formula Dream lists 358 km/h (OCO, Barcelona race) as the fastest 2026 *speed-trap* reading —
  matches our OCO value. FIA race max-speed sheets report Mexico values above 350 (e.g. HAM 352.4).
- Telemetry max can exceed the official FIA trap, because the trap is one fixed point and the telemetry covers the whole straight.
  Values are integer km/h as published by OpenF1.
