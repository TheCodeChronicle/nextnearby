import copy
import json
import unittest
from pathlib import Path
from validate_regions import validate, unique_object

class GeographyTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("regions.json").read_text(), object_pairs_hook=unique_object)

    def test_current_catalog(self):
        self.assertEqual(validate(self.data), [])

    def test_duplicate_json_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}', object_pairs_hook=unique_object)

    def test_duplicate_membership(self):
        r = self.data["regions"][0]
        r["place_ids"].append(r["place_ids"][0])
        self.assertTrue(any("duplicate membership" in x for x in validate(self.data)))

    def test_unknown_place(self):
        self.data["regions"][0]["place_ids"].append("nc-nonexistent")
        self.assertTrue(any("unknown place" in x for x in validate(self.data)))

    def test_missing_reverse_membership(self):
        r = self.data["regions"][0]
        p = self.data["places"][r["place_ids"][0]]
        p["regions"].remove(r["id"])
        self.assertTrue(any("reverse membership" in x for x in validate(self.data)))

    def test_invalid_primary_county(self):
        self.data["places"][next(iter(self.data["places"]))]["primary_county"] = "Invalid"
        self.assertTrue(any("primary county missing" in x for x in validate(self.data)))

    def test_invalid_boundary_county(self):
        self.data["regions"][0]["additional_boundary_counties"].append("Invalid")
        self.assertTrue(any("boundary county mismatch" in x for x in validate(self.data)))

    def test_shared_mebane_record(self):
        self.assertEqual(set(self.data["places"]["nc-mebane"]["counties"]), {"Alamance", "Orange"})
        self.assertIn("nc-mebane", self.data["places"]["nc-mebane"]["regions"])
        self.assertIn("nc-triad", self.data["places"]["nc-mebane"]["regions"])

if __name__ == "__main__":
    unittest.main()
