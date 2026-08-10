import os
import subprocess
import yt_dlp
from config_downloader import DownloadConfig

class Downloader:
    def download_youtube(self, url: str, custom_name: str, config: DownloadConfig):
        is_playlist = "playlist?list=" in url or ("list=" in url and "watch?v=" not in url)

        if custom_name:
            if is_playlist:
                outtmpl = f'{config.destination_folder}/{custom_name}_%(playlist_index)s.%(ext)s'
            else:
                outtmpl = f'{config.destination_folder}/{custom_name}.%(ext)s'
        else:
            outtmpl = f'{config.destination_folder}/%(title)s.%(ext)s'

        ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': config.audio_format,
                'preferredquality': config.audio_quality,
            }],
            'outtmpl': outtmpl,
            'noplaylist': not is_playlist,
            'quiet': True,          # SILENCED
            'noprogress': True,     # SILENCED
            'no_warnings': True,
            'ignoreerrors': True
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

    def download_spotify(self, url: str, custom_name: str, config: DownloadConfig):
        command = ["spotdl", "download", url, "--format", config.audio_format]
        
        if custom_name and "track" in url:
            output_template = f"{config.destination_folder}/{custom_name}.{{ext}}"
        else:
            output_template = f"{config.destination_folder}/{{artist}} - {{title}}.{{ext}}"
            
        command.extend(["--output", output_template])
        
        try:
            # capture_output=True prevents spotdl from printing to the console
            subprocess.run(command, check=True, capture_output=True, text=True)
        except FileNotFoundError:
            raise Exception("'spotdl' is not installed or not found in PATH.")
        except subprocess.CalledProcessError as e:
            raise Exception(f"SpotDL Error: {e.stderr}")
