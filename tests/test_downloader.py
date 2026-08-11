import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from config_downloader import DownloadConfig
from downloader import Downloader
from yt_dlp.utils import DownloadError


class DownloaderTests(unittest.TestCase):
    def make_config(self):
        return DownloadConfig(
            excel_file="songs.xlsx",
            destination_folder="downloads",
            name_col=0,
            link_col=3,
            audio_quality="192",
        )

    def test_spotify_command_uses_current_python_and_supported_output_ext(self):
        config = self.make_config()

        with patch("downloader.shutil.which", return_value=None), \
                patch("downloader.sys.executable", "/venv/bin/python"), \
                patch("downloader.subprocess.run") as run:
            Downloader().download_spotify(
                "https://open.spotify.com/playlist/example",
                None,
                "out/Travel",
                config,
            )

        command = run.call_args.args[0]
        self.assertEqual(command[:4], ["/venv/bin/python", "-m", "spotdl", "download"])
        self.assertIn("--audio", command)
        self.assertEqual(command[command.index("--audio") + 1], "youtube")
        self.assertIn("--bitrate", command)
        self.assertEqual(command[command.index("--bitrate") + 1], "192k")
        output_template = command[command.index("--output") + 1]
        self.assertEqual(output_template, "out/Travel/{artist} - {title}.{output-ext}")

    def test_spotify_error_includes_stdout_when_stderr_is_empty(self):
        config = self.make_config()
        error = subprocess.CalledProcessError(
            returncode=2,
            cmd=["spotdl"],
            output="stdout failure details",
            stderr="",
        )

        with patch("downloader.shutil.which", return_value="/bin/spotdl"), \
                patch("downloader.subprocess.run", side_effect=error):
            with self.assertRaisesRegex(RuntimeError, "stdout failure details"):
                Downloader().download_spotify(
                    "https://open.spotify.com/playlist/example",
                    None,
                    "out/Travel",
                    config,
                )

    def test_youtube_nonzero_return_code_raises(self):
        config = self.make_config()

        with patch("downloader.yt_dlp.YoutubeDL") as youtube_dl:
            ydl = youtube_dl.return_value.__enter__.return_value
            ydl.download.return_value = 1

            with self.assertRaisesRegex(RuntimeError, "yt-dlp exited with status 1"):
                Downloader().download_youtube(
                    "https://www.youtube.com/watch?v=example",
                    "Song",
                    "out/Travel",
                    config,
                )

        options = youtube_dl.call_args.args[0]
        self.assertFalse(options["ignoreerrors"])

    def test_youtube_options_cover_storyboard_only_format_fallback(self):
        config = self.make_config()

        with patch("downloader.yt_dlp.YoutubeDL") as youtube_dl:
            ydl = youtube_dl.return_value.__enter__.return_value
            ydl.download.return_value = 0

            Downloader().download_youtube(
                "https://www.youtube.com/watch?v=fWS0-c8U7g4",
                "EU4 Kings Court",
                "out/Chill",
                config,
            )

        options = youtube_dl.call_args.args[0]
        self.assertEqual(options["format"], "140/251/18/best")
        self.assertFalse(options["quiet"])
        self.assertFalse(options["no_warnings"])
        self.assertEqual(options["remote_components"], ["ejs:github"])

    def test_youtube_format_failure_retries_with_all_clients(self):
        config = self.make_config()
        first_context = MagicMock()
        second_context = MagicMock()
        first_ydl = first_context.__enter__.return_value
        second_ydl = second_context.__enter__.return_value
        first_ydl.download.side_effect = DownloadError("Requested format is not available")
        second_ydl.download.return_value = 0

        with patch("downloader.yt_dlp.YoutubeDL", side_effect=[first_context, second_context]) as youtube_dl:
            Downloader().download_youtube(
                "https://www.youtube.com/watch?v=fWS0-c8U7g4",
                "EU4 Kings Court",
                "out/Chill",
                config,
            )

        first_options = youtube_dl.call_args_list[0].args[0]
        second_options = youtube_dl.call_args_list[1].args[0]
        self.assertNotIn("extractor_args", first_options)
        self.assertEqual(second_options["extractor_args"], {"youtube": {"player_client": ["all"]}})


if __name__ == "__main__":
    unittest.main()
