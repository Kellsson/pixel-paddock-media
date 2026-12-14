# Ferrari 2026 – season in numbers (long-form storyboard v3)

Working title: **FERRARI 2026: THE TURBO GAMBLE** – "won the start, lost the race". Format: Ferrari's season in numbers. 16:9, ~10 min, English.
Status: storyboard v3 (9 Dec 2026), final data after round 23 (Abu Dhabi, 6 Dec).
Video: chapter 0 = title card only (Marius, 11 Dec: no cold open; no tagline, "A SEASON REVIEW IN DATA" big) – `video/ch00_cold_open.py title <out>` → `video/out/ch00_title_card.mp4` (7 s, builds up from the empty page). The Silverstone cold-open render (mode `video`) stays in the script as an option.
Video: chapter 1 done (11 Dec, v2) – `video/ch01_season.py video <out>` → `video/out/ch01_season.mp4` (35.2 s, timings to be stretched to the voice-over): Ferrari wipe from the title, hook "23" counts up with one flag per race, then the points chart builds (tab, title, axes, lines round by round at 0.5 s/round with flags popping in, live values at the line heads). All 11 teams drawn (Mercedes teal, Ferrari red, the rest grey; labels for the top 4 + "7 other teams"). The lines pause 3.4 s at each Ferrari win with a callout naming the winner (R7 Barcelona: Lewis Hamilton, R9 British GP: Charles Leclerc – Jolpica results; the winner stays as a small tag under the ring). At the end the labels get their positions, Ferrari's "P2" is framed + callout "P2 / constructors' / +60 on Red Bull", then the bracket and "-191 behind Mercedes". Whole season shown (Marius 11 Dec) → chapter 9 needs its own verdict visual. Title page shared via `video/ch00_title.py`.
Video: chapter 2 done (v3, 14 Dec) – `video/ch02_gamble.py video <out>` → `video/out/ch02_gamble.mp4` (66 s): wipe from ch1, opener "A SMALLER TURBO", three explainer cards with spinning pixel turbos (sources on screen, no hp figures), Silverstone start in real time −3 … 6 s, then the speed chart cuts in (equal for 2.6 s, LEC +28 km/h on ANT at 4.3 s, 200 km/h 0.4 s earlier), then back to the start 6 … 24 s: the payoff, "FERRARI 1-2 – 11 seconds in – official timing". Top-3 timing tower. Smooth start: `start_replay` option `smooth` = official grid slots (8 m, staggered ±2.2 m) + distance from the integrated telemetry speed of all cars (`car_data_start70.json`, local) pulled onto the smoothed real location; lateral blends from slot to real line; name tags glide.
Video: chapter 3 done (v2, 14 Dec) – `video/ch03_rocket.py video <out>` (parts a/b/c in separate processes + mix) → `video/out/ch03_rocket.mp4` (99 s): wipe from ch2, hook "+34", chart lap-1 net places per team (bars 0.3 s each, chart 9.5 s – was too long), callouts Ferrari +34 / Mercedes −29; race title card "MEXICO – RACE START" (flag, round, grid), Mexico start −3 … 22.5 s, ends after turn 2 (point made): "FERRARI 1-2 – LEC P3 > P2 past Russell, HAM holds P1 – 13 s – official timing" (box top centre, cars run down the frame); card "BRAZIL – RACE START", Brazil start −3 … 47 s, camera on Hamilton, every single place counted (19, 18, 17 …): the official timing only updates at timing lines (20→16, →13, →12, →11, →10, →9), inside each interval the reported places are put at the moments Hamilton passes a car in the replay; "HAM P20 > P9 – 11 places in 43 seconds". Ch2 also got a race card "GREAT BRITAIN – RACE START" (69.5 s). Replay fix: cars jumped when crossing the data line (data line vs drawn track length, e.g. 4216 vs 4258 m at Interlagos) – mismatch now spread over the lap; pit-lane starters smoothed too; no jump frames, max 338 km/h, checkpoints OK.

Stills: `storyboard_v3/*.png`, contact sheet in video order `storyboard_v3/sheet.png`.
Render: `python3 sb_v3.py [01 02 … | all]` (needs `analysis/data_v3.json` from `analysis/an5.py`; still 03 also needs the local OpenF1 Silverstone data).

## Rules
- Marius' feedback is kept in project memory (areas/pixel-paddock) – read it before every new chapter.
- Each chapter: big number counts up → one hero chart → a top-view car scene only where it adds something.
- Charts build up step by step: axes, then bars grow / lines draw left to right, values tick up, callout box + arrow last.
- Text always centred in its box (callouts, tags, tabs) – the v3 stills still have left-aligned callout text, fix before the video.
- Chart style: paper background, Ink text, pixel fonts; only Ferrari (red) and Mercedes (teal) coloured, rest muted; team-mates LEC red / HAM yellow; 1–2 callout boxes with a pixel arrow on the exact data point; values next to the marks, no legends; small pixel flags of the race countries where rounds are on an axis (`shorts/engine/flags.py`, no logos).
- Transitions: a car drives across the screen and pulls the next chart in.
- Top view: tower/tags = official timing (OpenF1 /position); QC the location data of every race before use.

## Chapters

| # | Chapter | Time | Hook number | Chart (still) | Top-view scene | Track |
|---|---|---|---|---|---|---|
| 0 | Title | 0:00–0:07 | – | Title card (01) | – (cold open dropped, Marius 11 Dec) | – |
| 1 | The season | 0:07–1:00 | 23 races | Constructors' points round by round, all 11 teams, pauses at the 2 wins (winner named), P2 highlighted, −191 (09) ✅ | – | – |
| 2 | The gamble: small turbo | 1:00–2:10 | +28 km/h | Speed after lights out, LEC/HAM vs ANT/RUS (car telemetry) ✅ | Silverstone launch in real time, chart cuts in after 6 s, then on to the Ferrari 1-2 ✅ | Silverstone ✅ |
| 3 | Rocket starts | 2:10–3:50 | +34 | Lap 1 net places by team (02) ✅ | Race cards; Mexico start to after T2, Ferrari 1-2; Brazil HAM P20 → P9 in 43 s, every place counted ✅ | Mexico ✅, Interlagos ✅ |
| 4 | The fade | 4:00–5:15 | 4 laps | "If every race ended after lap N", freezes at lap 4 (04) | – | – |
| 5 | The edge closes | 5:15–6:00 | 7 races | Ferrari lap-1 gain per round with flags (todo) | – | – |
| 6 | Two wins | 6:00–7:30 | 2 | Results per round, both wins marked (05) | Barcelona: HAM win, 3 stops in the pit lane; Silverstone: LEC at the line, gap frozen | Barcelona ❌, Silverstone ✅ |
| 7 | Same car | 7:30–8:30 | 0.025 s | Quali gap per round, builds up race by race, 13–10 counter, flags (06) | – | – |
| 8 | In front, no trophy | 8:30–9:30 | 122 | Laps led, 122 hatched (07) | Laps-led trail: leader paints a red trail per Ferrari lap in front, counter to 194 | Mexico ❌ (27 laps led, no win) |
| 9 | Verdict | 9:30–10:15 | −191 | todo: own visual (the full points chart is already in chapter 1) | – | – |

Dropped (Marius, 9 Dec): "lost by lap 4" on track, quali ghost lap, calendar of 23 track outlines, separate constructors' bar chart (08 – replaced by 09 frozen).

## Tracks
- Done: **Silverstone**, Miami (Miami not needed for this video).
- To build (OSM pipeline + tile world): **Mexico City** (start + laps-led trail), **Interlagos** (HAM P20 → P9), **Barcelona** (HAM win, pit stops).
- Before building: QC the OpenF1 location data of R7 Barcelona, R19 Mexico, R20 Brazil at the start (Australia and China failed).
- Optional alternative for the trail: Madrid (R14, Ferrari led 32 laps, no win).

## Scenes (stills)
- **01 Title** – "FERRARI 2026 / THE TURBO GAMBLE", LEC + HAM sprites, "Won the start. Lost the race."
- **03 Silverstone start** – 12 s after the start, official order: LEC P1 (grid P2), HAM P2, ANT, RUS …; callout "LEC P2 > P1".
- **09 Season points** – cumulative constructors' points per round (GP + sprints), Mercedes vs Ferrari, Red Bull / McLaren muted, flags on the x axis, wins ringed; callouts "2 wins", "−191".
- **02 Lap 1 places** – all 11 teams from zero; callouts Ferrari +34 (best of the top 4, gained in each of the first 7 races), Mercedes −29.
- **04 If every race ended after lap N** – gap 49 after lap 1, 187 after lap 4 = exactly the real gap at the flag (671 vs 484); callout "LOST BY LAP 4".
- **05 Results** – finishing position per round LEC / HAM, DNF row; callouts on Barcelona (R7, HAM) and Silverstone (R9, LEC).
- **06 Quali gap** – HAM minus LEC per round (deepest shared session), clipped at ±0.5 s (Brazil Q2 +1.92 labelled), flags (Qatar dimmed, no shared session); callouts 13–10 and median 0.025 s.
- **07 Laps led** – Mercedes 766, McLaren 227, Red Bull 198, Ferrari 194; 72 in the two wins, 122 hatched.

## Data – chapter 2 (OpenF1 car_data, British GP 2026, ~4 Hz)
- LEC and ANT identical up to 2.6 s (72 km/h); LEC 158 / ANT 134 at 4.4 s; biggest gap +28 km/h at 4.28 s (153 vs 125); 200 km/h: LEC 5.44 s, ANT 5.87 s; HAM vs RUS same pattern. Ferrari in 2nd gear at 3.08 s, Mercedes at 3.64 s.

## Data (own analysis, Jolpica, all 23 Grands Prix, Grand Prix only unless noted)
- Lap 1 net places gained (grid vs position after lap 1; pit-lane start = last): Williams +68, Aston Martin +42, Ferrari +34, Cadillac +32, Haas +27, Alpine +26, Racing Bulls +12, McLaren −3, Red Bull −8, Mercedes −29, Audi −48. Ferrari positive in each of rounds 1–7.
- Points if every race ended after lap N (25-18-15-12-10-8-6-4-2-1): lap 1 Mercedes 631 / Ferrari 582 (gap 49); lap 4 702 / 515 (187); lap 10 721 / 513 (208); real GP points 671 / 484 (187).
- Laps led: Mercedes 766, McLaren 227, Red Bull 198, Ferrari 194 (LEC 151, HAM 43). Ferrari led 122 laps in races it did not win. Per round: R1 26, R2 1, R4 11, R7 30, R9 42, R10 13, R12 9, R14 32, R19 27, R22 2, R23 1.
- Quali head-to-head: Leclerc 13–10 Hamilton; median gap HAM − LEC in the deepest shared session 0.0255 s (22 of 23 rounds).
- Constructors after R23 (incl. sprints): Mercedes 736 (13 wins), Ferrari 545 (2), Red Bull 485 (5), McLaren 484 (3).
- Starts used: R9 Silverstone LEC P2 → P1, R19 Mexico LEC P3 → P1 (HAM pole → P3), R20 Brazil HAM P20 → P9 after lap 1.

## Open chart ideas
- Chapter 5: Ferrari lap-1 gain per round as a strip with flags (R1–7 all positive, then mostly 0).
- Laps led per round as a heatmap.

## Sources (context, to be cited on screen)
- Smaller turbo / launch advantage: The Race (19.02.26, 19.05.26, 01.06.26), Motor Sport (27.03.26), Autosport, RacingNews365.
- Barcelona win (3-stop, first Ferrari win since Mexico 2024): FIA press release 14.06.26, ESPN, Silverstone.co.uk.
- Silverstone VSC call cost a 1-2: PlanetF1 only → needs a second source before use.
- Mexico: Hamilton's first Ferrari pole, Leclerc penalty for lap-1 clash: formula1.com.
- Data: Jolpica (FIA timing), OpenF1 (CC BY-NC-SA, local only), map © OpenStreetMap contributors.
