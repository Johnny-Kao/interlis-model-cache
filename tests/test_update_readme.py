import unittest
from scripts.update_readme import status_block, replace_status, START, END

class ReadmeStatusTests(unittest.TestCase):
    def setUp(self):
        self.config = {"repositories": [{"url": "https://example.invalid/"}]}
        self.report = [
            {"url": "https://example.invalid/ilimodels.xml", "index": "ilimodels.xml",
             "status": "stale", "archive_available": True},
            {"url": "https://example.invalid/ilisite.xml", "index": "ilisite.xml",
             "status": "optional_missing", "archive_available": False},
        ]

    def test_reachable_and_archived_are_distinct(self):
        block = status_block(self.report, self.config, "2026-12-15 16:41 UTC", "123")
        self.assertIn("| 0/1 | 1/2 | 0 |", block)
        self.assertIn("actions/runs/123", block)

    def test_missing_archive(self):
        self.report[0].update(status="unavailable", archive_available=False)
        self.assertIn("| 0/1 | 0/2 | 1 |",
                      status_block(self.report, self.config, "time", "123"))

    def test_incomplete_report_rejected(self):
        with self.assertRaises(ValueError):
            status_block(self.report[:1], self.config, "time", "123")

    def test_only_marked_region_replaced(self):
        self.assertEqual(replace_status("before\n" + START + "\nold\n" + END + "\nafter",
                                        START + "\nnew\n" + END),
                         "before\n" + START + "\nnew\n" + END + "\nafter")

    def test_missing_markers_rejected(self):
        with self.assertRaises(ValueError):
            replace_status("unmarked", "new")
