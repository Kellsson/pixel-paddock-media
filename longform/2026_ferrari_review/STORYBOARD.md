# Ferrari 2026 – season review (long-form storyboard)

Working title: **FERRARI 2026: THE TURBO GAMBLE** – "won the start, lost the race". 16:9, ~10–11 min, English.
Status: storyboard + 5 stills (4 Dec 2026). Final numbers after Abu Dhabi (6 Dec); data below is after round 22 (Qatar).

Stills: `storyboard/01_cold_open.png` … `05_fade.png`, contact sheet `storyboard/sheet.png`.
Render: `cd shorts/engine && python3 sb_ferrari26.py [1-5|all]` (scene kit: `scenes.py`, 320x180 canvas x6).

| # | Chapter | Time | Still | Short spin-off |
|---|---|---|---|---|
| 0 | Cold open – five lights | 0:00–0:30 | 01 | – |
| 1 | The gamble – small turbo for launches | 0:30–1:45 | (Maranello winter, todo) | "Ferrari's secret: a smaller turbo" |
| 2 | Rocket starts – lap-1 data | 1:45–3:15 | 02 | "Best starters in F1 2026" |
| 3 | The fade – "if every race ended after lap N" | 3:15–4:45 | 05 | "If F1 races were one lap long" |
| 4 | The edge closes (after Canada) | 4:45–5:45 | – | – |
| 5 | Barcelona & Silverstone – the two wins | 5:45–7:30 | 03 | Race replay: Hamilton's first Ferrari win |
| 6 | Same car, 4 hundredths – team-mates | 7:30–8:45 | 04 | "Leclerc vs Hamilton: 0.044 s" |
| 7 | 121 laps in front, no trophy | 8:45–9:45 | – | "121 laps led, no win" |
| 8 | Verdict + Abu Dhabi | 9:45–10:30 | – | – |

## Visual direction v2 (Marius, 4 Dec 2026): TOP VIEW only, GTA-2-like
Everything is shown from above on the real track (racing line from OpenF1 position data), colourful pixel world around it.
The v1 side-view stills (storyboard/) are superseded; their data and story beats stay.
- Engine: `shorts/engine/topview.py` (world, 1 art px = 1/3 m, x2 → 6 px/m, zoom 1.5) + `start_replay.py <race> still|video`.
- Biomes per venue: `park` (trees, lake – Melbourne), `parking` (stadium car parks with parked cars and palms – Miami). Track, kerbs, gravel, barriers, pit lane, grandstands are generated around the real line; landmarks not yet aligned (needs GeoJSON fit).
- Cars: car library, new view `top_s` (9x17) in `toolkit/cars`.
- Tower = official timing (OpenF1 /position), so it never contradicts the FIA order; car tags show names only. Every race config has CHECK points (replay order vs official timing).
- Prototype: `topview/miami26_start_replay.mp4` – Miami 2026 start, LEC P3 → P1 into T1 (official: P1 from 7.8 s), HAM P6 → P6 after lap 1. All 3 CHECKs OK.
- Australia 2026 not usable: Leclerc's location trace lags at the start and then jumps (340+ km/h) – rejected by QC (`analysis/qc.py`). China 2026 location data broken at the start too.
- Next starts for chapter 2: R9 Silverstone (LEC P2 → P1), R19 Mexico (LEC P3 → P1, HAM pole → P3), R20 Brazil (HAM P20 → P9 lap 1). QC first.
- Other chapters in top view: podium = parc fermé / main straight from above with crowd on the track; team-mates = both laps as quali ghost on one track; "if every race ended after lap N" = cars on a top-view points ladder; laps led = leader car with a trail coloured by lap.

## Data (own analysis, Jolpica, rounds 1–22, Grand Prix only)
- Lap 1 net places gained (grid vs position after lap 1; pit-lane start = last): Ferrari +34, McLaren −3, Red Bull −8, Mercedes −29. Rounds 1–6: Ferrari +20 (positive in every race), Mercedes −18. Rounds 7–22: Ferrari +14, of which +10 in Brazil (Hamilton from P20).
- Leader after lap 1: Mercedes 8x, Ferrari 5x (R1, R2, R4, R9, R19), McLaren 5x, Red Bull 3x.
- Season points if every race ended after lap N (top-10 scoring 25-18-…-1): lap 1 Mercedes 594 / Ferrari 570 (gap 24); lap 4 665 / 503 (gap 162); lap 15 670 / 504; actual GP points 644 / 470.
- Laps led: Mercedes 748, Red Bull 196, Ferrari 193 (LEC 151, HAM 42), McLaren 190. Ferrari led 121 laps in races it did not win (won R7 with 30 laps led, R9 with 42).
- Quali head-to-head: Leclerc 13–9 Hamilton; median gap in the same session 0.044 s (21 of 22 rounds with a shared session).
- Constructors after R22: Mercedes 709, Ferrari 531, Red Bull 456, McLaren 456 → Ferrari P2 certain.

## Sources (context, to be cited on screen)
- Smaller turbo / launch advantage: The Race (19.02.26, 19.05.26, 01.06.26), Motor Sport (27.03.26), Autosport, RacingNews365.
- Barcelona win (3-stop, first Ferrari win since Mexico 2024, 106th win): FIA press release 14.06.26, ESPN, Silverstone.co.uk.
- Silverstone VSC call cost a 1-2: PlanetF1 only → needs a second source before use.
- Mexico: Hamilton's first Ferrari pole, Leclerc penalty for lap-1 clash: formula1.com.
