import os
import shutil
import subprocess
import sys
import yt_dlp
from yt_dlp.utils import DownloadError
from config_downloader import DownloadConfig

class Downloader:
    def _spotdl_command(self):
        spotdl_path = shutil.which("spotdl")
        if spotdl_path:
            return [spotdl_path]
        return [sys.executable, "-m", "spotdl"]

    def _youtube_options(self, outtmpl: str, is_playlist: bool, config: DownloadConfig, broad_clients: bool = False):
        options = {
            'format': '140/251/18/best',
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': config.audio_format,
                    'preferredquality': config.audio_quality,
                },
                {
                    'key': 'FFmpegMetadata',
                    'add_metadata': True,
                },
                {
                    'key': 'EmbedThumbnail',
                }
            ],
            'writethumbnail': True,
            'outtmpl': outtmpl,
            'noplaylist': not is_playlist,
            'quiet': False,
            'noprogress': True,
            'no_warnings': False,
            'ignoreerrors': False,
            'remote_components': ['ejs:github']
        }
        if broad_clients:
            options['extractor_args'] = {'youtube': {'player_client': ['all']}}
        return options

    def _run_youtube_download(self, url: str, options):
        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.download([url])
            if result:
                raise RuntimeError(f"yt-dlp exited with status {result}")

    def _should_retry_with_broad_youtube_clients(self, error: Exception):
        message = str(error)
        return (
            isinstance(error, DownloadError)
            and (
                "Requested format is not available" in message
                or "Only images are available" in message
            )
        )
    
    def download_youtube(self, url: str, custom_name: str, target_folder: str, config: DownloadConfig):
        is_playlist = "playlist?list=" in url or ("list=" in url and "watch?v=" not in url)

        if custom_name:
            if is_playlist:
                outtmpl = os.path.join(target_folder, f'{custom_name}_%(playlist_index)s.%(ext)s')
            else:
                outtmpl = os.path.join(target_folder, f'{custom_name}.%(ext)s')
        else:
            outtmpl = os.path.join(target_folder, '%(title)s.%(ext)s')

        options = self._youtube_options(outtmpl, is_playlist, config)
        try:
            self._run_youtube_download(url, options)
        except Exception as e:
            if not self._should_retry_with_broad_youtube_clients(e):
                raise
            fallback_options = self._youtube_options(outtmpl, is_playlist, config, broad_clients=True)
            self._run_youtube_download(url, fallback_options)

    def download_spotify(self, url: str, custom_name: str, target_folder: str, config: DownloadConfig):
        bitrate = f"{config.audio_quality}k" if str(config.audio_quality).isdigit() else str(config.audio_quality)
        command = self._spotdl_command() + [
            "download",
            url,
            "--audio",
            "youtube",
            "--format",
            config.audio_format,
            "--bitrate",
            bitrate,
            "--print-errors",
        ]
        
        if custom_name and "track" in url:
            output_template = os.path.join(target_folder, f"{custom_name}.{{output-ext}}")
        else:
            output_template = os.path.join(target_folder, "{artist} - {title}.{output-ext}")
            
        command.extend(["--output", output_template])
        
        try:
            subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
        except FileNotFoundError:
            raise RuntimeError("'spotdl' is not installed or not found in PATH.")
        except subprocess.CalledProcessError as e:
            output = "\n".join(part.strip() for part in (e.stderr, e.stdout) if part and part.strip())
            if not output:
                output = f"spotdl exited with status {e.returncode}"
            raise RuntimeError(f"SpotDL Error ({e.returncode}): {output}") from e
