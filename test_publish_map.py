import unittest
from publish_map import coordinates

class MapTests(unittest.TestCase):
    def test_reported_coordinates(self):
        self.assertEqual(coordinates({"lat":"35.6","lon":-78.8}), [35.6,-78.8])
    def test_missing_or_invalid(self):
        for p in ({}, {"lat":None,"lon":-78}, {"lat":True,"lon":-78}, {"lat":float("nan"),"lon":-78}, {"lat":0,"lon":0}, {"lat":35,"lon":78}):
            with self.subTest(p=p):
                self.assertIsNone(coordinates(p))

if __name__ == "__main__":
    unittest.main()

class BusinessLocationTests(unittest.TestCase):
    def test_location_evidence(self):
        from publish_map import business_point
        from datetime import date
        point = dict(coordinates=[35.6,-78.7],coordinate_source="https://example.org",location_checked="2026-12-17")
        self.assertIsNone(business_point(point,date(2026,12,16)))
        self.assertEqual(business_point(point,date(2026,12,17)),point["coordinates"])
        with self.assertRaises(ValueError):
            business_point(dict(point,coordinates=[0,0]),date(2026,12,17))
        with self.assertRaises(ValueError):
            business_point(dict(point,coordinate_source=""),date(2026,12,17))
