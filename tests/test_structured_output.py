import unittest

from structured_output import parse_design_criteria_to_assets


class StructuredOutputTestCase(unittest.TestCase):
    def test_parse_two_assets_from_text(self):
        text = """
        Location: Port of Bunbury
        Asset name: Berth 5
        max point load 1000 kN
        max axle load 87.4 t
        max uniform distributor load 40 kPa
        max displacement size 68100 t

        Asset name: Berth 8
        max point load 2642 kN
        max axle load 87.4 t
        max uniform distributor load 40 kPa
        max displacement size 72000 t
        """
        out = parse_design_criteria_to_assets(text)
        self.assertEqual(out["locationName"], "Port of Bunbury")
        self.assertEqual(len(out["assets"]), 2)
        self.assertEqual(out["assets"][0]["name"], "Berth 5")
        self.assertEqual(len(out["assets"][0]["loadCapacities"]), 4)
        self.assertEqual(out["assets"][1]["name"], "Berth 8")

    def test_parse_with_fallback_asset(self):
        text = """
        max point load 900 kN
        max axle load 80 t
        """
        out = parse_design_criteria_to_assets(text)
        self.assertEqual(len(out["assets"]), 1)
        self.assertEqual(out["assets"][0]["name"], "Extracted Asset")
        self.assertEqual(len(out["assets"][0]["loadCapacities"]), 2)

    def test_empty_text_returns_warning(self):
        out = parse_design_criteria_to_assets("")
        self.assertEqual(out["assets"], [])
        self.assertGreaterEqual(len(out["warnings"]), 1)


if __name__ == "__main__":
    unittest.main()

