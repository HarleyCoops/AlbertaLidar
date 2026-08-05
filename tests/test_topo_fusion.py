import importlib.util
import unittest
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "pipeline" / "15_topo_fusion_scout.py"


def load_module():
    spec = importlib.util.spec_from_file_location("topo_fusion", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TopoFusionDerivationTests(unittest.TestCase):
    def test_creek_score_highlights_synthetic_trough(self):
        topo = load_module()
        y = np.linspace(-1, 1, 81, dtype=np.float32)
        x = np.linspace(-0.15, 0.15, 81, dtype=np.float32)
        dem = np.abs(y)[:, None] * 8 + x[None, :]

        rasters = topo.derive_landform_rasters(dem, 1.0)
        creek = rasters["creek_score"]

        center_band = creek[38:43, :].mean()
        shoulder_band = np.r_[creek[18:23, :].ravel(), creek[58:63, :].ravel()].mean()
        self.assertGreater(center_band, shoulder_band + 0.25)

    def test_ridge_score_highlights_synthetic_crest(self):
        topo = load_module()
        y = np.linspace(-1, 1, 81, dtype=np.float32)
        x = np.linspace(-0.15, 0.15, 81, dtype=np.float32)
        dem = -np.abs(y)[:, None] * 8 + x[None, :]

        rasters = topo.derive_landform_rasters(dem, 1.0)
        ridge = rasters["ridge_score"]

        center_band = ridge[38:43, :].mean()
        shoulder_band = np.r_[ridge[18:23, :].ravel(), ridge[58:63, :].ravel()].mean()
        self.assertGreater(center_band, shoulder_band + 0.25)


if __name__ == "__main__":
    unittest.main()
