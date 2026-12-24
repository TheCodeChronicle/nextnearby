import unittest
from johnston_source_discovery import discover
class DiscoveryTests(unittest.TestCase):
    def test_nested_layers(self):
        def read(url):
            if "/data?" in url:
                return {"operationalLayers":[{"title":"Group","layers":[{"title":"Development","url":"https://example.invalid/FeatureServer/0"}]}]}
            return {"type":"Web Map","access":"public","title":"Test"}
        result=discover(read)
        self.assertEqual(len(result["layers"]),2)
        self.assertFalse(result["publication_allowed"])
    def test_private_map_rejected(self):
        with self.assertRaises(ValueError):
            discover(lambda url:{"type":"Web Map","access":"private"})
    def test_empty_map_rejected(self):
        def read(url):
            return {} if "/data?" in url else {"type":"Web Map","access":"public"}
        with self.assertRaises(ValueError):
            discover(read)
