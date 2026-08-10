import re
from dataclasses import dataclass

@dataclass
class DownloadConfig:
    excel_file: str
    destination_folder: str
    name_col: int
    link_col: int
    audio_format: str = 'mp3'
    audio_quality: str = '192'
    max_parallel: int = 1

def create_configuration(file: str, dest: str, name_col: int, link_col: int, quality: str, parallel: int) -> DownloadConfig:
    return DownloadConfig(
        excel_file=file,
        destination_folder=dest,
        name_col=name_col,
        link_col=link_col,
        audio_quality=quality,
        max_parallel=parallel
    )

def clean_filename(name: str) -> str:
    clean_name = re.sub(r'[\\/*?:"<>|]', "", str(name))
    return clean_name.strip()
