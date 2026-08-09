import copy
import importlib.util
import json
import unittest
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "pipeline" / "21_old_bow_fort_atlas.py"
EVIDENCE_PATH = ROOT / "data" / "old_bow_fort_evidence.json"


def load_module():
    if not MODULE_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("old_bow_fort_atlas", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class OldBowFortAtlasEvidenceTests(unittest.TestCase):
    def test_dms_conversion_preserves_western_longitude(self):
        atlas = load_module()
        self.assertIsNotNone(atlas, "Old Bow Fort atlas module is missing")

        longitude = atlas.dms_to_decimal(114, 59, 41, "W")

        self.assertAlmostEqual(longitude, -114.9947222222, places=9)

    def test_nesbitt_reported_coordinate_converges_on_f1(self):
        atlas = load_module()
        self.assertIsNotNone(atlas, "Old Bow Fort atlas module is missing")
        self.assertTrue(EVIDENCE_PATH.exists(), "Old Bow Fort evidence manifest is missing")

        evidence = atlas.load_evidence(EVIDENCE_PATH)

        self.assertEqual(round(evidence["coordinates"]["nesbitt_to_f1_m"]), 13)
        self.assertAlmostEqual(evidence["coordinates"]["palliser_final_to_f1_km"], 5.53, places=2)
        self.assertAlmostEqual(evidence["coordinates"]["palliser_individual_to_f1_km"], 9.74, places=2)
        self.assertEqual(evidence["verdict"]["status"], "leading candidate")

    def test_manifest_rejects_unqualified_nesbitt_claim(self):
        atlas = load_module()
        self.assertIsNotNone(atlas, "Old Bow Fort atlas module is missing")
        evidence = json.loads(EVIDENCE_PATH.read_text(encoding="utf-8"))
        evidence = copy.deepcopy(evidence)
        evidence["coordinates"]["nesbitt_reported"]["qualification"] = (
            "confirmed excavation coordinate"
        )

        with self.assertRaisesRegex(ValueError, "owner's research notes"):
            atlas.validate_evidence(evidence)

    def test_manifest_has_exact_canonical_source_ids(self):
        atlas = load_module()
        self.assertIsNotNone(atlas, "Old Bow Fort atlas module is missing")
        evidence = atlas.load_evidence(EVIDENCE_PATH)
        source_ids = {source["id"] for source in evidence["sources"]}

        self.assertTrue(
            {
                "1eh0onu0yUnxspN_xa92huE2vIUlDAxzt",
                "1oT3arypAxobzaZwtKRSE4hrxBKtfZbug",
                "1Y6aKGNQenc3dyipSp3j38WYuXuna0Bp3",
                "1fZYvLF9IFfuxifizir4Bi9AnhJ9q0lp7",
                "18iGngBPVqz0ph1jezJ9qj3DoF4cg4bj3fOeHDikOnZU",
            }.issubset(source_ids)
        )

    def test_archival_assets_are_inspected_and_traceable(self):
        atlas = load_module()
        self.assertIsNotNone(atlas, "Old Bow Fort atlas module is missing")
        evidence = atlas.load_evidence(EVIDENCE_PATH)

        for role in (
            "palliser_coordinate",
            "hector_arrival",
            "hector_departure",
            "macleod_description",
        ):
            asset = evidence["archival_assets"][role]
            self.assertIn(asset["display_mode"], {"crop", "transcription"})
            if asset["display_mode"] == "crop":
                self.assertTrue((ROOT / asset["path"]).is_file())
            else:
                self.assertGreaterEqual(len(asset["transcription"]), 20)
            self.assertEqual(asset["inspection_status"], "page-confirmed")
            self.assertTrue(asset["source_id"])
            self.assertTrue(asset["page"])
            self.assertTrue(asset["rights"])

        provenance_path = ROOT / "docs" / "images" / "sources" / "old_bow_fort" / "provenance.json"
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        self.assertEqual(set(provenance), set(evidence["archival_assets"]))

    def test_build_atlas_emits_five_nonblank_artifacts(self):
        atlas = load_module()
        self.assertIsNotNone(atlas, "Old Bow Fort atlas module is missing")

        with self.subTest("render atlas"):
            import tempfile

            with tempfile.TemporaryDirectory() as tmp:
                records = atlas.build_atlas(ROOT, output_root=Path(tmp))
                self.assertEqual(
                    {record["role"] for record in records},
                    {"hero", "coordinates", "archaeology", "chronology", "modern_control"},
                )
                for record in records:
                    image = np.asarray(Image.open(record["path"]).convert("RGB"))
                    self.assertGreaterEqual(image.shape[1], 1800)
                    self.assertGreater(image.std(), 12)
                    self.assertIn("archaeological origin not confirmed", record["caveat"])


if __name__ == "__main__":
    unittest.main()
