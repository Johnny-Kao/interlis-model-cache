import unittest
import tempfile
from pathlib import Path
from scripts.sync_indexes import check, validate_xml, archive_check, archive_path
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
        self.assertEqual(a["bytes"], len(XML))
        self.assertNotIn("etag", a)
        self.assertEqual(report["status"], "changed")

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

    def test_missing_optional_site_index(self):
        for previous in ({}, {"sha256": "old"}):
            with self.subTest(previous=previous):
                a, report = check("https://example.invalid/ilisite.xml", "ilisite.xml",
                                  previous, lambda *_: (404, {}, b""), lambda _: self.fail())
                self.assertEqual(a, previous)
                self.assertEqual(report["status"], "optional_missing")
                self.assertEqual(report["attempts"], 1)

    def test_missing_required_model_index(self):
        _, report = check(URL, NAME, {}, lambda *_: (404, {}, b""), lambda _: self.fail())
        self.assertEqual(report["status"], "unavailable")

    def test_optional_site_server_failure_is_not_missing(self):
        _, report = check("https://example.invalid/ilisite.xml", "ilisite.xml",
                          {}, lambda *_: (503, {}, b""), lambda _: None)
        self.assertEqual(report["status"], "unavailable")
        self.assertEqual(report["attempts"], 4)

    def test_optional_site_missing_with_no_store(self):
        a, report = check("https://example.invalid/ilisite.xml", "ilisite.xml",
                          {"sha256": "old"}, lambda *_: (404, {"Cache-Control": "no-store"}, b""))
        self.assertEqual(a, {"sha256": "old"})
        self.assertEqual(report["status"], "optional_missing")

    def test_optional_site_recovers(self):
        xml = b'<TRANSFER><HEADERSECTION><MODELS><MODEL NAME="IliSite09"/></MODELS></HEADERSECTION><DATASECTION/></TRANSFER>'
        _, report = check("https://example.invalid/ilisite.xml", "ilisite.xml",
                          {}, lambda *_: (200, {}, xml))
        self.assertEqual(report["status"], "changed")

    def test_archive_bootstrap_ignores_orphan_validators(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def fetch(url, prior):
                self.assertEqual(prior, {})
                return 200, {"Cache-Control": "no-store", "ETag": "tag"}, XML
            a, report = archive_check("https://example.invalid/", NAME,
                                      {"sha256": "old", "etag": "old"}, root, fetch)
            self.assertTrue(report["archive_available"])
            self.assertEqual(archive_path(root, "https://example.invalid/", NAME).read_bytes(), XML)
            self.assertNotIn("etag", a)

    def test_archive_private_index_and_304(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = "https://example.invalid/"
            a, report = archive_check(base, NAME, {}, root,
                                      lambda *_: (200, {"Cache-Control": "private"}, XML))
            self.assertTrue(report["archive_available"])
            self.assertNotIn("etag", a)
            b, report = archive_check(base, NAME, a, root,
                                      lambda *_: (200, {}, XML))
            self.assertEqual(a, b)
            self.assertTrue(report["archive_available"])

    def test_archive_preserves_last_good_on_invalid_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = "https://example.invalid/"
            a, _ = archive_check(base, NAME, {}, root, lambda *_: (200, {"ETag": "tag"}, XML))
            b, report = archive_check(base, NAME, a, root, lambda *_: (200, {}, b"<html/>"))
            self.assertEqual(a, b)
            self.assertEqual(report["status"], "stale")
            self.assertTrue(report["archive_available"])
            self.assertEqual(archive_path(root, base, NAME).read_bytes(), XML)

if __name__ == "__main__":
    unittest.main()
