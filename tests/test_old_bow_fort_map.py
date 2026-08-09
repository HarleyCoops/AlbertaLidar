import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "pipeline" / "20_old_bow_fort_map.py"


def load_module():
    if not MODULE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("old_bow_fort_map", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OldBowFortMapTests(unittest.TestCase):
    def test_site_catalog_uses_verified_creek_anchor_and_preserves_historic_observation(self):
        sites = json.loads((ROOT / "data" / "sites_ranked.json").read_text(encoding="utf-8"))

        site = next((row for row in sites if row["site"] == "Old Bow Fort"), None)

        self.assertIsNotNone(site, "Old Bow Fort is not registered in the site catalog")
        self.assertAlmostEqual(site["lat"], 51.1427778, places=6)
        self.assertAlmostEqual(site["lon"], -114.9961111, places=6)
        self.assertEqual(site["coordinate_role"], "Old Fort Creek mouth search anchor")
        self.assertEqual(site["historic_observation"], [51.15, -115.072778])
        self.assertTrue(site["approx"])

    def test_stable_anomaly_mask_requires_recurrence_across_scales(self):
        mapper = load_module()
        self.assertIsNotNone(mapper, "Old Bow Fort map module is missing")
        lrms = np.zeros((3, 7, 7), dtype=np.float32)
        lrms[0, 3, 3] = -0.18
        lrms[1, 3, 3] = -0.16
        lrms[2, 1, 1] = -0.30

        stable = mapper.stable_anomaly_mask(lrms, threshold_m=0.12, min_scales=2)

        self.assertTrue(stable[3, 3])
        self.assertFalse(stable[1, 1])

    def test_paired_plate_keeps_shared_extent_and_evidence_colors_separate(self):
        mapper = load_module()
        self.assertIsNotNone(mapper, "Old Bow Fort map module is missing")
        yy, xx = np.mgrid[:80, :100]
        dem = (0.02 * xx + 0.01 * yy).astype(np.float32)
        stable = np.zeros_like(dem, dtype=bool)
        stable[29:33, 42:48] = True
        reconstruction = {
            "enclosure": [(35, 24), (64, 24), (64, 54), (35, 54), (35, 24)],
            "building_footprints": [
                [(39, 28), (47, 28), (47, 36), (39, 36), (39, 28)],
                [(52, 41), (61, 41), (61, 49), (52, 49), (52, 41)],
            ],
        }

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "paired.png"
            manifest = mapper.render_paired_plate(
                dem,
                stable,
                reconstruction,
                out,
                resolution_m=0.5,
                title="Old Bow Fort test plate",
            )

            image = np.asarray(Image.open(out).convert("RGB"))
            cyan = np.all(image == np.array([0, 229, 255]), axis=2)
            amber = np.all(image == np.array([255, 209, 102]), axis=2)
            self.assertTrue(cyan.any(), "evidence panel is missing cyan observations")
            self.assertTrue(amber.any(), "reconstruction panel is missing amber interpretation")
            self.assertEqual(manifest["left_extent_m"], manifest["right_extent_m"])
            self.assertEqual(manifest["coordinate_role"], "local metres from crop origin")

    def test_build_map_from_slice_preserves_candidate_and_modern_control(self):
        mapper = load_module()
        self.assertIsNotNone(mapper, "Old Bow Fort map module is missing")
        yy, xx = np.mgrid[0:25:0.5, 0:25:0.5]
        zz = 100 + 0.01 * xx - 0.35 * np.exp(-((xx - 13) ** 2 + (yy - 12) ** 2) / 3)
        xyz = np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()]).astype(np.float32)
        cls = np.full(len(xyz), 2, dtype=np.uint8)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "slice.npz"
            output = root / "old_bow.png"
            manifest_path = root / "old_bow.json"
            np.savez_compressed(
                source,
                xyz=xyz,
                cls=cls,
                origin=np.array([640000.0, 5667000.0]),
                epsg=np.int32(2955),
            )

            manifest = mapper.build_map_from_slice(
                source,
                output,
                manifest_path,
                crop_bounds_local=(0, 25, 0, 25),
                reconstruction={"enclosure": [], "building_footprints": []},
                resolution_m=0.5,
                coarse_scales_m=(3, 5, 7),
                threshold_m=0.08,
            )

            persisted = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertTrue(output.exists())
            self.assertEqual(manifest["source_crs"], "EPSG:2955")
            self.assertEqual(persisted["crop_origin_utm"], [640000.0, 5667000.0])
            self.assertGreater(persisted["ground_points"], 1000)
            self.assertEqual(persisted["status"], "leading candidate")
            self.assertIn("archaeological origin not confirmed", persisted["caveat"])
            self.assertEqual(persisted["modern_land_use_check"]["closest_campsite"], "F1")


if __name__ == "__main__":
    unittest.main()
