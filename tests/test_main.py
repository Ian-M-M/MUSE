import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from config_downloader import create_configuration
from main import extract_excel_data, normalize_url_for_dedupe


class ExtractExcelDataTests(unittest.TestCase):
    def write_workbook(self):
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Travel"
        sheet.append(["Name", "Unused", "Unused", "Link"])
        sheet.append(["First", None, None, "https://youtu.be/video-one?utm_source=newsletter"])
        sheet.append(["Duplicate", None, None, "https://youtu.be/video-one?utm_campaign=again"])
        sheet.append(["Spotify", None, None, "Open playlist"])
        sheet["D4"].hyperlink = "https://open.spotify.com/playlist/abc123?si=tracking"
        sheet.append(["Invalid", None, None, "not a url"])

        tmpdir = tempfile.TemporaryDirectory()
        path = Path(tmpdir.name) / "songs.xlsx"
        workbook.save(path)
        workbook.close()
        return tmpdir, path

    def test_extract_excel_data_reads_hyperlinks_and_skips_duplicates(self):
        tmpdir, path = self.write_workbook()
        self.addCleanup(tmpdir.cleanup)

        config = create_configuration(str(path), "downloads", 0, 3, "192", 1)
        tasks = extract_excel_data(config)

        self.assertEqual(tasks, [
            ("https://youtu.be/video-one?utm_source=newsletter", "First", "Travel"),
            ("https://open.spotify.com/playlist/abc123?si=tracking", "Spotify", "Travel"),
        ])

    def test_extract_excel_data_allows_missing_name_column(self):
        tmpdir, path = self.write_workbook()
        self.addCleanup(tmpdir.cleanup)

        config = create_configuration(str(path), "downloads", 8, 3, "192", 1)
        tasks = extract_excel_data(config)

        self.assertEqual(tasks[0], ("https://youtu.be/video-one?utm_source=newsletter", None, "Travel"))

    def test_negative_column_index_returns_none(self):
        tmpdir, path = self.write_workbook()
        self.addCleanup(tmpdir.cleanup)

        config = create_configuration(str(path), "downloads", -1, 3, "192", 1)

        self.assertIsNone(extract_excel_data(config))

    def test_normalize_url_for_dedupe_removes_tracking_params(self):
        self.assertEqual(
            normalize_url_for_dedupe("HTTPS://Open.Spotify.com/playlist/abc/?si=123&utm_source=x"),
            "https://open.spotify.com/playlist/abc",
        )


if __name__ == "__main__":
    unittest.main()
