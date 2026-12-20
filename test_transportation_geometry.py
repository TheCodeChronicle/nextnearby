import unittest
from publish_transportation_geometry import coordinate,normalize,geometry_snapshot
class GeometryTests(unittest.TestCase):
    def test_source_coordinates_and_shapes(self):
        p=[-78.8,35.6]
        self.assertEqual(normalize({"points":[p]},"multipoint"),{"type":"MultiPoint","coordinates":[p]})
        self.assertEqual(normalize({"paths":[[p,[-78.7,35.7]]]},"line")["type"],"MultiLineString")
    def test_malformed_and_projected_coordinates_rejected(self):
        for p in ([35.6,-78.8],[123456,456789],[True,35.6],[float("nan"),35.6]):
            with self.assertRaises(ValueError):coordinate(p)
        with self.assertRaises(ValueError):normalize({"paths":[[[-78.8,35.6]]]},"line")
    def test_missing_geometry_and_duplicate_tip(self):
        g=normalize({"points":[[-78.8,35.6]]},"multipoint")
        data=geometry_snapshot([{"tip":"R-1"}],[[{"tip":"R-1","layer":"multipoint","geometry":g}],[{"tip":"R-1","layer":"line","geometry":None}]],"2026-12-20")
        self.assertEqual(data["mapped_project_count"],1)
        self.assertEqual(data["missing_geometry_count"],1)
    def test_inventory_mismatch_rejected(self):
        with self.assertRaises(ValueError):geometry_snapshot([{"tip":"R-1"}],[[{"tip":"R-2","geometry":None}]],"2026-12-20")
