import unittest
from scripts.sync_indexes import check, validate_xml
XML = b'<TRANSFER><HEADERSECTION><MODELS><MODEL NAME="IliRepository09"/></MODELS></HEADERSECTION><DATASECTION/></TRANSFER>'
NAME = "ilimodels.xml"
URL = "https://example.invalid/ilimodels.xml"

class SyncTests(unittest.TestCase):
    def test_change_then_304(self):
        a, report = check(URL, NAME, {}, lambda *_: (200, {"ETag": '"1"'}, XML))
        self.assertEqual(report["status"], "changed")
        self.assertEqual(a["etag"], '"1"')
        b, report = check(URL, NAME, a, lambda *_: (304, {}, b""))
        self.assertEqual(a, b)
        self.assertEqual(report["status"], "unchanged")

    def test_same_body_no_commit(self):
        a, _ = check(URL, NAME, {}, lambda *_: (200, {"ETag": '"1"'}, XML))
        b, report = check(URL, NAME, a, lambda *_: (200, {"ETag": '"2"'}, XML))
        self.assertEqual(a, b)
        self.assertEqual(report["status"], "unchanged")

    def test_retry_then_preserve(self):
        a = {"sha256": "old"}
        calls = []
        def fetch(*_):
            calls.append(1)
            return 503, {}, b""
        b, report = check(URL, NAME, a, fetch, lambda _: None)
        self.assertEqual(len(calls), 4)
        self.assertEqual(a, b)
        self.assertEqual(report["status"], "stale")

    def test_403_not_retried(self):
        _, report = check(URL, NAME, {}, lambda *_: (403, {}, b""), lambda _: self.fail())
        self.assertEqual(report["attempts"], 1)
        self.assertEqual(report["status"], "unavailable")

    def test_no_store(self):
        a, report = check(URL, NAME, {"sha256": "old"}, lambda *_: (200, {"Cache-Control": "no-store"}, XML))
        self.assertEqual(a, {})
        self.assertEqual(report["status"], "checked_not_cached")

    def test_invalid_xml(self):
        a, report = check(URL, NAME, {"sha256": "old"}, lambda *_: (200, {}, b"<html/>"))
        self.assertEqual(a, {"sha256": "old"})
        self.assertEqual(report["status"], "stale")

    def test_retry_after_deferred(self):
        _, report = check(URL, NAME, {}, lambda *_: (429, {"Retry-After": "3600"}, b""), lambda _: self.fail())
        self.assertEqual(report["attempts"], 1)

    def test_wrong_index_and_dtd(self):
        with self.assertRaises(ValueError):
            validate_xml(XML, "ilisite.xml")
        with self.assertRaises(ValueError):
            validate_xml(b"<!DOCTYPE x><TRANSFER/>", NAME)

if __name__ == "__main__":
    unittest.main()
