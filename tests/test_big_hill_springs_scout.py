import importlib.util
import tempfile
import unittest
from pathlib import Path

import laspy
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "pipeline" / "19_big_hill_springs_scout.py"


def load_module():
    if not MODULE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("big_hill_springs_scout", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BigHillSpringsScoutTests(unittest.TestCase):
    def test_derive_terrain_products_highlights_synthetic_trough(self):
        scout = load_module()
        self.assertIsNotNone(scout, "Big Hill Springs scout module is missing")
        x = np.linspace(-1, 1, 121, dtype=np.float32)
        dem = np.abs(x)[None, :] * 6 + np.zeros((121, 1), dtype=np.float32)

        products = scout.derive_terrain_products(dem, 1.0)

        center = products["drainage_score"][:, 58:63].mean()
        shoulders = np.r_[
            products["drainage_score"][:, 8:13].ravel(),
            products["drainage_score"][:, 108:113].ravel(),
        ].mean()
        self.assertGreater(center, shoulders + 0.25)

    def test_public_payload_rejects_protected_site_coordinates_recursively(self):
        scout = load_module()
        self.assertIsNotNone(scout, "Big Hill Springs scout module is missing")

        with self.assertRaises(ValueError):
            scout.validate_public_payload(
                {"context": {"protected_site_coordinates": [1, 2]}}
            )

    def test_stream_crop_filters_bounds_and_noise(self):
        scout = load_module()
        self.assertIsNotNone(scout, "Big Hill Springs scout module is missing")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "first.las"
            second = root / "second.las"
            self._write_las(
                first,
                [
                    (10.0, 10.0, 100.0, 2),
                    (11.0, 11.0, 101.0, 7),
                    (30.0, 30.0, 102.0, 2),
                ],
            )
            self._write_las(
                second,
                [
                    (12.0, 12.0, 103.0, 5),
                    (13.0, 13.0, 104.0, 18),
                ],
            )

            crop = scout.stream_crop([first, second], (5.0, 20.0, 5.0, 20.0))

            self.assertEqual(crop["xyz"].shape, (2, 3))
            self.assertEqual(crop["classification"].tolist(), [2, 5])
            self.assertEqual(crop["source_point_counts"], [3, 2])

    def test_make_dem_uses_ground_returns_and_fills_empty_cells(self):
        scout = load_module()
        self.assertIsNotNone(scout, "Big Hill Springs scout module is missing")
        xyz = np.array(
            [
                [0.2, 0.2, 10.0],
                [0.4, 0.4, 12.0],
                [1.2, 0.2, 20.0],
                [1.2, 1.2, 99.0],
            ],
            dtype=np.float32,
        )
        classification = np.array([2, 2, 2, 5], dtype=np.uint8)

        dem, observed = scout.make_dem(
            xyz,
            classification,
            bounds=(0.0, 2.0, 0.0, 2.0),
            resolution_m=1.0,
        )

        self.assertEqual(dem.shape, (2, 2))
        self.assertEqual(observed.sum(), 2)
        self.assertAlmostEqual(float(dem[0, 0]), 12.0)
        self.assertTrue(np.isfinite(dem).all())

    def test_build_public_manifest_uses_only_park_level_location(self):
        scout = load_module()
        self.assertIsNotNone(scout, "Big Hill Springs scout module is missing")

        manifest = scout.build_public_manifest(
            tile_records=[{"name": "tile.laz", "url": "https://example/tile.laz"}],
            point_count=123,
            ground_count=45,
            resolution_m=0.5,
            image_paths=["docs/images/hero.png"],
        )

        scout.validate_public_payload(manifest)
        self.assertEqual(
            manifest["location"]["coordinate_role"],
            "public park entrance",
        )
        self.assertNotIn("archaeological_sites", manifest)
        self.assertIn("source_notes", manifest)

    @staticmethod
    def _write_las(path, rows):
        header = laspy.LasHeader(point_format=6, version="1.4")
        header.scales = np.array([0.01, 0.01, 0.01])
        las = laspy.LasData(header)
        las.x = np.array([row[0] for row in rows])
        las.y = np.array([row[1] for row in rows])
        las.z = np.array([row[2] for row in rows])
        las.classification = np.array([row[3] for row in rows], dtype=np.uint8)
        las.intensity = np.arange(100, 100 + len(rows), dtype=np.uint16)
        las.write(path)


if __name__ == "__main__":
    unittest.main()
