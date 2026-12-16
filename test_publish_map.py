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
