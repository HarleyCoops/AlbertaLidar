# 11 - Build the complete per-site silo pipeline for the top ranked sites.
#
# The authoritative ranking is data/sites_ranked.json. By default this selects
# the top 8 by density, deduplicates shared COPC tiles, downloads missing tiles
# into sites/_tiles, then delegates per-site artifacts to 09_build_silo.py.
#
# Common usage:
#   python pipeline/11_build_top8_silos.py --dry-run
#   python pipeline/11_build_top8_silos.py --download-only
#   python pipeline/11_build_top8_silos.py --stage slice
#   python pipeline/11_build_top8_silos.py --stage dtm
#   python pipeline/11_build_top8_silos.py --stage detect
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlparse
import urllib.request


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SITES_PATH = ROOT / "data" / "sites_ranked.json"
DEFAULT_TILES_DIR = ROOT / "sites" / "_tiles"
DEFAULT_SITES_DIR = ROOT / "sites"
DEFAULT_MANIFEST = DEFAULT_SITES_DIR / "top8_silo_manifest.json"
TOP_N = 8


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


silo = _load("build_silo", HERE / "09_build_silo.py")
STAGES = list(silo.STAGES)
STATIC_SITE_OUTPUTS = [
    "slice.npz",
    "ground_splat.png",
    "dtm_annotated.png",
    "lrm_fine.png",
    "oblique.png",
    "detections.json",
    "detections_overlay.png",
    "silo.json",
]


def display_path(path):
    return Path(path).resolve().as_posix()


def load_ranked_sites(path=SITES_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def select_top_sites(sites, limit=TOP_N):
    return sorted(sites, key=lambda site: -float(site.get("density") or 0))[:limit]


def slugify(site_name):
    return silo.slugify(site_name)


def tile_filename(url):
    return Path(unquote(urlparse(url).path)).name


def tile_path_for_url(url, tiles_dir=DEFAULT_TILES_DIR):
    return Path(tiles_dir) / tile_filename(url)


def normalize_stages(stages):
    if stages == "all":
        return list(STAGES)
    if isinstance(stages, str):
        stages = [stages]
    unknown = [stage for stage in stages if stage not in STAGES]
    if unknown:
        raise SystemExit(f"unknown stage(s): {', '.join(unknown)}")
    return list(stages)


def unique_tile_jobs(sites, tiles_dir=DEFAULT_TILES_DIR):
    jobs_by_url = {}
    for site in sites:
        url = site["tile_url"]
        slug = slugify(site["site"])
        if url not in jobs_by_url:
            jobs_by_url[url] = {
                "url": url,
                "filename": tile_filename(url),
                "path": display_path(tile_path_for_url(url, tiles_dir)),
                "project": site.get("project"),
                "sites": [],
            }
        jobs_by_url[url]["sites"].append(slug)
    return list(jobs_by_url.values())


def plan_site_jobs(sites, tiles_dir=DEFAULT_TILES_DIR, sites_dir=DEFAULT_SITES_DIR,
                   half_size_m=250.0, stages="all"):
    selected_stages = normalize_stages(stages)
    jobs = []
    for site in sites:
        slug = slugify(site["site"])
        jobs.append({
            "slug": slug,
            "site": site["site"],
            "borden": site.get("borden"),
            "kind": site.get("kind"),
            "density": site.get("density"),
            "project": site.get("project"),
            "tile_url": site["tile_url"],
            "tile_path": display_path(tile_path_for_url(site["tile_url"], tiles_dir)),
            "output_dir": display_path(Path(sites_dir) / slug),
            "half_size_m": half_size_m,
            "stages": selected_stages,
        })
    return jobs


def expected_site_outputs(job):
    return [f"{job['slug']}_slice.ply", *STATIC_SITE_OUTPUTS]


def verify_site_outputs(site_jobs):
    results = []
    for job in site_jobs:
        out = Path(job["output_dir"])
        missing = []
        for name in expected_site_outputs(job):
            path = out / name
            if not path.exists() or path.stat().st_size == 0:
                missing.append(name)
        results.append({
            "slug": job["slug"],
            "site": job["site"],
            "ok": not missing,
            "missing": missing,
        })
    return results


def write_manifest(path, sites, tile_jobs, site_jobs, mode):
    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Top 8 Alberta archaeology LiDAR targets by data/sites_ranked.json density",
        "mode": mode,
        "site_count": len(site_jobs),
        "unique_tile_count": len(tile_jobs),
        "stages": site_jobs[0]["stages"] if site_jobs else [],
        "tiles": tile_jobs,
        "sites": site_jobs,
        "caveat": (
            "Per-site outputs are candidates/context unless compared against a "
            "documented plan or excavation record. Do not publish precise "
            "coordinates for unpublished stone features."
        ),
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    return payload


def download_tile(url, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists() and out_path.stat().st_size > 0:
        print(f"skip {out_path.name} ({out_path.stat().st_size:,} bytes)")
        return "exists"

    tmp = out_path.with_suffix(out_path.suffix + ".part")
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if curl:
        cmd = [
            curl, "-L", "--retry", "5", "--retry-delay", "3",
            "-C", "-", "-o", str(tmp), url,
        ]
        print(f"get  {out_path.name}")
        subprocess.run(cmd, check=True)
        tmp.replace(out_path)
        print(f"done {out_path.name} ({out_path.stat().st_size:,} bytes)")
        return "downloaded"

    print(f"get  {out_path.name} (urllib fallback)")
    urllib.request.urlretrieve(url, tmp)
    tmp.replace(out_path)
    print(f"done {out_path.name} ({out_path.stat().st_size:,} bytes)")
    return "downloaded"


def run_site_job(job):
    for stage in job["stages"]:
        print(f"{job['slug']}: {stage}")
        silo.main(job["slug"], job["tile_path"], job["half_size_m"], stage)


def build_top8(limit=TOP_N, tiles_dir=DEFAULT_TILES_DIR, sites_dir=DEFAULT_SITES_DIR,
               half_size_m=250.0, stages="all", manifest=DEFAULT_MANIFEST,
               dry_run=False, download_only=False, skip_download=False):
    sites = select_top_sites(load_ranked_sites(), limit=limit)
    tile_jobs = unique_tile_jobs(sites, tiles_dir)
    site_jobs = plan_site_jobs(sites, tiles_dir, sites_dir, half_size_m, stages)
    mode = "dry-run" if dry_run else "download-only" if download_only else "build"
    payload = write_manifest(manifest, sites, tile_jobs, site_jobs, mode)

    print(f"manifest {Path(manifest).resolve()}")
    print(f"{len(site_jobs)} sites, {len(tile_jobs)} unique tiles")
    if dry_run:
        return payload

    if not skip_download:
        for tile in tile_jobs:
            download_tile(tile["url"], tile["path"])

    if download_only:
        return payload

    for job in site_jobs:
        run_site_job(job)
    return payload


def verify_top8(limit=TOP_N, tiles_dir=DEFAULT_TILES_DIR, sites_dir=DEFAULT_SITES_DIR,
                half_size_m=250.0):
    sites = select_top_sites(load_ranked_sites(), limit=limit)
    site_jobs = plan_site_jobs(sites, tiles_dir, sites_dir, half_size_m, STAGES)
    results = verify_site_outputs(site_jobs)
    for result in results:
        if result["ok"]:
            print(f"ok      {result['slug']}")
        else:
            print(f"missing {result['slug']}: {', '.join(result['missing'])}")
    missing = [result for result in results if not result["ok"]]
    print(f"{len(results) - len(missing)}/{len(results)} site silos complete")
    return results


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=TOP_N)
    parser.add_argument("--tiles-dir", default=str(DEFAULT_TILES_DIR))
    parser.add_argument("--sites-dir", default=str(DEFAULT_SITES_DIR))
    parser.add_argument("--half-size-m", type=float, default=250.0)
    parser.add_argument("--stage", choices=["all", *STAGES], default="all")
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--download-only", action="store_true")
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument("--verify", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.verify:
        results = verify_top8(
            limit=args.limit,
            tiles_dir=Path(args.tiles_dir),
            sites_dir=Path(args.sites_dir),
            half_size_m=args.half_size_m,
        )
        if any(not result["ok"] for result in results):
            raise SystemExit(1)
        return
    build_top8(
        limit=args.limit,
        tiles_dir=Path(args.tiles_dir),
        sites_dir=Path(args.sites_dir),
        half_size_m=args.half_size_m,
        stages=args.stage,
        manifest=Path(args.manifest),
        dry_run=args.dry_run,
        download_only=args.download_only,
        skip_download=args.skip_download,
    )


if __name__ == "__main__":
    main()
