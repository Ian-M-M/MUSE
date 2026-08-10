from downloader import Downloader
from config_downloader import DownloadConfig

class SourceManager:
    def __init__(self, config: DownloadConfig):
        self.config = config
        self.downloader = Downloader()

    def route_and_download(self, url: str, custom_name: str):
        url = url.strip()
        if "youtube.com" in url or "youtu.be" in url:
            self.downloader.download_youtube(url, custom_name, self.config)
        elif "spotify.com" in url:
            self.downloader.download_spotify(url, custom_name, self.config)
        else:
            raise ValueError(f"Source not supported: {url}")
