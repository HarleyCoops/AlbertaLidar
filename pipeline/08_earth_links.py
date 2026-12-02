# 08 — Google Earth links for every located visual.
#
# Two mechanisms, because a PNG in a README can't carry a hyperlink by itself:
#   1. every image in REGISTRY gets its Google Earth web URL *embedded in the
#      PNG metadata* (tEXt chunks: GoogleEarthURL, SiteName, Lat, Lon) — the
#      file itself now knows where it is; any exif/metadata viewer recovers it
#   2. the script emits ready-to-paste Markdown captions that make each image
#      clickable in the README / GitHub Pages
#
# Usage:
#   python 08_earth_links.py            # stamp all registry images + print captions
#   python 08_earth_links.py 50.48 -113.89 "Old Women's Buffalo Jump"   # one URL
import os, sys
from PIL import Image
from PIL.PngImagePlugin import PngInfo

HERE = os.path.dirname(os.path.abspath(__file__))
IMAGES = os.path.join(HERE, "..", "docs", "images")

FORT_GEORGE = (53.8667, -110.7667)
BUCKINGHAM = (53.8669, -110.7692)
OWBJ = (50.4792, -113.8925)          # CGNDB official, feature class: cliff
OLD_BOW_FORT = (51.143114, -114.994567)  # leading candidate; not archaeologically confirmed
FRANKLIN_VICTORY = (69.666667, -98.300000)
FRANKLIN_EREBUS = (69.300000, -98.916667)
FRANKLIN_TERROR = (68.866667, -98.950000)
FRANKLIN_WILMOT = (68.183333, -98.750000)
FRANKLIN_CAPE_FELIX = (69.900000, -97.966667)
FRANKLIN_CAPE_HERSCHEL = (68.683333, -98.083333)
GHOST_ENVELOPE = (51.283220, -115.072370)

# image file -> (site name, lat, lon, eye altitude m)
REGISTRY = {
    "stage1_raw_cloud.png":            ("Fort George & Buckingham House", *FORT_GEORGE, 1200),
    "stage2_classified.png":           ("Fort George & Buckingham House", *FORT_GEORGE, 1200),
    "stage3_ground_only.png":          ("Fort George & Buckingham House", *FORT_GEORGE, 1200),
    "stage4_dtm_annotated.png":        ("Fort George & Buckingham House", *FORT_GEORGE, 1200),
    "stage5_oblique_scene.png":        ("Fort George & Buckingham House", *FORT_GEORGE, 1200),
    "stage6_fortgeorge_closeup.png":   ("Fort George (NWC 1792)", *FORT_GEORGE, 600),
    "buckingham_detection.png":        ("Buckingham House (HBC 1792)", *BUCKINGHAM, 600),
    "buckingham_plan_vs_lidar.png":    ("Buckingham House (HBC 1792)", *BUCKINGHAM, 600),
    "buckingham_closeup.png":          ("Buckingham House (HBC 1792)", *BUCKINGHAM, 600),
    "owbj_dtm_annotated.png":          ("Old Women's Buffalo Jump (EcPl-1)", *OWBJ, 1500),
    "owbj_oblique.png":                ("Old Women's Buffalo Jump (EcPl-1)", *OWBJ, 1500),
    "old_bow_fort_lidar_foundations.png":
        ("Old Bow Fort F1 measured relief", *OLD_BOW_FORT, 500),
    "old_bow_fort_campground_crosscheck.png":
        ("Old Bow Fort campground cross-check (F1)", *OLD_BOW_FORT, 500),
    "old_bow_fort_evidence_hero.png":
        ("Old Bow Fort F1 leading candidate", *OLD_BOW_FORT, 500),
    "old_bow_fort_coordinate_convergence.png":
        ("Old Bow Fort coordinate convergence", *OLD_BOW_FORT, 500),
    "old_bow_fort_archaeology_match.png":
        ("Old Bow Fort recorded morphology and measured relief", *OLD_BOW_FORT, 500),
    "old_bow_fort_august_1858.png":
        ("Old Bow Fort August 1858 sequence", *OLD_BOW_FORT, 500),
    "old_bow_fort_f1_control.png":
        ("Old Bow Fort F1 modern-land-use control", *OLD_BOW_FORT, 500),
    "franklin_victory_point_closeup.png":
        ("Victory Point / Victory Point Note area", *FRANKLIN_VICTORY, 9000),
    "franklin_erebus_bay_closeup.png":
        ("Erebus Bay boat-place landscape", *FRANKLIN_EREBUS, 9000),
    "franklin_terror_bay_closeup.png":
        ("Terror Bay / HMS Terror protected area", *FRANKLIN_TERROR, 9000),
    "franklin_wilmot_crampton_bay_closeup.png":
        ("Wilmot and Crampton Bay / HMS Erebus protected area", *FRANKLIN_WILMOT, 9000),
    "franklin_cape_felix_closeup.png":
        ("Cape Felix northern search coast", *FRANKLIN_CAPE_FELIX, 9000),
    "franklin_cape_john_herschel_closeup.png":
        ("Cape John Herschel southern route coast", *FRANKLIN_CAPE_HERSCHEL, 9000),
    "ghost_application_lidar_audit.png":
        ("Ghost Application Planning Envelope (148.45 km²)", *GHOST_ENVELOPE, 18000),
}


def earth_url(lat, lon, eye_m=1200, tilt=35):
    """Google Earth web: fly-to with camera range and tilt."""
    return (f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},"
            f"{eye_m:.0f}a,{eye_m * 1.6:.0f}d,{tilt}y,0h,0t,0r")


def stamp(png_path, name, lat, lon, eye_m):
    url = earth_url(lat, lon, eye_m)
    im = Image.open(png_path)
    meta = PngInfo()
    for k, v in [("SiteName", name), ("Lat", f"{lat}"), ("Lon", f"{lon}"),
                 ("GoogleEarthURL", url)]:
        meta.add_text(k, v)
    im.save(png_path, pnginfo=meta)
    return url


def caption_md(rel_path, name, url):
    return (f'<a href="{url}"><img src="{rel_path}" alt="{name}" width="920"/></a>\n\n'
            f'*[🌍 Open this location in Google Earth]({url})*')


if __name__ == "__main__":
    if len(sys.argv) >= 3:                       # one-off URL mode
        lat, lon = float(sys.argv[1]), float(sys.argv[2])
        name = sys.argv[3] if len(sys.argv) > 3 else ""
        print(name, earth_url(lat, lon))
        sys.exit(0)
    for fname, (name, lat, lon, eye) in REGISTRY.items():
        p = os.path.join(IMAGES, fname)
        if not os.path.exists(p):
            print(f"-- skip (missing): {fname}")
            continue
        url = stamp(p, name, lat, lon, eye)
        print(f"stamped {fname}\n  {url}")
