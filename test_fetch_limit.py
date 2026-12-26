import io
import unittest
from unittest.mock import patch
import scrape


class FetchBounds(unittest.TestCase):
    def test_exact_limit(self):
        self.assertEqual(scrape._bounded(io.BytesIO(b"abc"), 3), b"abc")

    def test_excess(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            scrape._bounded(io.BytesIO(b"abcd"), 3)

    def test_header_early_rejection(self):
        response = io.BytesIO(b"a")
        response.headers = {"Content-Length": "100"}
        with self.assertRaises(ValueError):
            scrape._bounded(response, 3)
        self.assertEqual(response.tell(), 0)

    def test_inaccurate_and_malformed_headers(self):
        for declared in ("1", "invalid"):
            response = io.BytesIO(b"abcd")
            response.headers = {"Content-Length": declared}
            with self.assertRaises(ValueError):
                scrape._bounded(response, 3)

    def test_chunked_read(self):
        class ShortReads(io.BytesIO):
            def read(self, n):
                return super().read(min(n, 2))
        self.assertEqual(scrape._bounded(ShortReads(b"abcde"), 5), b"abcde")

    def test_default_config(self):
        with patch.object(scrape, "MAX_FETCH_BYTES", 2):
            with self.assertRaises(ValueError):
                scrape._bounded(io.BytesIO(b"abc"))

    def test_invalid_limit(self):
        for limit in (0, -1, "3"):
            with self.assertRaises(ValueError):
                scrape._bounded(io.BytesIO(b""), limit)

if __name__ == "__main__":
    unittest.main()
