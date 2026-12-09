# Ferrari 2026 – season review (long-form storyboard)

Working title: **FERRARI 2026: THE TURBO GAMBLE** (format: "Ferrari's season in numbers") – "won the start, lost the race". 16:9, ~10–11 min, English.
Status: **storyboard v3** (9 Dec 2026), final data after round 23 (Abu Dhabi, 6 Dec). No video yet.

Stills v3: `storyboard_v3/01_title.png` … `08_verdict.png`, contact sheet `storyboard_v3/sheet.png`.
Render: `python3 sb_v3.py [01 02 … | all]` (needs `analysis/data_v3.json` from `analysis/an5.py`; still 03 also needs the local OpenF1 Silverstone data).

## v3 direction: charts carry the story
Charts work on the channel (Mexico points chart: 1.1k views), so every chapter gets one hero chart in a fixed brand chart style;
top view is used for the race moments (starts, wins).

Chart style (all stills 1920x1080):
- Paper background with speckle, Ink text, pixel fonts (PS2P for numbers and titles, Silkscreen for labels).
- Chapter tab top left in the chapter's sector colour, title = what the chart shows, subtitle = exact definition, source line bottom left.
- Only Ferrari and the comparison team are coloured (Ferrari red, Mercedes teal); everything else is muted grey.
- Team-mate charts: Leclerc = Ferrari red, Hamilton = yellow.
- One or two **callout boxes with a pixel arrow** per chart carry the takeaway (neon frame, big number on top). The arrow points at the exact data point.
- Values sit next to the bars, never in a legend.
- In the video (Marius, 9 Dec): everything builds up step by step – axes, then bars grow / lines draw left to right, values tick up, callout box and arrow come last.
- Text is always centred in its box (callouts, tags, tabs) – the v3 stills still have left-aligned callout text, fix before the video.

| # | Chapter | Time | Still | Visual | Short spin-off |
|---|---|---|---|---|---|
| 0 | Cold open / title | 0:00–0:30 | 01 | Title card, both Ferraris | – |
| 1 | The gamble – small turbo for launches | 0:30–1:45 | – (todo) | Top view: Maranello / launch comparison | "Ferrari's secret: a smaller turbo" |
| 2 | Rocket starts | 1:45–3:15 | 02, 03 | Chart: lap-1 places by team; top view: Silverstone start | "Best starters in F1 2026" |
| 3 | The fade | 3:15–4:45 | 04 | Chart: "if every race ended after lap N" | "If F1 races were 4 laps long" |
| 4 | The edge closes | 4:45–5:45 | – | Chart: Ferrari lap-1 gains per round (R1–7 vs R8–23) | – |
| 5 | Two wins | 5:45–7:30 | 05 | Chart: results strip + top view of both wins | Race replay: Hamilton's first Ferrari win |
| 6 | Same car | 7:30–8:45 | 06 | Chart: quali gap per round | "Leclerc vs Hamilton: 0.025 s" |
| 7 | In front, no trophy | 8:45–9:45 | 07 | Chart: laps led, 122 hatched | "122 laps led, no win" |
| 8 | Verdict | 9:45–10:30 | 08 | Chart: constructors' final | – |

## Decisions (Marius, 9 Dec)
- One hero chart per chapter; a top-view car animation only where it adds something – not for every chart.
- Top-view scenes kept: race starts (Silverstone, Mexico, Brazil HAM P20 → P9), the two wins, **laps-led trail** (leading car paints a red trail for every Ferrari lap in front, counter runs to 194, the 122 without a win turn hatched).
- Dropped: "lost by lap 4" replay on track, quali ghost lap (too long), calendar grid of 23 track outlines (the season points chart does that job).
- Transitions: a car drives across the screen and pulls the next chart in.
- Quali head-to-head builds up round by round: bars appear one by one, the 13–10 counter ticks up with them; small pixel flags of the race countries under each round (no logos, just flags; `shorts/engine/flags.py`).
- Each chapter opens with its big number (+34, 4, 0.025 s, 122, 2, −191) counting up.

## Scenes
- **09 Season points (chapter 1)** – cumulative constructors' points per round, Mercedes vs Ferrari coloured, Red Bull / McLaren muted, flags along the x axis, the two wins ringed. Callouts "2 wins" and "−191". Overlaps with 08 – the verdict can be this chart frozen at R23 instead of a separate bar chart.
- **01 Title** – "FERRARI 2026 / THE TURBO GAMBLE", LEC + HAM top-view sprites, "Won the start. Lost the race."
- **02 Lap 1: net places gained** – all 11 teams, diverging bars from zero. Callouts: Ferrari +34 (best of the top 4, gained places in each of the first 7 races); Mercedes −29.
- **03 Silverstone start (top view)** – 12 s after the start, official order (OpenF1 /position): LEC P1 (from grid P2), HAM P2, ANT, RUS … Callout "LEC P2 > P1". Brake boards and corner tag in the Silverstone world.
- **04 If every race ended after lap N** – Mercedes vs Ferrari, lap 1–25 plus the real result ("flag"). Gap 49 after lap 1, 187 after lap 4 = exactly the real gap at the flag (671 vs 484). Callout "LOST BY LAP 4".
- **05 Results** – finishing position per round for LEC and HAM, DNF row. Callouts on the two wins: Barcelona (R7, Hamilton) and Silverstone (R9, Leclerc).
- **06 Quali gap** – Hamilton minus Leclerc per round (deepest shared session), bars clipped at ±0.5 s (Brazil Q2 +1.92 labelled). Callouts: head-to-head 13–10, median 0.025 s (line).
- **07 Laps led** – Mercedes 766, McLaren 227, Red Bull 198, Ferrari 194; Ferrari bar split: 72 laps in the two wins, 122 hatched = led in races Ferrari did not win.
- **08 Constructors' final** – Mercedes 736 (13 wins), Ferrari 545 (2), Red Bull 485 (5), McLaren 484 (3) … Callout "P2, −191".

## Chart ideas still open (for the next round)
- Chapter 4: Ferrari lap-1 gain per round as a strip (R1–7 all positive, then mostly 0).
- Lap-by-lap "points if the race ended here" as an animated race (bars race up, freeze at lap 4).
- Laps led per round as a calendar heatmap (Ferrari laps led: R1 26, R2 1, R4 11, R7 30, R9 42, R10 13, R12 9, R14 32, R19 27, R22 2, R23 1).

## Data (own analysis, Jolpica, all 23 Grands Prix, Grand Prix only unless noted)
- Lap 1 net places gained (grid vs position after lap 1; pit-lane start = last): Williams +68, Aston Martin +42, Ferrari +34, Cadillac +32, Haas +27, Alpine +26, Racing Bulls +12, McLaren −3, Red Bull −8, Mercedes −29, Audi −48. Ferrari positive in each of rounds 1–7.
- Points if every race ended after lap N (25-18-15-12-10-8-6-4-2-1): lap 1 Mercedes 631 / Ferrari 582 (gap 49); lap 4 702 / 515 (187); lap 10 721 / 513 (208); real GP points 671 / 484 (187).
- Laps led: Mercedes 766, McLaren 227, Red Bull 198, Ferrari 194 (LEC 151, HAM 43). Ferrari led 122 laps in races it did not win (won R7 Barcelona, HAM, and R9 Silverstone, LEC).
- Quali head-to-head: Leclerc 13–10 Hamilton; median gap Hamilton − Leclerc in the deepest shared session 0.0255 s (22 of 23 rounds).
- Constructors after R23 (incl. sprints): Mercedes 736, Ferrari 545, Red Bull 485, McLaren 484.

## Visual direction v2 (4 Dec 2026), still valid for top-view scenes
- Engine: `shorts/engine/topview.py` + tile world (`tileworld.py`), track database in `tracks/` (Silverstone, Miami done).
- Tower / tags = official timing (OpenF1 /position), so it never contradicts the FIA order.
- Australia and China 2026 location data are broken at the start (QC rejects them). Usable starts: R9 Silverstone (LEC P2 → P1), R19 Mexico (LEC P3 → P1), R20 Brazil (HAM P20 → P9 after lap 1).
- The v1 side-view stills (`storyboard/`) are superseded.

## Sources (context, to be cited on screen)
- Smaller turbo / launch advantage: The Race (19.02.26, 19.05.26, 01.06.26), Motor Sport (27.03.26), Autosport, RacingNews365.
- Barcelona win (3-stop, first Ferrari win since Mexico 2024): FIA press release 14.06.26, ESPN, Silverstone.co.uk.
- Silverstone VSC call cost a 1-2: PlanetF1 only → needs a second source before use.
- Mexico: Hamilton's first Ferrari pole, Leclerc penalty for lap-1 clash: formula1.com.
- Data: Jolpica (FIA timing), OpenF1 (CC BY-NC-SA, local only), map © OpenStreetMap contributors.
