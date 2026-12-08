import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PackagingTests(unittest.TestCase):
    def test_package_data_is_declared(self):
        data = tomllib.loads((ROOT / "pyproject.toml").read_text())
        package_data = data["tool"]["setuptools"]["package-data"]["studio"]
        self.assertIn("schemas/*.json", package_data)
        self.assertIn("parameters/*.json", package_data)

    def test_runtime_data_files_exist(self):
        self.assertTrue((ROOT / "studio" / "schemas" / "production.schema.json").is_file())
        self.assertTrue((ROOT / "studio" / "schemas" / "assets.schema.json").is_file())
        self.assertTrue((ROOT / "studio" / "schemas" / "assisted_stage_input.schema.json").is_file())
        self.assertTrue((ROOT / "studio" / "schemas" / "assisted_stage_output.schema.json").is_file())
        self.assertTrue((ROOT / "studio" / "parameters" / "facial.json").is_file())

    def test_manifest_includes_data(self):
        manifest = (ROOT / "MANIFEST.in").read_text()
        self.assertIn("studio/schemas", manifest)
        self.assertIn("studio/parameters", manifest)


if __name__ == "__main__":
    unittest.main()