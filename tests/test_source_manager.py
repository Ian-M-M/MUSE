import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from config_downloader import DownloadConfig
from source_manager import SourceManager


class SourceManagerTests(unittest.TestCase):
    def make_manager(self, destination):
        config = DownloadConfig(
            excel_file="songs.xlsx",
            destination_folder=destination,
            name_col=0,
            link_col=3,
        )
        return SourceManager(config)

    def test_routes_supported_hosts_to_sheet_folder(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = self.make_manager(tmpdir)

            with patch.object(manager.downloader, "download_youtube") as download_youtube:
                manager.route_and_download(
                    "https://music.youtube.com/watch?v=abc",
                    "Song",
                    "Tense: Boss",
                )

            target_folder = Path(tmpdir) / "Tense Boss"
            self.assertTrue(target_folder.exists())
            self.assertEqual(download_youtube.call_args.args[2], str(target_folder))

    def test_rejects_hosts_that_only_contain_supported_names(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = self.make_manager(tmpdir)

            with self.assertRaisesRegex(ValueError, "Source not supported"):
                manager.route_and_download(
                    "https://notspotify.com/playlist/example",
                    None,
                    "Travel",
                )


if __name__ == "__main__":
    unittest.main()
