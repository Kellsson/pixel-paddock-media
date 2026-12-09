"""All surroundings from OSM as REAL OBJECTS in the OpenF1 world frame (same transform as the master track).
Usage: osm_objects.py <file.osm> <osm_tf.json> <out_objects.json> [stadium_from_existing.json]"""
import xml.etree.ElementTree as ET, numpy as np, math, json, sys
r = ET.parse(sys.argv[1]).getroot(); tf = json.load(open(sys.argv[2]))
M = np.array(tf['matrix']); lat0, lon0 = tf['lat0'], tf['lon0']; R = 6371008.8
nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in r.iter('node')}
def P(ids):
    ll = np.array([nodes[i] for i in ids if i in nodes])
    if len(ll) == 0: return None
    xy = np.stack([np.radians(ll[:, 1] - lon0) * R * math.cos(math.radians(lat0)), np.radians(ll[:, 0] - lat0) * R], 1)
    return (xy @ M[:2, :2].T + M[:2, 2]).round(2).tolist()
O = {k: [] for k in ("roads", "aisles", "footways", "parking", "buildings", "bleachers", "pitches", "grass", "water", "canals",
                     "tree_rows", "trees", "hedges", "woods", "fields", "gravel", "grandstands", "raceways")}
O["frame"] = "OpenF1 metres (OSM via track transform)"; O["source"] = "© OpenStreetMap contributors (ODbL)"
ROADW = {"motorway": 3.7, "motorway_link": 3.6, "trunk": 3.6, "primary": 3.6, "primary_link": 3.5, "secondary": 3.5, "tertiary": 3.4,
         "residential": 3.2, "unclassified": 3.2, "service": 3.0, "track": 2.5}
for w in r.iter('way'):
    t = {x.get('k'): x.get('v') for x in w.iter('tag')}; ids = [x.get('ref') for x in w.iter('nd')]
    pts = P(ids)
    if pts is None or len(pts) < 2: continue
    closed = ids[0] == ids[-1]
    hw = t.get("highway"); layer = int(t.get("layer", "0").split(";")[0] or 0) if t.get("layer", "0").lstrip("-").isdigit() else 0
    if hw == "raceway":
        nm = t.get("name", "").lower()
        if t.get("service") == "pit_lane" or t.get("raceway") == "pit_lane" or ("pit" in nm and "straight" not in nm):
            O.setdefault("pitlane", []).append(dict(line=pts, name=t.get("name", "")))
        else: O["raceways"].append(dict(line=pts, name=t.get("name", ""), sport=t.get("sport", ""), closed=closed))   # other circuits on site
        continue
    if hw == "service" and t.get("service") == "parking_aisle": O["aisles"].append(dict(line=pts)); continue
    if hw in ROADW:
        lanes = int(t.get("lanes", "2" if t.get("oneway") != "yes" else "1").split(";")[0]) if t.get("lanes", "1").split(";")[0].isdigit() else 2
        if hw == "service": lanes = 1 if t.get("oneway") == "yes" else 2
        O["roads"].append(dict(line=pts, cls=hw, lanes=lanes, width=round(lanes * ROADW[hw] + 1.0, 1), oneway=t.get("oneway") == "yes",
                               layer=layer, bridge=t.get("bridge") == "yes")); continue
    if hw in ("footway", "pedestrian", "cycleway", "steps", "path"): O["footways"].append(dict(line=pts, width=4.0 if hw == "pedestrian" else 2.4)); continue
    if t.get("amenity") == "parking" and closed: O["parking"].append(dict(poly=pts)); continue
    if closed and (t.get("leisure") in ("sports_centre", "park", "stadium", "garden") or t.get("amenity") in ("school", "university", "college", "hospital")
                   or t.get("landuse") in ("retail", "religious", "construction", "greenfield", "recreation_ground", "cemetery")):
        O.setdefault("venues", []).append(dict(poly=pts, kind=t.get("leisure") or t.get("amenity") or t.get("landuse")))   # not city (only used for the city fill)
    if t.get("leisure") == "bleachers" and closed: O["bleachers"].append(dict(poly=pts)); continue
    if t.get("leisure") == "pitch" and closed: O["pitches"].append(dict(poly=pts, sport=t.get("sport", ""), surface=t.get("surface", ""))); continue
    if t.get("leisure") == "stadium" and t.get("name") != "Hard Rock Stadium" and closed: O["buildings"].append(dict(poly=pts, kind="stadium_small")); continue
    roof = dict(roof_colour=t.get("roof:colour"), roof_shape=t.get("roof:shape"), name=t.get("name"))
    if t.get("building") == "grandstand" and closed: O["grandstands"].append(dict(poly=pts, **roof)); continue
    if "building" in t and closed: O["buildings"].append(dict(poly=pts, kind=t["building"], layer=layer, **roof)); continue
    if t.get("landuse") in ("grass", "flowerbed", "village_green") or t.get("natural") == "grassland" or t.get("leisure") == "park":
        if closed: O["grass"].append(dict(poly=pts, kind=t.get("landuse", "grass"))); continue
    if t.get("natural") == "water" and closed: O["water"].append(dict(poly=pts)); continue
    if closed and (t.get("natural") in ("wood", "scrub") or t.get("landuse") == "forest"): O["woods"].append(dict(poly=pts)); continue
    if closed and t.get("landuse") in ("farmland", "meadow"): O["fields"].append(dict(poly=pts, kind=t["landuse"])); continue
    if closed and "highway" not in t and (t.get("natural") in ("sand", "shingle") or t.get("surface") in ("sand", "gravel")):
        O["gravel"].append(dict(poly=pts)); continue
    if t.get("waterway") in ("canal", "ditch", "drain"): O["canals"].append(dict(line=pts, width=22.0 if t["waterway"] == "canal" else 3.0, layer=layer)); continue
    if t.get("natural") == "tree_row": O["tree_rows"].append(dict(line=pts)); continue
    if t.get("barrier") == "hedge": O["hedges"].append(dict(line=pts)); continue
ways = {w.get('id'): [x.get('ref') for x in w.iter('nd')] for w in r.iter('way')}
for rel in r.iter('relation'):
    t = {x.get('k'): x.get('v') for x in rel.iter('tag')}
    if t.get('type') != 'multipolygon': continue
    key = ("woods" if (t.get("natural") in ("wood", "scrub") or t.get("landuse") == "forest") else
           "fields" if t.get("landuse") in ("farmland", "meadow") else "water" if t.get("natural") == "water" else
           "grass" if t.get("landuse") == "grass" else "parking" if t.get("amenity") == "parking" else None)
    if key is None: continue
    segs = [ways[m.get('ref')] for m in rel.iter('member') if m.get('type') == 'way' and m.get('role') in ('outer', '') and m.get('ref') in ways]
    rings = []                                     # join outer ways into closed rings
    while segs:
        ring = list(segs.pop(0))
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, sg in enumerate(segs):
                if sg[0] == ring[-1]: ring += sg[1:]
                elif sg[-1] == ring[-1]: ring += sg[::-1][1:]
                else: continue
                segs.pop(i); changed = True; break
        if ring[0] == ring[-1]: rings.append(ring)
    for ring in rings:
        pts = P(ring)
        if pts and len(pts) >= 4: O[key].append(dict(poly=pts) if key != "fields" else dict(poly=pts, kind=t.get("landuse")))
for n in r.iter('node'):
    if any(x.get('k') == 'natural' and x.get('v') == 'tree' for x in n.iter('tag')): O["trees"].append(dict(p=P([n.get('id')])[0]))
if len(sys.argv) > 4: O["stadium"] = json.load(open(sys.argv[4])).get("stadium")
json.dump(O, open(sys.argv[3], "w"))
print({k: len(v) for k, v in O.items() if isinstance(v, list)})
