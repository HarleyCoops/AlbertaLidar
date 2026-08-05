import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def load_module(rel_path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Top8SiloPipelineTests(unittest.TestCase):
    def setUp(self):
        with open(ROOT / "data" / "sites_ranked.json", encoding="utf-8") as f:
            self.sites = json.load(f)

    def test_select_top_sites_uses_density_order_and_limit(self):
        top8 = load_module("pipeline/11_build_top8_silos.py", "top8_silos_select")

        selected = top8.select_top_sites(self.sites, limit=8)

        self.assertEqual(
            [site["site"] for site in selected],
            [
                "Paskapoo Slopes (Calgary)",
                "Fort Calgary (NWMP 1875)",
                "Fish Creek Park sites",
                "Nose Hill tipi rings (Calgary)",
                "Fort Whoop-Up",
                "Fort Macleod (NWMP 1874)",
                "Fort George (NWC, 1792)",
                "Buckingham House (HBC, 1792)",
            ],
        )

    def test_unique_tile_jobs_deduplicate_shared_frog_lake_tile(self):
        top8 = load_module("pipeline/11_build_top8_silos.py", "top8_silos_tiles")

        selected = top8.select_top_sites(self.sites, limit=8)
        jobs = top8.unique_tile_jobs(selected, ROOT / "sites" / "_tiles")

        self.assertEqual(len(jobs), 7)
        frog_lake = [job for job in jobs if "Frog_Lake_2024" in job["url"]]
        self.assertEqual(len(frog_lake), 1)
        self.assertEqual(
            frog_lake[0]["sites"],
            ["fort_george_nwc_1792", "buckingham_house_hbc_1792"],
        )
        self.assertEqual(
            Path(frog_lake[0]["path"]).name,
            "AB_ExistingLiDAR2026_20241015_NAD83CSRS_UTMZ12_1Km_E5150_N59680_CLASS.copc.laz",
        )

    def test_plan_site_jobs_uses_local_tiles_and_requested_stages(self):
        top8 = load_module("pipeline/11_build_top8_silos.py", "top8_silos_plan")

        selected = top8.select_top_sites(self.sites, limit=8)
        plans = top8.plan_site_jobs(
            selected,
            tiles_dir=ROOT / "sites" / "_tiles",
            half_size_m=300,
            stages=["slice", "detect"],
        )

        self.assertEqual(len(plans), 8)
        first = plans[0]
        self.assertEqual(first["slug"], "paskapoo_slopes_calgary")
        self.assertEqual(first["half_size_m"], 300)
        self.assertEqual(first["stages"], ["slice", "detect"])
        self.assertEqual(
            Path(first["tile_path"]).name,
            "AB_Calgary2020_20201003_NAD83CSRS_UTM11_1km_E6960_N56610_CLASS.copc.laz",
        )
        self.assertTrue(first["output_dir"].endswith("sites/paskapoo_slopes_calgary"))

    def test_single_site_worker_infers_fort_macleod_utm_zone_from_site_lon(self):
        silo = load_module("pipeline/09_build_silo.py", "single_site_silo")
        site = next(s for s in self.sites if s["site"] == "Fort Macleod (NWMP 1874)")

        epsg, zone = silo.epsg_for_site_or_tile(site, "pc_082H11NW37NW_20181026.copc.laz")

        self.assertEqual((epsg, zone), (2956, 12))

    def test_verify_site_outputs_reports_missing_and_complete_artifacts(self):
        top8 = load_module("pipeline/11_build_top8_silos.py", "top8_silos_verify")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plans = top8.plan_site_jobs(
                [self.sites[0]],
                tiles_dir=root / "tiles",
                sites_dir=root / "sites",
            )

            missing = top8.verify_site_outputs(plans)
            self.assertFalse(missing[0]["ok"])
            self.assertEqual(
                sorted(missing[0]["missing"]),
                sorted(top8.expected_site_outputs(plans[0])),
            )

            out = Path(plans[0]["output_dir"])
            out.mkdir(parents=True)
            for name in top8.expected_site_outputs(plans[0]):
                (out / name).write_text("artifact", encoding="utf-8")

            complete = top8.verify_site_outputs(plans)
            self.assertTrue(complete[0]["ok"])
            self.assertEqual(complete[0]["missing"], [])


if __name__ == "__main__":
    unittest.main()
