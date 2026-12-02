"""24 — Ghost Application Visual Showcase: Landforms, Human Earthworks & Cultural Landscape.

Generates five high-resolution dark-theme (#0d1117) analytical plates answering:
  1. Devil's Gap glacial spillway, McConnell Thrust & the 1941 WWII Ghost River Diversion
     (with measured longitudinal elevation profile testing Dawson 1886 vs McConnell 1887).
  2. Human-made forest & surface scars inside the 148.45 km² Ghost Envelope:
     Canopy Height Model (DSM - DTM) revealing seismic cutlines, harvest blocks, roads,
     and Altalis DIDs dispositions (DLO4112 road, wellsites, leases).
  3. Monumental human-made earthworks in sub-metre COPC LiDAR immediately downstream:
     1929 Ghost Hydroelectric Dam, spillway, borrow pits & 1883 CPR mainline grade.
  4. Glacial & fluvial landforms in sub-metre COPC LiDAR around the Ghost:
     ~14.9 ka ice-margin meltwater channels/fluted ridges (3.94 km E) + incised Ghost Gorge terraces.
  5. First Nations cultural landscape & resolution physics:
     3D sightline view of Ackomokki's 1801 beacon (Devil's Head) along Fidler's 1792 line (S3),
     terrace occupation landform model, and 200x200 m scale comparison (30m MRDEM vs 16 pts/m²
     Old Bow Fort F1 vs 107 pts/m² Paskapoo Slopes).
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import shutil
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from pyproj import Transformer
from scipy import ndimage

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = ROOT / "docs" / "images"
GHOST_REPO = Path(os.environ.get("GHOST_REPO_DIR", r"C:\Users\chris\GhostApplication"))
AOI_PATH = ROOT / "data" / "ghost_application" / "ghost_envelope.geojson"
DIDS_EXCL_PATH = Path(
    os.environ.get(
        "GHOST_DIDS_GEOJSON",
        str(GHOST_REPO / "geo" / "regulatory" / "altalis-dids" / "exports" / "ghost_excluded_active_dispositions.geojson"),
    )
)

BG = "#0d1117"
PANEL = "#111822"
TEXT = "#f0f6fc"
MUTED = "#9da7b3"
CYAN = "#00e5ff"
AMBER = "#ffd166"
MAGENTA = "#ff5da2"

STOPS = {
    "S1": ("S1 Lesueur", 51.26612, -114.96644),
    "S2": ("S2 Trappers", 51.26834, -115.03718),
    "S3": ("S3 Fidler 1792 Line", 51.30515, -115.07766),
    "S4": ("S4 TransAlta High Pt", 51.28578, -115.10305),
    "S5": ("S5 Big Hill", 51.28806, -115.14037),
    "S6": ("S6 Dry Bed / Diversion", 51.28600, -115.16700),
    "S7": ("S7 Gap Trailhead", 51.28249, -115.17115),
    "S8": ("S8 Devil's Gap", 51.27935, -115.18312),
    "S9": ("S9 Ghost Lakes", 51.26480, -115.23370),
    "S10": ("S10 Black Rock", 51.33493, -115.16780),
}
DEVILS_HEAD = ("Devil's Head (2,997 m)", 51.3447222, -115.2652778)


def _load(name: str, fname: str):
    spec = importlib.util.spec_from_file_location(name, str(HERE / fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


uni = _load("uni22", "22_universal_explorer.py")
viz = _load("viz04", "04_stage_visuals.py")
earth = _load("ear08", "08_earth_links.py")


def _stamp(path: Path, title: str, lat: float, lon: float, eye_m: float, caveat: str) -> None:
    url = earth.earth_url(lat, lon, eye_m=eye_m)
    with Image.open(path) as im:
        cp = im.copy()
    meta = PngInfo()
    for k, v in (
        ("SiteName", title),
        ("Lat", f"{lat:.6f}"),
        ("Lon", f"{lon:.6f}"),
        ("GoogleEarthURL", url),
        ("Caveat", caveat),
    ):
        meta.add_text(k, v)
    cp.save(path, pnginfo=meta)


def _style_ax(ax):
    ax.set_facecolor(BG)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#30363d")


# ---------------------------------------------------------------------------
# Plate 1: Devil's Gap Spillway, McConnell Thrust & 1941 WWII Ghost Diversion
# ---------------------------------------------------------------------------
def build_plate_01_devils_gap_diversion() -> Path:
    epsg = 2955
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    # Cover S9 (-115.245) east to S4 (-115.10)
    e0, n0 = tr.transform(-115.248, 51.253)
    e1, n1 = tr.transform(-115.115, 51.302)
    e0, e1 = round(e0), round(e1)
    n0, n1 = round(n0), round(n1)
    bounds_utm = (e0, e1, n0, n1)
    res_m = 15.0
    dem, valid = uni._warp_cog_to_utm_grid(uni.MRDEM_DTM_URL, bounds_utm, epsg, res_m)
    shade = viz.multishade(dem, res_m, ve=2.3, alt=40)
    lrm = np.clip(viz.lrm(dem, res_m, 20.0, 280.0), -18.0, 18.0)
    img = uni._fetch_esri_imagery(bounds_utm, epsg, max_px=1200)
    W, H = e1 - e0, n1 - n0
    extent = [0, W, 0, H]

    fig = plt.figure(figsize=(17.5, 11.5), dpi=165)
    fig.patch.set_facecolor(BG)
    gs = fig.add_gridspec(2, 2, height_ratios=[1.35, 0.85], hspace=0.18, wspace=0.08)

    # Top-left: Imagery + Multishade + Stops + 1941 Diversion Canal
    ax1 = fig.add_subplot(gs[0, 0])
    _style_ax(ax1)
    if img is not None:
        ax1.imshow(img, origin="lower", extent=extent)
        ax1.imshow(shade, cmap="gray", origin="lower", alpha=0.35, extent=extent)
    else:
        ax1.imshow(shade, cmap="gray", origin="lower", extent=extent)

    if AOI_PATH.exists():
        aoi_utm = gpd.read_file(AOI_PATH).to_crs(f"EPSG:{epsg}").geometry.iloc[0]
        xs, ys = aoi_utm.exterior.xy
        ax1.plot(np.asarray(xs) - e0, np.asarray(ys) - n0, color=AMBER, lw=1.6, ls="--", alpha=0.85)

    # Plot transect polyline S9 -> S8 -> S7 -> S6 -> S5
    transect_keys = ["S9", "S8", "S7", "S6", "S5"]
    tx, ty = [], []
    for k in transect_keys:
        lbl, la, lo = STOPS[k]
        x, y = tr.transform(lo, la)
        lx, ly = x - e0, y - n0
        tx.append(lx); ty.append(ly)
        ax1.scatter([lx], [ly], c=CYAN, s=42, zorder=6, edgecolors=BG, linewidths=1.3)
        ax1.text(lx, ly + 130, k, color=CYAN, fontsize=9, fontweight="bold", ha="center",
                 path_effects=[pe.withStroke(linewidth=2.8, foreground=BG)])
    ax1.plot(tx, ty, color=CYAN, lw=1.8, ls="-.", alpha=0.9)

    # Highlight 1941 Ghost Diversion Dam & Canal zone between S6 and S8
    div_x, div_y = tr.transform(-115.171, 51.2855)
    ax1.add_patch(plt.Circle((div_x - e0, div_y - n0), 420, fill=False, color=MAGENTA, lw=2.0))
    ax1.annotate(
        "1941 WWII Ghost River Diversion\n(dam & canal reversing flow W to Minnewanka)",
        (div_x - e0, div_y - n0 - 430),
        xytext=(div_x - e0 - 600, div_y - n0 - 1550),
        color=MAGENTA, fontsize=8.5, fontweight="bold", ha="center",
        arrowprops=dict(arrowstyle="->", color=MAGENTA, lw=1.4),
        path_effects=[pe.withStroke(linewidth=2.8, foreground=BG)],
    )
    ax1.set_xlim(0, W); ax1.set_ylim(0, H)
    uni._draw_scalebar(ax1, W, H)
    ax1.set_title("1. Devil's Gap Corridor — Ortho-Imagery, Stops S5–S9 & 1941 Diversion", color=TEXT, fontsize=11, fontweight="bold", loc="left")

    # Top-right: Bare-Earth LRM + McConnell Thrust Break
    ax2 = fig.add_subplot(gs[0, 1])
    _style_ax(ax2)
    ax2.imshow(shade, cmap="gray", origin="lower", extent=extent)
    ax2.imshow(lrm, cmap="RdBu_r", origin="lower", alpha=0.42, extent=extent)
    # Approximate McConnell Thrust mountain-front break between S7 and S6 (per GSC Map 1347A)
    mt_pts = [(-115.164, 51.301), (-115.168, 51.285), (-115.170, 51.272), (-115.165, 51.254)]
    mx = [tr.transform(lo, la)[0] - e0 for lo, la in mt_pts]
    my = [tr.transform(lo, la)[1] - n0 for lo, la in mt_pts]
    ax2.plot(mx, my, color=AMBER, lw=2.4, ls="--", path_effects=[pe.withStroke(linewidth=4, foreground=BG)])
    ax2.text(mx[1] + 220, my[1] + 350, "McConnell Thrust zone\n(Cambrian cliffs over\nCretaceous foothills)",
             color=AMBER, fontsize=8.8, fontweight="bold",
             path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    ax2.text(W * 0.16, H * 0.42, "U-shaped glacial spillway\n(255m Palliser / Cambrian walls)",
             color=CYAN, fontsize=8.8, fontweight="bold", ha="center",
             path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    ax2.set_xlim(0, W); ax2.set_ylim(0, H)
    uni._draw_scalebar(ax2, W, H)
    ax2.set_title("2. Bare-Earth Local Relief — Glacial Trough vs. Foothills Thrust Front", color=TEXT, fontsize=11, fontweight="bold", loc="left")

    # Bottom: Longitudinal Bare-Earth Elevation Profile along S9 -> S8 -> S7 -> S6 -> S5
    ax3 = fig.add_subplot(gs[1, :])
    ax3.set_facecolor(PANEL)
    # Sample dense points along polyline
    dists_km, elevs_m, stop_marks = [0.0], [], []
    cum = 0.0
    gh, gw = dem.shape
    sample_x, sample_y = [], []
    for i in range(len(tx) - 1):
        seg_len = math.hypot(tx[i + 1] - tx[i], ty[i + 1] - ty[i])
        n_seg = max(20, int(seg_len / 20.0))
        if i == 0:
            stop_marks.append((0.0, transect_keys[0]))
        for s in range(n_seg):
            if i > 0 and s == 0:
                continue
            t_f = s / (n_seg - 1)
            px = tx[i] + t_f * (tx[i + 1] - tx[i])
            py = ty[i] + t_f * (ty[i + 1] - ty[i])
            sample_x.append(px); sample_y.append(py)
            if len(sample_x) > 1:
                cum += math.hypot(sample_x[-1] - sample_x[-2], sample_y[-1] - sample_y[-2]) / 1000.0
                dists_km.append(cum)
        stop_marks.append((cum, transect_keys[i + 1]))

    for px, py in zip(sample_x, sample_y):
        ix = int(np.clip(round(px / res_m), 0, gw - 1))
        iy = int(np.clip(round(py / res_m), 0, gh - 1))
        elevs_m.append(float(dem[iy, ix]))

    d_arr = np.array(dists_km)
    z_arr = np.array(elevs_m)
    ax3.fill_between(d_arr, z_arr.min() - 25, z_arr, color="#1f3a4d", alpha=0.55)
    ax3.plot(d_arr, z_arr, color=CYAN, lw=2.4)
    for d_km, skey in stop_marks:
        idx = int(np.argmin(np.abs(d_arr - d_km)))
        zv = z_arr[idx]
        ax3.axvline(d_km, color="#30363d", ls=":", lw=1.2)
        ax3.scatter([d_km], [zv], c=AMBER, s=48, zorder=5, edgecolors=BG)
        ax3.text(d_km, zv + 9, f"{STOPS[skey][0]}\n({zv:.0f} m)", color=AMBER, fontsize=8.5,
                 ha="center", va="bottom", fontweight="bold")

    ax3.annotate(
        "Deglacial meltwater spilled EAST (Dawson 1886 / Rutter 1971) →\n← 1941 WWII canal diverts South Ghost WEST into Minnewanka",
        xy=(d_arr[len(d_arr) // 2], z_arr.min() + 10),
        color=TEXT, fontsize=9.5, fontweight="bold", ha="center",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#161b22", edgecolor=MAGENTA, alpha=0.92),
    )
    ax3.set_xlim(0, d_arr.max())
    ax3.set_ylim(z_arr.min() - 22, z_arr.max() + 42)
    ax3.set_xlabel("Distance West → East along Devil's Gap Spillway Corridor (km)", color=MUTED, fontsize=9.5)
    ax3.set_ylabel("Bare-Earth Elevation (m ASL)", color=MUTED, fontsize=9.5)
    ax3.tick_params(colors=MUTED, labelsize=8.5)
    for sp in ax3.spines.values():
        sp.set_color("#30363d")
    ax3.set_title("3. Measured Bare-Earth Elevation Profile (MRDEM-30): Testing Dawson (1886) vs. McConnell (1887) & 1941 Diversion",
                  color=TEXT, fontsize=11, fontweight="bold", loc="left")

    fig.suptitle("Ghost Showcase 1 — Devil's Gap Glacial Spillway, McConnell Thrust & the 1941 WWII River Diversion",
                 color=CYAN, fontsize=13.5, fontweight="bold", y=0.985)
    out = OUT_DIR / "ghost_showcase_01_devils_gap_diversion.png"
    plt.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    _stamp(out, "Devil's Gap & 1941 Ghost Diversion", 51.27935, -115.18312, 8000,
           "30m MRDEM bare-earth terrain + Esri World Imagery; geological contacts approximate after GSC Map 1347A.")
    return out


# ---------------------------------------------------------------------------
# Plate 2: Canopy Height (DSM - DTM) Human Cutlines + Altalis DIDs Dispositions
# ---------------------------------------------------------------------------
def build_plate_02_canopy_scars_and_dids() -> Path:
    epsg = 2955
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    # Full envelope overview for canopy scars
    e0, n0 = 626500.0, 5675500.0
    e1, n1 = 644500.0, 5690500.0
    bounds_utm = (e0, e1, n0, n1)
    res_m = 20.0
    dtm, _ = uni._warp_cog_to_utm_grid(uni.MRDEM_DTM_URL, bounds_utm, epsg, res_m)
    dsm, _ = uni._warp_cog_to_utm_grid(uni.MRDEM_DSM_URL, bounds_utm, epsg, res_m)
    chm = np.clip(dsm - dtm, 0.0, 24.0)
    shade = viz.multishade(dtm, res_m, ve=2.0, alt=42)
    W, H = e1 - e0, n1 - n0

    # Zoom box on central DLO4112 / Trappers / Wellsites corridor
    ze0, zn0 = tr.transform(-115.115, 51.252)
    ze1, zn1 = tr.transform(-114.990, 51.295)
    zbounds = (round(ze0), round(ze1), round(zn0), round(zn1))
    zdtm, _ = uni._warp_cog_to_utm_grid(uni.MRDEM_DTM_URL, zbounds, epsg, 12.0)
    zshade = viz.multishade(zdtm, 12.0, ve=2.4, alt=40)
    zimg = uni._fetch_esri_imagery(zbounds, epsg, max_px=1100)
    ZW, ZH = zbounds[1] - zbounds[0], zbounds[3] - zbounds[2]

    fig, axes = plt.subplots(1, 2, figsize=(18, 8.6), dpi=165)
    fig.patch.set_facecolor(BG)
    for ax in axes:
        _style_ax(ax)

    # Panel 1: Forest Canopy Height Model (DSM - DTM)
    axes[0].imshow(shade, cmap="gray", origin="lower", extent=[0, W, 0, H])
    axes[0].imshow(chm, cmap="viridis", origin="lower", alpha=0.76, extent=[0, W, 0, H])
    if AOI_PATH.exists():
        aoi_utm = gpd.read_file(AOI_PATH).to_crs(f"EPSG:{epsg}").geometry.iloc[0]
        xs, ys = aoi_utm.exterior.xy
        axes[0].plot(np.asarray(xs) - e0, np.asarray(ys) - n0, color=CYAN, lw=1.8, ls="--")
    axes[0].text(0.025, 0.96, "1. Canopy Height Model (DSM − DTM, 0–24 m)",
                 transform=axes[0].transAxes, va="top", ha="left", color=TEXT, fontsize=11, fontweight="bold",
                 path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    axes[0].text(0.025, 0.90, "Linear dark threads = human seismic lines, roads & pipelines; blocks = timber harvest",
                 transform=axes[0].transAxes, va="top", ha="left", color=AMBER, fontsize=8.6,
                 path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    axes[0].set_xlim(0, W); axes[0].set_ylim(0, H)
    uni._draw_scalebar(axes[0], W, H)

    # Panel 2: Central Corridor Ortho + Active Altalis Dispositions
    if zimg is not None:
        axes[1].imshow(zimg, origin="lower", extent=[0, ZW, 0, ZH])
        axes[1].imshow(zshade, cmap="gray", origin="lower", alpha=0.30, extent=[0, ZW, 0, ZH])
    else:
        axes[1].imshow(zshade, cmap="gray", origin="lower", extent=[0, ZW, 0, ZH])

    if DIDS_EXCL_PATH.exists():
        dids = gpd.read_file(DIDS_EXCL_PATH).to_crs(f"EPSG:{epsg}")
        for _, row in dids.iterrows():
            geom = row.geometry
            if geom is None or geom.is_empty:
                continue
            polys = getattr(geom, "geoms", [geom])
            for poly in polys:
                xs, ys = poly.exterior.xy
                axes[1].fill(np.asarray(xs) - zbounds[0], np.asarray(ys) - zbounds[2],
                             facecolor=MAGENTA, edgecolor=AMBER, alpha=0.35, lw=1.2)

    labels = [
        (-115.0363, 51.2695, "DML000007 (Trappers Lease, 30.8 ha)"),
        (-115.0868, 51.2583, "MSL900866 Wellsite + PLA980769 Pipeline"),
        (-115.0089, 51.2720, "MSL9040 Wellsite (1973)"),
        (-115.0650, 51.2765, "DLO4112 Road (150m sketch-vs-ground offset)"),
    ]
    for lo, la, txt in labels:
        lx, ly = tr.transform(lo, la)
        px, py = lx - zbounds[0], ly - zbounds[2]
        if 0 <= px <= ZW and 0 <= py <= ZH:
            axes[1].scatter([px], [py], c=CYAN, s=30, zorder=6, edgecolors=BG)
            axes[1].text(px, py + 110, txt, color=TEXT, fontsize=8.0, fontweight="bold", ha="center",
                         path_effects=[pe.withStroke(linewidth=2.8, foreground=BG)])

    axes[1].text(0.025, 0.96, "2. Mapped Human Dispositions (Altalis DIDs, 2.0% of Envelope)",
                 transform=axes[1].transAxes, va="top", ha="left", color=TEXT, fontsize=11, fontweight="bold",
                 path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    axes[1].text(0.025, 0.90, "Magenta/amber = roads, pipeline strips, wellsites & leases; 98% of envelope is unencumbered",
                 transform=axes[1].transAxes, va="top", ha="left", color=AMBER, fontsize=8.6,
                 path_effects=[pe.withStroke(linewidth=3, foreground=BG)])
    axes[1].set_xlim(0, ZW); axes[1].set_ylim(0, ZH)
    uni._draw_scalebar(axes[1], ZW, ZH)

    fig.suptitle("Ghost Showcase 2 — Obvious Human-Made Scars Inside the Envelope: Seismic Gridlines, Cutblocks & Dispositions",
                 color=CYAN, fontsize=13.5, fontweight="bold", y=0.98)
    plt.tight_layout(pad=0.1)
    out = OUT_DIR / "ghost_showcase_02_canopy_scars_and_dids.png"
    plt.savefig(out, facecolor=BG, bbox_inches="tight", pad_inches=0.1)
    plt.close(fig)
    _stamp(out, "Ghost Envelope Canopy Scars & Surface Dispositions", 51.275, -115.055, 14000,
           "NRCan MRDEM-30 DSM-DTM canopy height + surface disposition footprints.")
    return out


# ---------------------------------------------------------------------------
# Plate 3 & 4: Sub-Metre COPC LiDAR Around Ghost (Dam/CPR + Ice-Margin/Gorge)
# ---------------------------------------------------------------------------
def build_plates_03_and_04_lidar_surroundings(reuse_dam: bool = False) -> tuple[Path, Path]:
    dam_meta_path = ROOT / "sites" / "ghost_dam_cpr_lidar" / "silo.json"
    if reuse_dam and dam_meta_path.exists():
        dam_meta = json.loads(dam_meta_path.read_text(encoding="utf-8"))
    else:
        print("Streaming COPC silo: Ghost Hydroelectric Dam & 1883 CPR Grade...", flush=True)
        dam_meta = uni.explore_location(
            lat=51.2195, lon=-114.7075, half_size_m=650.0,
            name="Ghost Dam (1929) & 1883 CPR Railway Grade",
            slug="ghost_dam_cpr_lidar",
        )
    print("Streaming COPC silo: Lower Ghost River Gorge & Hwy 1A Terraces...", flush=True)
    # Center inside full 4-tile COPC mosaic of Lower Ghost Gorge (51.2165, -114.7485)
    gorge_meta = uni.explore_location(
        lat=51.2165, lon=-114.7485, half_size_m=600.0,
        name="Lower Ghost Canyon & Flighted River Terraces",
        slug="ghost_bridge_canyon_lidar",
    )

    # Plate 3: Monumental Human Earthworks in Sub-Metre COPC LiDAR (Ghost Dam + CPR)
    fig, axes = plt.subplots(1, 2, figsize=(17.5, 8.8), dpi=165)
    fig.patch.set_facecolor(BG)
    for ax in axes:
        _style_ax(ax)
    im_dtm = Image.open(ROOT / "sites" / "ghost_dam_cpr_lidar" / "dtm_annotated.png").convert("RGB")
    im_obl = Image.open(ROOT / "sites" / "ghost_dam_cpr_lidar" / "oblique.png").convert("RGB")
    axes[0].imshow(im_dtm)
    axes[0].set_title(
        f"1. Bare-Earth COPC DTM ({dam_meta['density_pts_m2']} pts/m², {dam_meta['grid_resolution_m']}m grid) — Dam, Spillway & 1883 CPR Cuts",
        color=TEXT, fontsize=10.5, fontweight="bold", loc="left", pad=8,
    )
    axes[1].imshow(im_obl)
    axes[1].set_title(
        f"2. 3D Point-Cloud Oblique ({dam_meta['points']:,} Laser Returns — Copper Bare Earth / Green Canopy)",
        color=TEXT, fontsize=10.5, fontweight="bold", loc="left", pad=8,
    )
    fig.suptitle(
        "Ghost Showcase 3 — Unmistakable Human Engineering in Sub-Metre LiDAR: 1929 Ghost Dam, Spillway & 1883 CPR Grade",
        color=CYAN, fontsize=13, fontweight="bold", y=0.975,
    )
    fig.subplots_adjust(top=0.90, bottom=0.03, left=0.02, right=0.98, wspace=0.06)
    out3 = OUT_DIR / "ghost_showcase_03_ghost_dam_and_canyon_lidar.png"
    plt.savefig(out3, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    _stamp(out3, "Ghost Dam & 1883 CPR Grade (COPC LiDAR)", 51.2195, -114.7075, 2200,
           "NRCan CanElevation Upper_Bow_River 2015 COPC point cloud.")

    # Plate 4: Natural Geomorphology in Sub-Metre COPC LiDAR (14.9 ka Ice Margin + Ghost Gorge Terraces)
    fig, axes = plt.subplots(1, 2, figsize=(17.5, 8.8), dpi=165)
    fig.patch.set_facecolor(BG)
    for ax in axes:
        _style_ax(ax)
    im_ice = Image.open(ROOT / "sites" / "ghost_nearest_lidar_edge" / "dtm_annotated.png").convert("RGB")
    im_gor = Image.open(ROOT / "sites" / "ghost_bridge_canyon_lidar" / "dtm_annotated.png").convert("RGB")
    axes[0].imshow(im_ice)
    axes[0].set_title(
        "1. 3.94 km E of Envelope — ~14.9 ka Ice-Margin Meltwater Channels, Kames & Survey Cutline",
        color=TEXT, fontsize=10.5, fontweight="bold", loc="left", pad=8,
    )
    axes[1].imshow(im_gor)
    axes[1].set_title(
        f"2. Lower Ghost River Gorge ({gorge_meta['density_pts_m2']} pts/m²) — Flighted Terraces, Bedrock Cliffs & Hwy 1A",
        color=TEXT, fontsize=10.5, fontweight="bold", loc="left", pad=8,
    )
    fig.suptitle(
        "Ghost Showcase 4 — Sub-Metre LiDAR Landforms Around the Envelope: Deglacial Channels & Incised River Terraces",
        color=CYAN, fontsize=13, fontweight="bold", y=0.975,
    )
    fig.subplots_adjust(top=0.90, bottom=0.03, left=0.02, right=0.98, wspace=0.06)
    out4 = OUT_DIR / "ghost_showcase_04_ice_margin_and_gorge_lidar.png"
    plt.savefig(out4, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    _stamp(out4, "Ghost Ice-Margin & Gorge Terraces (COPC LiDAR)", 51.2165, -114.7485, 2400,
           "NRCan CanElevation Upper_Bow_River 2015 COPC point cloud.")
    return out3, out4


# ---------------------------------------------------------------------------
# Plate 5: Cultural Landscape (Ackomokki's Beacon from S3 + Terrace Model + Resolution Physics)
# ---------------------------------------------------------------------------
def build_plate_05_cultural_landscape_and_physics() -> Path:
    epsg = 2955
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)

    fig = plt.figure(figsize=(18, 12.0), dpi=165)
    fig.patch.set_facecolor(BG)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1.0], hspace=0.22, wspace=0.10)

    # Top-Left (spans 2 cols): Synthetic 3D Horizon Panorama from Stop S3 (Fidler's 1792 line) looking WNW at Devil's Head!
    ax_pano = fig.add_subplot(gs[0, :2])
    ax_pano.set_facecolor("#0b1320")
    _, s3_lat, s3_lon = STOPS["S3"]
    s3_e, s3_n = tr.transform(s3_lon, s3_lat)
    dh_e, dh_n = tr.transform(DEVILS_HEAD[2], DEVILS_HEAD[1])
    s8_e, s8_n = tr.transform(STOPS["S8"][2], STOPS["S8"][1])

    # Pull MRDEM-30 over Devil's Head + Mountain Front (22 x 20 km west of S3)
    pe0, pe1 = dh_e - 4000, s3_e + 1000
    pn0, pn1 = s8_n - 3500, dh_n + 4500
    pdem, _ = uni._warp_cog_to_utm_grid(uni.MRDEM_DTM_URL, (pe0, pe1, pn0, pn1), epsg, 25.0)
    ph, pw = pdem.shape
    s3_ix = int(np.clip((s3_e - pe0) / 25.0, 0, pw - 1))
    s3_iy = int(np.clip((s3_n - pn0) / 25.0, 0, ph - 1))
    eye_z = float(pdem[s3_iy, s3_ix]) + 4.0

    # Raycast azimuths from 235° (SW, Devil's Gap) to 325° (NW, north of Devil's Head)
    az_deg = np.linspace(238.0, 322.0, 520)
    ranges_m = np.linspace(1500.0, 19500.0, 260)

    # Plot layered distance ridgelines (painter's atmospheric perspective!)
    bands = [(1500, 5000, "#152536", 1.0), (5000, 9500, "#1d384f", 1.0),
             (9500, 13500, "#275170", 1.0), (13500, 19500, "#3d7ea6", 1.0)]
    max_sky = np.full_like(az_deg, -90.0)
    for r_lo, r_hi, col, _ in bands:
        rmask = (ranges_m >= r_lo) & (ranges_m <= r_hi)
        sub_r = ranges_m[rmask]
        band_ang = np.full_like(az_deg, -90.0)
        for i, az in enumerate(az_deg):
            rad = math.radians(az)
            dx, dy = math.sin(rad), math.cos(rad)
            xs = s3_e + sub_r * dx
            ys = s3_n + sub_r * dy
            ix = np.clip(((xs - pe0) / 25.0).astype(int), 0, pw - 1)
            iy = np.clip(((ys - pn0) / 25.0).astype(int), 0, ph - 1)
            zs = pdem[iy, ix]
            # Earth curvature correction + vertical angle (degrees)
            ang = np.degrees(np.arctan2(zs - eye_z - (sub_r ** 2) / 12_742_000.0, sub_r))
            band_ang[i] = float(ang.max())
        max_sky = np.maximum(max_sky, band_ang)
        ax_pano.fill_between(az_deg, -3.0, band_ang, color=col, alpha=0.88)
        ax_pano.plot(az_deg, band_ang, color=CYAN if r_hi > 14000 else "#6cb6db", lw=1.1 if r_hi > 14000 else 0.6, alpha=0.9)

    # Annotate Devil's Head, Black Rock & Devil's Gap exact azimuths from S3!
    br_e, br_n = tr.transform(STOPS["S10"][2], STOPS["S10"][1])
    dh_az = (math.degrees(math.atan2(dh_e - s3_e, dh_n - s3_n)) + 360) % 360
    br_az = (math.degrees(math.atan2(br_e - s3_e, br_n - s3_n)) + 360) % 360
    s8_az = (math.degrees(math.atan2(s8_e - s3_e, s8_n - s3_n)) + 360) % 360
    dh_idx = int(np.argmin(np.abs(az_deg - dh_az)))
    br_idx = int(np.argmin(np.abs(az_deg - br_az)))
    s8_idx = int(np.argmin(np.abs(az_deg - s8_az)))

    ax_pano.annotate(
        f"Devil's Head (2,997 m, {dh_az:.1f}°)\nAckomokki's 1801 Beacon & Fidler 1792",
        xy=(dh_az, max_sky[dh_idx]),
        xytext=(dh_az - 11.5, max_sky[dh_idx] + 2.4),
        color=AMBER, fontsize=8.8, fontweight="bold", ha="center",
        arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.6),
        path_effects=[pe.withStroke(linewidth=3, foreground=BG)],
    )
    ax_pano.annotate(
        f"Black Rock Mtn (S10, {br_az:.1f}°)",
        xy=(br_az, max_sky[br_idx]),
        xytext=(br_az + 9.0, max_sky[br_idx] + 0.8),
        color=TEXT, fontsize=8.5, fontweight="bold", ha="center",
        arrowprops=dict(arrowstyle="->", color=TEXT, lw=1.3),
        path_effects=[pe.withStroke(linewidth=3, foreground=BG)],
    )
    ax_pano.annotate(
        f"Devil's Gap Gateway ({s8_az:.1f}°)\n(Trans-range pass to Minnewanka)",
        xy=(s8_az, max_sky[s8_idx]),
        xytext=(s8_az + 8.0, max_sky[s8_idx] + 2.1),
        color=CYAN, fontsize=8.6, fontweight="bold", ha="center",
        arrowprops=dict(arrowstyle="->", color=CYAN, lw=1.5),
        path_effects=[pe.withStroke(linewidth=3, foreground=BG)],
    )
    ax_pano.set_xlim(238, 322)
    ax_pano.set_ylim(-2.2, max(max_sky.max() + 3.0, 8.2))
    ax_pano.set_xlabel("Compass Bearing from Stop S3 (51.3052°N, 115.0777°W — Fidler's Sightline, ° True)", color=MUTED, fontsize=9)
    ax_pano.set_ylabel("Horizon Elevation Angle (°)", color=MUTED, fontsize=9)
    ax_pano.tick_params(colors=MUTED, labelsize=8)
    for sp in ax_pano.spines.values():
        sp.set_color("#30363d")
    ax_pano.set_title(
        "1. Bare-Earth Horizon from Stop S3 — Ackomokki's 1801 Beacon & Fidler's 1792 Sightline",
        color=TEXT, fontsize=10.4, fontweight="bold", loc="left",
    )

    # Top-Right: Terrace Occupation Suitability Landforms inside Ghost Crossing
    ax_suit = fig.add_subplot(gs[0, 2])
    _style_ax(ax_suit)
    im_bench = Image.open(ROOT / "sites" / "ghost_river_crossing" / "detections_overlay.png").convert("RGB")
    ax_suit.imshow(im_bench)
    ax_suit.set_title(
        "2. Sheltered Terrace Landforms (<5.5° Benches)\nHigh-Potential Phase 1 Handheld LiDAR Targets",
        color=TEXT, fontsize=10.0, fontweight="bold", loc="left",
    )

    # Bottom 3 panels: Resolution Physics at Identical 220 x 220 m Ground Scale!
    # Panel B1: 30m MRDEM inside Ghost Crossing (220x220 m crop)
    ax_b1 = fig.add_subplot(gs[1, 0])
    _style_ax(ax_b1)
    cx_g, cy_g = tr.transform(-115.14481, 51.28042)
    g30, _ = uni._warp_cog_to_utm_grid(uni.MRDEM_DTM_URL, (cx_g - 110, cx_g + 110, cy_g - 110, cy_g + 110), epsg, 30.0)
    ax_b1.imshow(g30, cmap="RdBu_r", origin="lower", extent=[0, 220, 0, 220], interpolation="nearest")
    ax_b1.set_title("3a. Ghost Envelope Today (30m MRDEM)\n220×220 m = 7×7 pixels (Tipi rings invisible)",
                    color=AMBER, fontsize=9.8, fontweight="bold", loc="left")

    # Panel B2: 16 pts/m² COPC at Old Bow Fort F1 (8.8 km S of Ghost Envelope, 220x220 m crop!)
    ax_b2 = fig.add_subplot(gs[1, 1])
    _style_ax(ax_b2)
    obf_npz = ROOT / "sites" / "old_bow_fort" / "slice.npz"
    if obf_npz.exists():
        d_obf = np.load(obf_npz)
        xyz_o, cls_o = d_obf["xyz"], d_obf["cls"]
        mid_x, mid_y = float(np.median(xyz_o[:, 0])), float(np.median(xyz_o[:, 1]))
        m_o = (cls_o == 2) & (np.abs(xyz_o[:, 0] - mid_x) <= 110) & (np.abs(xyz_o[:, 1] - mid_y) <= 110)
        sub_o = xyz_o[m_o].copy()
        sub_o[:, 0] -= sub_o[:, 0].min(); sub_o[:, 1] -= sub_o[:, 1].min()
        dem_o, _ = viz.make_dem(sub_o, 0.4)
        sh_o = viz.multishade(dem_o, 0.4, ve=3, alt=40)
        lrm_o = np.clip(viz.lrm(dem_o, 0.4, 0.8, 8.0), -0.25, 0.25)
        ax_b2.imshow(sh_o, cmap="gray", origin="lower", extent=[0, 220, 0, 220])
        ax_b2.imshow(lrm_o, cmap="RdBu_r", origin="lower", alpha=0.42, extent=[0, 220, 0, 220])
    ax_b2.set_title("3b. 8.8 km S — Old Bow Fort F1 (16 pts/m² COPC)\n220×220 m resolves ~55m enclosure & pits",
                    color=CYAN, fontsize=9.8, fontweight="bold", loc="left")

    # Panel B3: 106 pts/m² COPC at Paskapoo Slopes (Calgary West 2020, 220x220 m crop!)
    ax_b3 = fig.add_subplot(gs[1, 2])
    _style_ax(ax_b3)
    pask_npz = ROOT / "sites" / "paskapoo_slopes_calgary" / "slice.npz"
    if pask_npz.exists():
        d_pk = np.load(pask_npz)
        xyz_p, cls_p = d_pk["xyz"], d_pk["cls"]
        mid_x, mid_y = float(np.median(xyz_p[:, 0])), float(np.median(xyz_p[:, 1]))
        m_p = (cls_p == 2) & (np.abs(xyz_p[:, 0] - mid_x) <= 110) & (np.abs(xyz_p[:, 1] - mid_y) <= 110)
        sub_p = xyz_p[m_p].copy()
        sub_p[:, 0] -= sub_p[:, 0].min(); sub_p[:, 1] -= sub_p[:, 1].min()
        dem_p, _ = viz.make_dem(sub_p, 0.15)
        sh_p = viz.multishade(dem_p, 0.15, ve=3, alt=40)
        lrm_p = np.clip(viz.lrm(dem_p, 0.15, 0.35, 6.0), -0.20, 0.20)
        ax_b3.imshow(sh_p, cmap="gray", origin="lower", extent=[0, 220, 0, 220])
        ax_b3.imshow(lrm_p, cmap="RdBu_r", origin="lower", alpha=0.42, extent=[0, 220, 0, 220])
    ax_b3.set_title("3c. Paskapoo Slopes (107 pts/m² COPC)\n220×220 m at 0.15m DTM (Sub-metre cobble/pit scale)",
                    color=CYAN, fontsize=9.8, fontweight="bold", loc="left")

    fig.suptitle(
        "Ghost Showcase 5 — Indigenous Cultural Landscape, Ackomokki's 1801 Beacon & Why Resolution Governs Feature Visibility",
        color=CYAN, fontsize=13, fontweight="bold", y=0.985,
    )
    out5 = OUT_DIR / "ghost_showcase_05_cultural_landscape_and_physics.png"
    plt.savefig(out5, facecolor=BG, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    _stamp(out5, "Ghost Indigenous Cultural Landscape & Resolution Physics", s3_lat, s3_lon, 6000,
           "Treaty 7 / Iyarhe Nakoda / Blackfoot / Tsuut'ina cultural landscape context; no unpublished site coordinates shown.")
    return out5


def main():
    import sys
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fast = "--fast-345" in sys.argv
    if not fast:
        p1 = build_plate_01_devils_gap_diversion()
        print("Wrote", p1, flush=True)
        p2 = build_plate_02_canopy_scars_and_dids()
        print("Wrote", p2, flush=True)
    p3, p4 = build_plates_03_and_04_lidar_surroundings(reuse_dam=fast)
    print("Wrote", p3, "and", p4, flush=True)
    p5 = build_plate_05_cultural_landscape_and_physics()
    print("Wrote", p5, flush=True)


if __name__ == "__main__":
    main()
