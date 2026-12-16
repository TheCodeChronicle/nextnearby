import unittest
from expansion_classification import classify, normalize_jurisdiction

class ClassificationTests(unittest.TestCase):
    def test_aliases(self):
        for raw in ["CITY OF FAYETTEVILLE"," City of Fayetteville ","Fayetteville"]:
            self.assertEqual(normalize_jurisdiction(raw),"Fayetteville")
        self.assertEqual(normalize_jurisdiction("Town of Hope Mills"),"Hope Mills")
        self.assertEqual(normalize_jurisdiction("Eastover "),"Eastover")
    def test_county_not_city(self):
        self.assertNotEqual(normalize_jurisdiction("County"),"Fayetteville")
        self.assertNotEqual(normalize_jurisdiction("Unincorporated"),normalize_jurisdiction("County"))
    def test_unknown(self):
        self.assertIsNone(normalize_jurisdiction("Unknown"))
        self.assertIsNone(normalize_jurisdiction(None))
    def test_codes_never_imply_opening(self):
        for code in ["F ","f","P",None]:
            r=classify({"STATUS":code,"TYPE":"SDR","JURISDICTION":"Fayetteville"})
            self.assertFalse(r["opening_verified"])
            self.assertFalse(r["publication_allowed"])
            self.assertEqual(r["stage"],"unverified")
if __name__=="__main__":
    unittest.main()
