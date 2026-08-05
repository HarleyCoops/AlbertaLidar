"""Smoke tests for server/core.py — the shared engine under the REST API and
MCP server. Network-dependent functions (hrdem_lookup, find_coverage,
start_analysis) are exercised by the live smoke test, not here."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import core


def test_borden_code_cluny_anchor():
    out = core.borden_code(50.77425, -112.83845)
    assert out["borden_block"] == "EePf"
    b = out["block_bounds"]
    assert b["west"] < -112.83845 < b["east"]
    assert b["south"] < 50.77425 < b["north"]


def test_resolve_slug_fuzzy():
    assert core.resolve_slug("cluny") == "cluny_fortified_village"
    assert core.resolve_slug("Cluny Fortified Village") == "cluny_fortified_village"


def test_list_sites_schema():
    sites = core.list_sites()
    assert len(sites) >= 20
    cluny = next(s for s in sites if s["slug"] == "cluny_fortified_village")
    assert cluny["has_silo"] is True
    assert abs(cluny["lat"] - 50.77425) < 1e-6
    assert cluny["approx"] is True


def test_get_site_artifacts():
    out = core.get_site("cluny")
    assert out["slug"] == "cluny_fortified_village"
    assert "dtm_annotated.png" in out["artifacts"]
    assert out["silo"]["points"] > 1_000_000


def test_detect_param_override():
    out = core.detect("cluny", pit_depth_m=0.30, min_area_m2=8, max_area_m2=60)
    assert out["params"]["pit_depth_m"] == 0.30
    assert out["n_detections"] >= 1
    assert all(d["depth_m"] >= 0.30 for d in out["detections"])
