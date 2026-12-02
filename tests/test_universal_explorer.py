"""Unit tests for the upgraded multi-shape detector, universal explorer helpers,
and FastAPI / MCP service core."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from server import core
from server.app import app

ROOT = Path(__file__).resolve().parents[1]


def _load(rel_path: str, mod_name: str):
    spec = importlib.util.spec_from_file_location(mod_name, ROOT / rel_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class UniversalExplorerAndDetectorTests(unittest.TestCase):
    def test_detector_scores_circularity_rectangularity_and_compounds(self):
        det = _load("pipeline/06_disturbance_detector.py", "det06_test")
        res = 0.25
        yy, xx = np.mgrid[0:240, 0:240].astype(np.float32) * res
        dem = np.full_like(xx, 500.0)
        # Plant a row of 3 rectangular cellar pits inside a 30m box
        for cx in (18.0, 26.0, 34.0):
            mask = (np.abs(xx - cx) <= 1.5) & (np.abs(yy - 25.0) <= 1.25)
            dem[mask] -= 0.35

        pits = det.detect_from_dem(dem, res, origin=(515000.0, 5968000.0), pit_depth=0.12)
        self.assertGreaterEqual(len(pits), 3)
        for p in pits:
            self.assertIn("circularity", p)
            self.assertIn("rectangularity", p)
            self.assertIn("shape_class", p)
            self.assertGreaterEqual(p["rectangularity"], 0.65)

        compounds = det.cluster_rectilinear_compounds(pits, box_m=30.0, min_pits=3)
        self.assertEqual(len(compounds), 1)
        self.assertEqual(compounds[0]["pit_count"], 3)
        self.assertGreater(compounds[0]["row_alignment"], 0.8)

    def test_ring_detector_finds_synthetic_stone_circle(self):
        det = _load("pipeline/06_disturbance_detector.py", "det06_ring_test")
        res = 0.25
        yy, xx = np.mgrid[0:220, 0:220].astype(np.float32) * res
        dem = 1100.0 + 0.005 * xx
        r = np.hypot(xx - 27.5, yy - 27.5)
        dem += 0.14 * np.exp(-((r - 4.0) ** 2) / 0.22)

        rings = det.detect_rings(dem, res, origin=(696000.0, 5661000.0), radii_m=(3.2, 4.0, 5.0))
        self.assertGreaterEqual(len(rings), 1)
        top = rings[0]
        self.assertAlmostEqual(top["radius_m"], 4.0, places=1)
        self.assertLess(abs(top["local"][0] - 27.5), 1.2)
        self.assertLess(abs(top["local"][1] - 27.5), 1.2)

    def test_wgs84_drape_png_writes_valid_rgba_and_bounds(self):
        uni = _load("pipeline/22_universal_explorer.py", "uni22_test")
        rgb = np.ones((64, 64, 3), dtype=np.float32) * 0.5
        valid = np.ones((64, 64), dtype=bool)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "drape.png"
            bounds = uni._save_wgs84_drape_png(rgb, valid, (629000.0, 630000.0, 5682000.0, 5683000.0), 2955, out)
            self.assertTrue(out.is_file())
            self.assertEqual(len(bounds), 4)
            self.assertLess(bounds[0], bounds[2])
            self.assertLess(bounds[1], bounds[3])
            with Image.open(out) as im:
                self.assertEqual(im.mode, "RGBA")
                arr = np.asarray(im)
                self.assertGreater(arr[:, :, 3].mean(), 200)

    def test_geocode_handles_coordinates_borden_and_documented_sites(self):
        c1 = core.geocode_query("51.28042, -115.14481")
        self.assertEqual(len(c1["results"]), 1)
        self.assertAlmostEqual(c1["results"][0]["lat"], 51.28042, places=5)
        self.assertAlmostEqual(c1["results"][0]["lon"], -115.14481, places=5)

        # Positive western longitude convenience shorthand ("51.28042, 115.14481")
        c2 = core.geocode_query("51.28042, 115.14481")
        self.assertAlmostEqual(c2["results"][0]["lon"], -115.14481, places=5)

        b1 = core.geocode_query("EePf-1")
        self.assertEqual(b1["results"][0]["kind"], "borden_block")
        self.assertIn("EePf", b1["results"][0]["name"])

        s1 = core.geocode_query("Buckingham")
        self.assertTrue(any("Buckingham" in r["name"] for r in s1["results"]))

    def test_fastapi_routes_respond_cleanly(self):
        client = TestClient(app)
        r_health = client.get("/health")
        self.assertEqual(r_health.status_code, 200)
        self.assertTrue(r_health.json()["ok"])

        r_presets = client.get("/v1/presets")
        self.assertEqual(r_presets.status_code, 200)
        preset_ids = {p["id"] for p in r_presets.json()}
        self.assertIn("ghost_envelope", preset_ids)
        self.assertIn("ghost_crossing", preset_ids)

        r_silos = client.get("/v1/silos")
        self.assertEqual(r_silos.status_code, 200)
        self.assertGreaterEqual(len(r_silos.json()), 5)


if __name__ == "__main__":
    unittest.main()
