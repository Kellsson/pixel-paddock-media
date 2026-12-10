# Track database

One folder per circuit, used by the top-view engine (`shorts/engine/topview.py`) so every video draws the same, real track.
All coordinates are metres in the **OpenF1 frame** (location x/y × 0.1), north up, so position data drops straight onto the map.

```
tracks/
  index.json                 list of tracks + status
  <id>/track.json            meta: name, type (permanent/temporary/street), barrier style, run-off colour, landmarks, OpenF1 sessions, sources
  <id>/centreline.csv        s_m, x_m, y_m – MASTER track centre from OpenStreetMap (raceway ways), aligned to the imagery, cleaned:
                             straights exactly straight, bends smooth (tools/osm_master.py, tools/master_clean.py)
  <id>/centreline_imagesnap.csv  previous image-snapped line (only used to align OSM)
  <id>/osm/                  OSM export + transform (lat/lon -> OpenF1 frame)
  <id>/dataline.csv          s_m, x_m, y_m – OpenF1 racing line, same s steps; cars are projected onto it (s, lateral) and drawn on the centre line
  <id>/landcover.npz         1 m class grid (asphalt, concrete, grass, trees, water, roof, run-off, soil) + origin (x0, y1)
  <id>/landcover_preview.png quick look at the classes (intermediate step only – never drawn directly)
  <id>/objects_osm.json      SURROUNDINGS (what gets drawn now): OSM roads (lanes, markings, bridges with shadows), parking lots with their
                             mapped aisles + bays + grass medians, buildings/houses with roofs, bleachers, pitches, grass, canal, trees, tree rows,
                             hedges, footways (tools/osm_objects.py). Gaps OSM does not map (car parks, paved plazas) come from NAIP (naip_lots/naip_plazas),
                             only where no OSM object exists. Stadium: square from the OSM footprint.
  <id>/objects.json          NAIP-derived objects (used for the NAIP gap-fill and the bowl size) (what gets drawn): parking lots (+ row angle), plazas, lawns, water, groves, single trees,
                             buildings, stadium (outer + bowl), painted run-off – clean polygons in OpenF1 metres
  <id>/georef.json           how each reference image maps onto the OpenF1 frame (similarity fit + detail registrations)
  <id>/ref/                  reference images – LOCAL ONLY (git-ignored) until their licence is confirmed
  tools/                     fit.py (image ↔ centre line, chamfer fit), reg.py (detail image ↔ overview, ORB), landcover.py
```

> `dataline.csv` and `centreline_imagesnap.csv` come from OpenF1 position data (CC BY-NC-SA) and stay local (git-ignored); rebuild them with `fetch_start.py` + the start replay. Credits for videos: "© OpenStreetMap contributors", "USDA NAIP".

## New track
1. Centre line: fetch a race (`longform/2026_ferrari_review/analysis/fetch_start.py <session> <dir>`), run the start replay once, save `world.C` → `centreline.csv`.
2. Reference images (north up): overview of the whole circuit + optional 2× detail crops. Licence first: public domain / CC BY (NAIP US, PNOA Spain, PDOK Netherlands, OSM) can be used; note the source in `track.json`.
3. `tools/fit.py overview.png "<world pts>" "<image pts>" georef_overview.json` – 3–4 rough control points, then automatic chamfer fit (check `_overlay.png`).
4. `tools/reg.py overview.png detail.png reg.json` for each detail crop.
5. `tools/landcover.py` → `landcover.npz` (check the preview; adjust thresholds per venue).
6. `tools/objects.py landcover.npz centreline.csv objects.json` → real objects. Parking lots get their row direction measured from the image medians.
7. `tools/ortho_hr.py` (0.5 m mosaic from all detail images, `tools/reg_detail.py` for 4x crops) → `tools/snap.py` (edge-pair search ±22 m, Viterbi, then a ±7 m refinement) → centreline.csv. Check with the overlay script: Miami max offset 17 m, median 5 m.
8. Render: race config gets `trackdb=tracks/<id>` + `objects=…`. Constant track width; cars keep their real s and lateral position, lateral clamped to the track (no car ever beside the track); pit-lane cars are hidden until they join.

## Approach (Marius, 4 Dec 2026): master track + GPS on top with fixed rules
1. Master = OSM raceway (hand-digitised, straights are straight) → aligned → Chaikin-smoothed bends.
2. GPS (OpenF1) is laid on the master: race distance via the data line, mapped to master s by a continuity-constrained projection
   (corners stay on corners); lateral offset clamped to the track and smoothed – no car ever beside the track.
3. Landmarks are constructed objects with rules (stadium = square from its OSM footprint).

## Rendering rules (Marius, 4 Dec 2026)
- **Everything visible must be a real thing with a purpose** (parking lot with bays, medians and palms; building with roof and shadow; stadium; canal; trees). The image only gives position, shape and orientation – never draw derived colour blobs.
- Simple, calm surroundings: `simplify_landcover()` (topview.py) turns the class grid into clean areas – parking medians as straight grass strips, no specks under ~100 m², no roof shards (compact buildings only), stadium bowls drawn as seats + pitch.
- The track gets its own clean corridor (paved run-off, painted run-off outside bends, walls ~11 m from the edge); the real image track is never shown next to ours (local offsets of up to ~10 m between OpenF1 line and imagery).
- Kerbs only on the inside of bends.

- Parking lots: all lots of one row direction share ONE grid (median 1.6 m | bays 5.4 | aisle 5.4 | bays 5.4), so rows line up across lots. Row direction per lot = length-weighted dominant aisle (OSM parking_aisle + service roads inside lots); grid phase = circular mean of those aisles. Lots within 8 deg of the pixel axes are laid exactly on the pixel grid. Only whole bays, rows of >= 3 bays, a 4 m drive at every row end, medians only between real bay rows; lot asphalt only around real rows (no leftover patches). Roads and buildings are cut out before the layout, service roads inside lots are replaced by the grid. NAIP plazas/lots: gaps closed (6 m) and spikes removed (4 m) so no green zigzags.
- Per-venue track style in the race config (`style=`): track-limit line, verge, wall, kerb colours, TecPro; Miami from the NAIP detail shots.
- Pit lane (Marius, 10 Dec): **11 team boxes** (`render_style.pit_boxes`, default 11 = 2026 grid) evenly spread over the longest straight stretch, each an open white box with clear gaps between, 11 garages with dividers behind; the lane offset changes gently (Gaussian over the whole lane) so entry and exit peel off smoothly, lane lines stop 3 m before the track (no ticks at the mouth), wall nose without slivers.
- Pit lane from OSM (`pitlane`, track to track): drawn after the track so entry/exit open the wall; main part 12 m right behind the track wall (= pit wall), entry/exit one 7 m lane in the track's asphalt colour that opens into the track without any white line in between, and a wall nose; garages only where OSM has no pit building.
- Roads: flat ends at dead ends and bridge ramps (no half-circles); round joins only where two ways meet; one outline around the whole road network; bridge shadows not under the ramps (only ends that meet a ground road lose up to 12 m), so every overpass, also over the track, casts a shadow.
- Parked cars: ~22 % of bays, 2 x 4.7 m pixel sprites (Marius likes a few cars in the lots).
- Preview without race data: `python3 tracks/tools/preview.py tracks/<id> <out>`; render style in `track.json` → `render_style`.

## Tile world (Marius, 5 Dec 2026) – `render_style.tiles = true`
Instead of tracing OSM 1:1, the surroundings are built systematically (`shorts/engine/tileworld.py`):
- **Tiles (3 m):** every tile is grass, concrete or car park (majority of OSM/NAIP coverage, cleaned: no stray tiles, tiny car parks → concrete).
- **Car parks:** fixed module of 6 tiles across the rows [bays 2 | aisle 2 | bays 2]; one bay = one tile, so half bays cannot exist. Modules sit on one global grid; row direction (E-W or N-S) per car park from its mapped aisles. Run ends are drive tiles; only modules + one drive tile around them stay car park, leftovers become grass. Green median with palms on the outer side of each module, ~25 % of bays with a car.
- **Curated objects on top:** track + pit lane, stadium, buildings ≥ 250 m² (rectified), water, pitches, trees, and **main roads only** (motorway/trunk/primary/secondary/tertiary as merged, smoothed chains – no links, service or residential roads). Links are kept only where they belong to a bridge chain that crosses the track; the part over the track is drawn as bridge. Bridges are whole chains with a full drop shadow and open ends.
- Kept clear: 14 m around the track, the pit-lane zone, buildings, roads.
- Roads (v12): each main road is smoothed as a whole chain first, then split into ground and bridge pieces on the same geometry (no offsets at ramps). Bridge = OSM bridge or the part (±25 m) where a road really crosses the track (enters on one side, leaves on the other); roads that only run alongside stay ground. Flat ends everywhere, no round blobs at merges. Ground roads stop at the 14 m green ring (access roads end at the fence). Stretches that mostly run inside the ring are dropped, and so is any bridge that would end in mid-air. Bridge shadows only where the deck is high (not on the last 12 m to a ramp).
- Link roads at most 4 lanes / 15 m (the toll plaza in the Miami infield would be 33 m wide). Stubs that just run up to the track and stop, and ground pieces whose end near the track connects to nothing drawn, are left out (repeated until no loose ends remain).
- Pit entry/exit keep the full 12 m pit-lane width right into the track.
- Concrete only as purposeful plazas: next to a building or the stadium, ≥ 30 tiles, squared off when nearly a block. No trees on car parks or roads.

## Silverstone (v1, 6 Dec 2026)
- Master: OSM raceway ways of the GP layout (fit seeded by the corner/straight names, `osm_master.py ... "Hamilton Straight,Abbey,..."`; National/Stowe/karting circuits are separate ways), ICP 2.6 m, scale 1.004, ways ordered along the OpenF1 data line; 5887 m (official 5891 m).
- Data line: `tools/dataline.py` (lap 2 of VER/NOR/LEC, British GP 2026, session 11326) – local only.
- `render_style.layout = "circuit"`: tarmac shoulder, tarmac run-off whose width follows the curvature (smooth crescents), gravel traps from OSM (`natural=sand`/`surface=sand`), armco line round all run-off, no walls at the track edge; kerbs red/white inside only.
- `render_style.pitlane = "International pit lane"` (OSM also has National/Stowe pit lanes); `minor_roads = true`: venue service roads ≥ 200 m as narrow roads without markings.
- Tile world extras: woods (forest tiles with canopy texture), fields (farmland stripes / meadow), grandstands (white roofs with seat-row stripes), other circuits on site (club circuit, karting) as plain asphalt.

## Brand look (Marius, 8 Dec 2026)
- Tile world and track use the Pixel Paddock palette (brand/README): ink `#ece3cf` instead of pure white for lines/edges, paper-dark 1-px outlines round buildings and stands, saturated two-tone grass checker, sector colours for parked cars, sector-purple seat rows on the track side of grandstands, sky-blue water `#38bdf8` with pixel waves, roof units on big roofs, pixel pebbles in gravel.
- **Brand colours v2 (Marius, 9 Dec 2026):** grass = neon-green variants of `#39ff14` (two-tone checker), forest in darker neon greens, fields neon yellow-green, water neon blue `#00d6ff` with light pixel waves, track asphalt in the dark brand grey (warm, close to the panel colour), run-off/roads/car parks in matching warm greys, car-park medians neon green.
- **Brand pixel kit (Marius, 9 Dec 2026):** terrain and vegetation come from `brand/pixel-assets` (SVG rev 3, rasterised 1:1 by `build_png.py`, 1 kit pixel = 1 art pixel = 1/3 m): grass = `grass-textured` (neon greens) with scattered `grass-tuft`, woods = many single `tree-crown`s, dense and overlapping (no canopy texture), fields = `meadow` (the kit's `field-furrows` is near-black and reads as asphalt), single trees / tree rows = `tree-crown` (40 px ≈ 13 m), Miami trees = `palm` (`render_style.tree_sprite`).
- Nerdy but correct: **corner tags** ("T9", neon on paper) at the official corner positions from MultiViewer (`api.multiviewer.app/api/v1/circuits/<key>/<year>`, Silverstone 2, Miami 151), mapped to the master s and stored in `track.json` → `corners`; on the inside of each bend.
- **Brake boards** (300/200/100 m): `tools/brake_boards.py` finds the heavy-braking corners on a reference lap (OpenF1 car_data, ≥ 80 km/h lost; Silverstone 2026 pole lap: T3 Village, T6 Brooklands, T16 Vale) and counts down to the official corner position, boards on the outside of the bend; stored in `track.json` → `brake_boards`.
- Silverstone: concrete apron between track and gravel where the gap is narrow; infield thinned (venue roads ≥ 350 m, no short raceway link pieces or alternative layouts hugging the GP track).

## Mexico City (v1, 9 Dec 2026)
- Master: OSM raceway ways named "Autódromo Hermanos Rodríguez" + unnamed GP pieces, `osm_master.py ... "Autódromo Hermanos Rodríguez" "+823823141,-772754606"` (new 6th argument: force-keep / drop way ids – a 20 m piece in the stadium section was missed, a parallel stub caused a 62 m gap); ICP 2.1 m, 4310 m (official 4304 m). Old Peraltada and the 1478 bypass are not used.
- Data line: lap 2 of VER/NOR/LEC/HAM/RUS, Mexico City GP 2026 (session 11404) – local only. Start QC: clean (same sampling jitter as Silverstone).
- Corners: MultiViewer circuit 65. Brake boards from HAM's pole lap (Q, 76.514 s): T1, T4, T12 (T13 dropped – its boards would stand before T12).
- **City fill** (`render_style.city = true`, new): land outside every mapped venue (sports centre, park, stadium, school/university, retail, …; `venues` in objects_osm.json) is dense city – houses on a 3 x 3 tile grid (one 2–3 tile house per cell, terracotta / sand / concrete roofs, paper outline, drop shadow, some roof tanks), pavement between, residential streets on top. Mexico City has almost no mapped houses; the Google screenshots show dense city west, south-west and east of the venue.
- Roof colours from OSM (`roof:colour`, `roof:shape=dome`): Foro Sol stands chocolate, paddock terracotta, velodrome dome teal. Stadium site outlines (`leisure=stadium` > 15 000 m²) are no longer drawn as one big roof – stands and pitch are mapped separately (Estadio Alfredo Harp Helú).
- Pit lane: OSM splits it into two ways → chained end to end; it runs only ~15 m from the centre line, so the full-width part now starts at `min(12 m lane offset, max distance − 1 m)`.
- The dry "Lago Artificial" is tagged `removed:natural=water` → not drawn as water.

## Flag background (Marius, 9–10 Dec 2026) – `render_style_flag` in track.json
- Alternative look for the long-form video: muted pixel flag of the race country instead of grass, only what tells the story (track, pit lane, stands, big buildings, the kept stadium's field, water), no city / car parks / roads.
- Keys: `bg_flag` (country, `shorts/engine/flags.py`; Brazil drawn at world scale: diamond, disc, band), `bg_minimal`, `bg_flag_emblem` (false = no emblem), `bg_flag_rings` [halo m, ring m, n] = light warm-grey halo round the track, then n stepped pixel rings (3 m blocks) into the flag colour, `bg_keep_trees_m` (trees within this distance; tree rows only where they run along the track, within 30°), `bg_keep_objects_m` (buildings / stands / water further away are dropped; stands inside the stadium whose field is kept stay).
- Silverstone: Union Jack drawn at world scale (`flags._uk_world`, real 60x30 construction incl. the counterchanged red saltire).
- Render: `render_style` updated with `render_style_flag` (see /home/claude/exp/flagexp2.py-style call: World(..., style=render_style | render_style_flag)).

## Interlagos (v1, 10 Dec 2026)
- Master: OSM raceway ways by corner name (`"S do Senna,Curva do Sol,Reta Oposta,Descida do Lago,Ferradura,Curva do Laranjinha,Pinherinho,Bico de Pato,Mergulho,Junção,Subida dos Boxes,Café,Arquibancadas,Esse"`) + force-kept unnamed pieces `+138567002,+189535472,+138567234,+138567241` (main straight and three links with a constant 9–11 m offset to the racing line); ICP 1.85 m, scale 0.993 → 4271 m (official 4309 m, −0.9 %).
- Data line: lap 2 of VER/NOR/LEC/HAM/RUS, São Paulo GP 2026 (session 11412) – local only. Start QC clean (BOT pit-lane start).
- Corners: MultiViewer circuit 14. Brake boards from RUS's pole lap (Q, 86.745 s): T1, T4, T12 (T6/T8/T10 dropped – their boards would stand in the previous corner).
- Pit lane: OSM has a karting pit lane with the same name → pit lanes never within 30 m of the GP track are skipped. Garages and boxes only on the longest straight stretch of the pit lane (the long curved exit along S do Senna is just a lane).
- City fill: never inside the convex hull of the circuit (the infield had no venue polygon and filled with houses).
- **Real run-off from OSM** (`render_style.runoff_osm` = list of {s: [s0, s1], max: m, side: left/right, smooth: m, paint: "all"}, Marius 10 Dec): in that stretch everything near the track on that side that OSM does not map as grass / wood / car park / building is run-off, smoothed and connected to the track. Interlagos: only the painted (teal) run-off outside T1 incl. the Rolex pad (s 200–560, right side, reach profile 14 m on the straight → 34 m at T1 → 0 m after T2 so no lobes at the stand or behind T2, round smoothing 5 m, all painted) – a first version that took everything in the Senna S looked chaotic.
- **Old track** (`objects_osm.json` → `old_track`, added by hand from OSM ways 138414982 + 138410295 – re-running osm_objects.py drops it, add it again): the pre-1990 layout that runs on north from Junção and turns back west. Drawn as one smooth band (2 m resampling + Gaussian, the first/last 40 m follow the track so it peels off tangentially); together with the run-off it touches it forms one calm asphalt area (round closing 10 m, no slivers, no crescent run-off on top). 189535481 next to it is the pit entry, not old track.

## Barcelona-Catalunya (v1, 10 Dec 2026)
- Master: the GP ways are unnamed → `osm_master.py` now also takes way ids as fit seeds (5th argument); seeds `831789327…831789336,831804327`, dropped alternatives `-921317984,-921317985,-921317986,-1560896067`; ICP 2.05 m, scale 0.999 → 4651 m (official 4657 m).
- Data line: lap 2 of VER/NOR/LEC/HAM/RUS, Barcelona GP 2026 (session 11307) – local only. Start QC clean.
- Corners: MultiViewer circuit 15. Brake boards from RUS's pole lap (Q, 74.679 s): T1, T5, T10 (T7 dropped – its boards would stand in T6).
- Pit lane = three OSM ways ("Entrada al Pit Lane", "Pit Lane", "Sortida del Pit Lane"); `render_style.pitlane` may now be a list of names.
- **Run-off** (Marius: the most striking run-offs right, but simplified): OSM maps them as `natural=shingle`, today they are asphalt with a painted edge → `render_style.gravel_runoff` = true: every gravel polygon becomes run-off, joined to the track edge per area (`gravel_runoff_bridge` 18 m, so neighbouring run-offs never merge), round smoothing 6 m (`gravel_runoff_smooth`), teal band 4 m next to the track (`runoff_paint`, `runoff_paint_m`). Big ones: T1/T2, T4, T5, T7–T9, La Caixa (T10), stadium section.
- Flag style: Spain (red–yellow–red, no coat of arms).
- Fixes (10 Dec): pit lane was missing – style lists arrive as tuples in the renderer, now both work; the lane runs ~14 m from the centre line, so the full-width part starts at 0.85 × the 70th-percentile distance. Crescent run-off (curvature) gets the same round smoothing as the OSM areas, and the teal band runs along all run-off next to the track (no jagged notches where the two meet, teal at T1 too). Per-area bridging used the wrong label (some run-offs vanished) – fixed.

## Status
| id | type | centre line | landcover | notes |
|---|---|---|---|---|
| silverstone | permanent | ✔ (OSM, British GP 2026) | tile world v1 | OSM only; Google screenshots = style reference |
| mexico | permanent | ✔ (OSM, Mexico City GP 2026) | tile world v1 + city fill | OSM only; Google screenshots = style reference |
| interlagos | permanent | ✔ (OSM, São Paulo GP 2026) | tile world v1 + city fill + flag style | OSM only; Google screenshots = style reference |
| barcelona | permanent | ✔ (OSM, Barcelona GP 2026) | tile world v1 + flag style, gravel → run-off | OSM only; Google screenshots = style reference |
| miami | temporary | ✔ (Miami 2026) | ✔ objects from NAIP | imagery: USDA NAIP (public domain, credit "USDA NAIP") |
