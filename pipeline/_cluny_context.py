# One-off context plot for the Cluny relocation run: DEM shade + OSM water,
# waterway lines and buildings + anchor points, so the north-bank flat can be
# identified unambiguously before the close-up ditch hunt. Reads BOTH tiles
# (13SE + 13NE) so the window can straddle the tile boundary below the centre.
import json
import os
import urllib.request

import importlib.util
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


silo = _load("build_silo", "09_build_silo.py")
viz = _load("stage_visuals", "04_stage_visuals.py")

TDIR = os.path.join(os.path.dirname(HERE), "sites", "_tiles")
TILES = [os.path.join(TDIR, "pc_082I15SW13SE_20171217.copc.laz"),
         os.path.join(TDIR, "pc_082I15SW13NE_20171028.copc.laz"),
         os.path.join(TDIR, "pc_082I15SW14SW_20171028.copc.laz"),
         os.path.join(TDIR, "pc_082I15SW14NW_20171028.copc.laz"),
         os.path.join(TDIR, "pc_082I15SW03NW_20171217.copc.laz")]
E0, E1, N0, N1 = 369500, 370900, 5625900, 5627400
OUT = os.path.join(os.path.dirname(HERE), "sites", "_scout")

parts = []
for t in TILES:
    if os.path.exists(t):
        p, c, _ = silo.read_box(t, E0, E1, N0, N1)
        parts.append((p[c == 2]))
        print(os.path.basename(t), len(p))
xyz = np.vstack(parts) - [E0, N0, 0]
dem, _ = viz.make_dem(xyz, 0.5)
shade = viz.multishade(dem, 0.5, ve=3, alt=40)
rel = np.clip(viz.lrm(dem, 0.5, 0.5, 10.0), -0.08, 0.08)

q = ('[out:json][timeout:60];('
     'way["natural"="water"](50.767,-112.868,50.792,-112.832);'
     'way["waterway"](50.767,-112.868,50.792,-112.832);'
     'way["building"](50.767,-112.868,50.792,-112.832);'
     'way["highway"](50.767,-112.868,50.792,-112.832);'
     ');out geom;')
req = urllib.request.Request("https://overpass-api.de/api/interpreter",
                             data=q.encode(), headers={"User-Agent": "AlbertaLidar/1.0"})
osm = json.load(urllib.request.urlopen(req, timeout=90))
tr = Transformer.from_crs("EPSG:4326", "EPSG:2956", always_xy=True)

for name, base, alpha in (("context_osm.png", shade, None),
                          ("context_lrm.png", rel, "lrm")):
    fig, ax = plt.subplots(figsize=(16, 16 * (N1 - N0) / (E1 - E0)), dpi=150)
    fig.patch.set_facecolor("#0d1117")
    if alpha == "lrm":
        ax.imshow(shade, cmap="gray", origin="lower", extent=[0, E1 - E0, 0, N1 - N0])
        ax.imshow(base, cmap="RdBu_r", origin="lower", alpha=0.45,
                  extent=[0, E1 - E0, 0, N1 - N0])
    else:
        ax.imshow(base, cmap="gray", origin="lower", extent=[0, E1 - E0, 0, N1 - N0])
    colors = {"water": "#00b4ff", "waterway": "#00b4ff", "building": "#ff5d5d",
              "highway": "#ffd166"}
    for el in osm.get("elements", []):
        tags = el.get("tags", {})
        kind = ("water" if tags.get("natural") == "water" else
                "waterway" if "waterway" in tags else
                "building" if "building" in tags else "highway")
        xs, ys = [], []
        for nd in el.get("geometry", []):
            x, y = tr.transform(nd["lon"], nd["lat"])
            xs.append(x - E0); ys.append(y - N0)
        if xs:
            ax.plot(xs, ys, color=colors[kind], lw=1.2, alpha=0.85)
    for label, lon, lat, c in (
            ("REGISTER PT", -112.8550, 50.7810, "#00e5ff"),
            ("842 BRIDGE", -112.8462, 50.7715, "#ffd166"),
            ("CENTRE", -112.8457, 50.7830, "#ff5d5d")):
        x, y = tr.transform(lon, lat)
        ax.plot(x - E0, y - N0, "o", color=c, ms=11, mew=2.2, mfc="none")
        ax.annotate(label, (x - E0, y - N0 + 16), color=c, fontsize=12,
                    ha="center", fontweight="bold")
    ax.set_xlim(0, E1 - E0); ax.set_ylim(0, N1 - N0)
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, name), facecolor="#0d1117", bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)
