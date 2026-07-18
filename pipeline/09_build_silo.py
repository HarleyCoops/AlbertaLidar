# 09 — Build a per-site artifact silo: slice + stage visuals + pit detections.
# Generalizes 03+04+06 for any site in data/sites_ranked.json (any UTM zone,
# no hardcoded annotations). Reads COPC tiles with spatial queries so big
# Calgary tiles never fully load into memory.
# Usage: python 09_build_silo.py <slug> <tile_path> [half_size_m=250] [stage]
#   slug matches a site name in sites_ranked.json (fuzzy, lowercase, underscores)
#   stage in {slice, ply, splat, dtm, oblique, detect, all} — sandbox shells die
#   at ~45 s, so run one stage per call; every stage after `slice` reads slice.npz.
# Outputs to ../sites/<slug>/: slice.npz, <slug>_slice.ply, ground_splat.png,
#   dtm_annotated.png, lrm_fine.png, oblique.png, detections.json,
#   detections_overlay.png, silo.json
import importlib.util
import json
import os
import re
import sys

import laspy
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
from pyproj import Transformer
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
NOISE_CLASSES = (7, 18)
MAX_PLY = 2_000_000

# UTM zone -> NAD83(CSRS) EPSG
ZONE_EPSG = {7: 3154, 8: 3155, 9: 3156, 10: 3157, 11: 2955, 12: 2956,
             13: 2957, 14: 3158, 15: 3159, 16: 3160}


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

viz = _load("stage_visuals", "04_stage_visuals.py")      # splat, make_dem, multishade, lrm
det = _load("disturbance", "06_disturbance_detector.py")  # detect()


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def find_site(slug):
    sites = json.load(open(os.path.join(ROOT, "data", "sites_ranked.json")))
    for s in sites:
        if slug in slugify(s["site"]) or slugify(s["site"]) in slug:
            return s
    raise SystemExit(f"no site matching '{slug}' in sites_ranked.json")


def utm_zone_from_lon(lon):
    return int((float(lon) + 180) // 6) + 1


def epsg_for_zone(zone):
    zone = int(zone)
    if zone not in ZONE_EPSG:
        raise SystemExit(f"unsupported NAD83(CSRS) UTM zone {zone}")
    return ZONE_EPSG[zone], zone


def epsg_for_site_or_tile(site, tile):
    text = os.path.basename(str(tile))
    m = re.search(r"UTMZ?[^0-9]?(\d{1,2})", text, re.I)
    if m:
        return epsg_for_zone(m.group(1))
    if site and site.get("lon") is not None:
        return epsg_for_zone(utm_zone_from_lon(site["lon"]))
    raise SystemExit(f"cannot parse UTM zone from {tile}")


def epsg_from_name(path):
    return epsg_for_site_or_tile(None, path)


def read_boxes(tiles, e0, e1, n0, n1):
    """read_box over one or more tiles (list or comma-separated str), concatenated.
    Lets a silo window straddle NTS sub-tile boundaries (e.g. Cluny, which sits
    at a four-tile corner of the Siksika 2017 block)."""
    tiles = tiles.split(",") if isinstance(tiles, str) else list(tiles)
    xs, cs, ins = [], [], []
    for t in tiles:
        p, c, i = read_box(t.strip(), e0, e1, n0, n1)
        if len(p):
            xs.append(p); cs.append(c); ins.append(i)
    if not xs:
        return (np.empty((0, 3)), np.array([], dtype=np.uint8),
                np.array([], dtype=np.float32))
    return np.vstack(xs), np.concatenate(cs), np.concatenate(ins)


def tile_union_bounds(tiles):
    tiles = tiles.split(",") if isinstance(tiles, str) else list(tiles)
    b = None
    for t in tiles:
        with laspy.open(t.strip()) as f:
            h = f.header
            tb = [h.mins[0], h.maxs[0], h.mins[1], h.maxs[1]]
        b = tb if b is None else [min(b[0], tb[0]), max(b[1], tb[1]),
                                  min(b[2], tb[2]), max(b[3], tb[3])]
    return b


def read_box(tile, e0, e1, n0, n1):
    """COPC spatial query if possible, else chunked filter. Returns xyz, cls, inten."""
    try:
        from laspy import copc
        rdr = copc.CopcReader.open(tile)
        pts = rdr.query(copc.Bounds(mins=np.array([e0, n0]), maxs=np.array([e1, n1])))
        x, y, z = np.asarray(pts.x), np.asarray(pts.y), np.asarray(pts.z)
        cls = np.asarray(pts.classification)
        inten = np.asarray(pts.intensity, dtype=np.float32)
        m = (x >= e0) & (x < e1) & (y >= n0) & (y < n1)
        for nc in NOISE_CLASSES:
            m &= cls != nc
        return (np.column_stack([x[m], y[m], z[m]]), cls[m], inten[m])
    except Exception as ex:
        print(f"COPC query failed ({ex}); falling back to chunked read")
    xs, cs, ins = [], [], []
    with laspy.open(tile) as f:
        for ch in f.chunk_iterator(5_000_000):
            x, y = np.asarray(ch.x), np.asarray(ch.y)
            m = (x >= e0) & (x < e1) & (y >= n0) & (y < n1)
            cls = np.asarray(ch.classification)
            for nc in NOISE_CLASSES:
                m &= cls != nc
            if m.any():
                xs.append(np.column_stack([x[m], y[m], np.asarray(ch.z)[m]]))
                cs.append(cls[m]); ins.append(np.asarray(ch.intensity)[m].astype(np.float32))
    if not xs:
        return (np.empty((0, 3), dtype=np.float64),
                np.array([], dtype=np.uint8),
                np.array([], dtype=np.float32))
    return np.vstack(xs), np.concatenate(cs), np.concatenate(ins)


def write_ply(path, pts, rgb):
    n = len(pts)
    hdr = (b"ply\nformat binary_little_endian 1.0\n" + f"element vertex {n}\n".encode()
           + b"property float x\nproperty float y\nproperty float z\n"
           + b"property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
    rec = np.zeros(n, dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"),
                             ("r", "u1"), ("g", "u1"), ("b", "u1")])
    rec["x"], rec["y"], rec["z"] = pts[:, 0], pts[:, 1], pts[:, 2]
    rec["r"], rec["g"], rec["b"] = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    with open(path, "wb") as f:
        f.write(hdr); rec.tofile(f)


def load_slice(out):
    d = np.load(os.path.join(out, "slice.npz"))
    return d["xyz"].astype(np.float64), d["cls"], d["inten"].astype(np.float64), d["origin"]


def stage_slice(site, tile, out, half):
    epsg, zone = epsg_for_site_or_tile(site, str(tile).split(",")[0])
    tr = Transformer.from_crs("EPSG:4617", f"EPSG:{epsg}", always_xy=True)
    ce, cn = tr.transform(site["lon"], site["lat"])
    te0, te1, tn0, tn1 = tile_union_bounds(tile)
    # clamp a (2*half)^2 box inside the tile union, site centered when possible
    e0 = min(max(ce - half, te0), max(te1 - 2 * half, te0))
    n0 = min(max(cn - half, tn0), max(tn1 - 2 * half, tn0))
    e1, n1 = min(e0 + 2 * half, te1), min(n0 + 2 * half, tn1)
    print(f"{site['site']}: zone {zone} (EPSG:{epsg}) box E{e0:.0f}-{e1:.0f} N{n0:.0f}-{n1:.0f}")

    pts, cls, inten = read_boxes(tile, e0, e1, n0, n1)
    if len(pts) == 0:
        raise SystemExit(f"no points found in requested box for {site['site']}")
    xyz = (pts - [e0, n0, 0]).astype(np.float32)
    del pts
    dens = len(xyz) / ((e1 - e0) * (n1 - n0))
    print(f"slice: {len(xyz):,} pts, {dens:.1f} pts/m², ground fraction {(cls == 2).mean():.2f}")
    np.savez(os.path.join(out, "slice.npz"),
             xyz=xyz, cls=cls, inten=inten.astype(np.float32),
             origin=[e0, n0], epsg=epsg, zone=zone, center=[ce, cn])


def stage_ply(site, out, slug):
    xyz64, cls, inten, _ = load_slice(out)
    xyz = xyz64.astype(np.float32)
    zn = (xyz64[:, 2] - xyz64[:, 2].min()) / max(np.ptp(xyz64[:, 2]), 1e-9)
    iw = np.clip(inten / max(np.percentile(inten, 98), 1e-9), 0.25, 1.0)[:, None]
    g = cls == 2
    # colored PLY (copper ground / green canopy — same rule as 03)
    idx = np.random.default_rng(42).choice(len(xyz), min(MAX_PLY, len(xyz)), replace=False)
    c = np.zeros((len(idx), 3))
    gi = g[idx]
    c[gi] = matplotlib.colormaps["copper"](zn[idx][gi])[:, :3]
    c[~gi] = np.array([0.18, 0.65, 0.47]) * (0.3 + 0.7 * zn[idx][~gi, None])
    c8 = (c * (0.55 + 0.45 * iw[idx]) * 255).astype(np.uint8)
    write_ply(os.path.join(out, f"{slug}_slice.ply"), xyz[idx], c8)
    print("ply written")


def stage_splat(site, out):
    xyz64, cls, inten, _ = load_slice(out)
    zn = (xyz64[:, 2] - xyz64[:, 2].min()) / max(np.ptp(xyz64[:, 2]), 1e-9)
    iw = np.clip(inten / max(np.percentile(inten, 98), 1e-9), 0.25, 1.0)[:, None]
    g = cls == 2
    dens = len(xyz64) / (np.ptp(xyz64[:, 0]) * np.ptp(xyz64[:, 1]))
    # splat kernel must exceed point spacing / pixel size (AGENTS.md §5.5)
    pres = 0.25 if dens >= 15 else 0.5
    viz.splat(xyz64[g, 0], xyz64[g, 1], -xyz64[g, 2],
              matplotlib.colormaps["cividis"](zn[g])[:, :3] * (0.6 + 0.4 * iw[g]),
              pres).save(os.path.join(out, "ground_splat.png"))
    print("ground splat written")


def stage_dtm(site, out):
    xyz64, cls, _, origin = load_slice(out)
    d = np.load(os.path.join(out, "slice.npz"))
    ce, cn = (d["center"] if "center" in d else (origin[0], origin[1]))
    g = cls == 2
    dens = len(xyz64) / (np.ptp(xyz64[:, 0]) * np.ptp(xyz64[:, 1]))
    res = 0.15 if dens >= 15 else 0.5
    e0, n0 = origin
    e1, n1 = e0 + xyz64[:, 0].max(), n0 + xyz64[:, 1].max()
    dem, _ = viz.make_dem(xyz64[g], res)
    shade = viz.multishade(dem, res, ve=3, alt=40)
    rel = np.clip(viz.lrm(dem, res, max(2 * res, 0.5), 8.0), -0.3, 0.3) / 0.6 + 0.5
    W, H = (e1 - e0), (n1 - n0)
    fig, ax = plt.subplots(figsize=(14, 14 * H / W), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="lower", extent=[0, W, 0, H])
    ax.imshow(rel, cmap="RdBu_r", origin="lower", alpha=0.35, extent=[0, W, 0, H])
    label = site["site"].upper() + (" (APPROX. LOCATION)" if site.get("approx") else "")
    sx, sy = np.clip(ce - e0, 60, W - 60), np.clip(cn - n0, 60, H - 60)
    ax.add_patch(plt.Circle((sx, sy), 50, fill=False, color="#00e5ff", lw=2.2, ls="--"))
    ax.annotate(label, (sx, sy + 52), xytext=(sx, min(sy + 95, H - 15)), color="#00e5ff",
                fontsize=14, fontweight="bold", ha="center",
                path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(os.path.join(out, "dtm_annotated.png"), facecolor="#0d1117", bbox_inches="tight")
    plt.close(fig)

    # fine LRM (the x-ray, coarse=6 m — the band where cellars/rings pop)
    relf = np.clip(viz.lrm(dem, res, max(2 * res, 0.45), 6.0), -0.25, 0.25)
    fig, ax = plt.subplots(figsize=(14, 14 * H / W), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(relf, cmap="RdBu_r", origin="lower", extent=[0, W, 0, H])
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(os.path.join(out, "lrm_fine.png"), facecolor="#0d1117", bbox_inches="tight")
    plt.close(fig)
    np.save(os.path.join(out, "_shade.npy"), shade.astype(np.float32))
    print("dtm renders written")


def stage_oblique(site, out):
    xyz64, cls, inten, _ = load_slice(out)
    zn = (xyz64[:, 2] - xyz64[:, 2].min()) / max(np.ptp(xyz64[:, 2]), 1e-9)
    iw = np.clip(inten / max(np.percentile(inten, 98), 1e-9), 0.25, 1.0)[:, None]
    g = cls == 2
    dens = len(xyz64) / (np.ptp(xyz64[:, 0]) * np.ptp(xyz64[:, 1]))
    pres = 0.25 if dens >= 15 else 0.5
    p = xyz64.copy(); p[:, 2] = (p[:, 2] - p[:, 2].min()) * 1.6
    t = np.radians(58)
    c5 = np.zeros((len(xyz64), 3))
    c5[g] = matplotlib.colormaps["copper"](zn[g])[:, :3]
    c5[~g] = np.array([0.16, 0.62, 0.45]) * (0.3 + 0.7 * zn[~g, None])
    viz.splat(p[:, 0], p[:, 1] * np.cos(t) + p[:, 2] * np.sin(t), p[:, 1],
              c5 * (0.55 + 0.45 * iw), max(pres * 0.8, 0.2)
              ).save(os.path.join(out, "oblique.png"))
    print("oblique written")


def stage_detect(site, out, tile, half):
    npz = os.path.join(out, "slice.npz")
    d = np.load(npz)
    xyz = d["xyz"]
    e0, n0 = d["origin"]
    W, H = float(xyz[:, 0].max()), float(xyz[:, 1].max())
    e1, n1 = e0 + W, n0 + H
    epsg = int(d["epsg"])
    zone = int(d["zone"]) if "zone" in d else 0
    npts = int(len(xyz))
    dens = npts / (W * H)
    gfrac = float((d["cls"] == 2).mean())
    del xyz

    # pit detection (06, field-validated params)
    hits = det.detect(npz)
    json.dump(hits[:50], open(os.path.join(out, "detections.json"), "w"), indent=1)
    print(f"detections: {len(hits)} pits, deepest {hits[0]['depth_m'] if hits else 0} m")

    # detection overlay: amber = interpretation (repo color language)
    shade = np.load(os.path.join(out, "_shade.npy"))
    fig, ax = plt.subplots(figsize=(14, 14 * H / W), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="lower", extent=[0, W, 0, H])
    for hh in hits[:40]:
        ax.add_patch(plt.Circle(hh["local"], 6, fill=False, color="#ffd166", lw=1.4))
    ax.set_title(f"{site['site']} — {len(hits)} cellar-scale depressions (candidates, unverified)",
                 color="#ffd166", fontsize=13)
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(os.path.join(out, "detections_overlay.png"), facecolor="#0d1117",
                bbox_inches="tight")
    plt.close(fig)

    meta = dict(site=site["site"], borden=site["borden"], kind=site.get("kind"),
                lat=site["lat"], lon=site["lon"], approx=site.get("approx", True),
                project=site["project"],
                tile=",".join(os.path.basename(t.strip())
                              for t in str(tile).split(",")),
                tile_url=site.get("tile_url"), epsg=epsg, utm_zone=zone,
                box=[round(float(e0)), round(float(e1)), round(float(n0)), round(float(n1))],
                points=npts, density_pts_m2=round(dens, 1),
                ground_fraction=round(gfrac, 2), n_detections=len(hits),
                caveat="candidate — no detection here is confirmed without a documented "
                       "plan or excavation record")
    json.dump(meta, open(os.path.join(out, "silo.json"), "w"), indent=1)
    os.remove(os.path.join(out, "_shade.npy"))
    print("silo metadata written")


STAGES = ["slice", "ply", "splat", "dtm", "oblique", "detect"]


def main(slug, tile, half=250.0, stage="all"):
    site = find_site(slug)
    slug = slugify(site["site"])
    out = os.path.join(ROOT, "sites", slug)
    os.makedirs(out, exist_ok=True)
    for st in (STAGES if stage == "all" else [stage]):
        if st == "slice":
            stage_slice(site, tile, out, half)
        elif st == "ply":
            stage_ply(site, out, slug)
        elif st == "splat":
            stage_splat(site, out)
        elif st == "dtm":
            stage_dtm(site, out)
        elif st == "oblique":
            stage_oblique(site, out)
        elif st == "detect":
            stage_detect(site, out, tile, half)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2],
         float(sys.argv[3]) if len(sys.argv) > 3 else 250.0,
         sys.argv[4] if len(sys.argv) > 4 else "all")
