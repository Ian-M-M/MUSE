import os
from urllib.parse import urlsplit
from downloader import Downloader
from config_downloader import DownloadConfig, clean_filename

class SourceManager:
    def __init__(self, config: DownloadConfig):
        self.config = config
        self.downloader = Downloader()

    def route_and_download(self, url: str, custom_name: str, sheet_name: str):
        url = url.strip()
        
        # Create sheet-specific subfolder: destination_folder/sheet_name
        clean_sheet_name = clean_filename(sheet_name) or "Sheet"
        target_folder = os.path.join(self.config.destination_folder, clean_sheet_name)
        if not os.path.exists(target_folder):
            os.makedirs(target_folder, exist_ok=True)

        host = urlsplit(url).netloc.lower()
        if host == "youtu.be" or host.endswith(".youtube.com") or host == "youtube.com":
            self.downloader.download_youtube(url, custom_name, target_folder, self.config)
        elif host == "spotify.com" or host.endswith(".spotify.com"):
            self.downloader.download_spotify(url, custom_name, target_folder, self.config)
        else:
            raise ValueError(f"Source not supported: {url}")
