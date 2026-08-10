# MUSE (Music URL Spreadsheet Extractor). 🎵

A powerful, multi-threaded Python CLI tool that reads an Excel spreadsheet containing YouTube and Spotify links, and downloads them as high-quality MP3 files.

Built using the **Strategy** and **Router** Design Patterns for maximum scalability and maintainability.

## Features

- **Multi-source Support:** Automatically detects whether a link belongs to YouTube or Spotify and routes it to the correct engine (`yt-dlp` or `spotdl`).
- **Smart Playlist Detection:** 
  - If a YouTube link is a single video, it downloads just the video.
  - If it's a playlist URL, it downloads the entire playlist.
- **Excel Integration:** Reads `.xlsx` files natively. Scans all sheets inside the workbook avoiding duplicate links.
- **Custom Naming:** Takes custom names from an adjacent Excel column and names the output MP3 file accordingly.
- **Multi-threading:** Supports parallel concurrent downloads to maximize bandwidth usage.

## Prerequisites

1. **Python 3.8+** installed.
2. **FFmpeg** installed on your system (Required by both `yt-dlp` and `spotdl` to convert video files to MP3).
   - *Windows:* `winget install ffmpeg`
   - *Mac:* `brew install ffmpeg`
   - *Linux:* `sudo apt install ffmpeg`

## Installation

Clone this repository or download the source files, then install the required Python dependencies:

```bash
pip install -r requirements.txt
```

## Usage

By default, the script looks for a file named `songs.xlsx` in the same directory, expects custom names in Column A (index `0`), links in Column D (index `3`), and saves files to a folder named `downloads`.

Run the script with default settings:
```bash
python main.py
```

### CLI Arguments

You can fully customize the behavior via command-line arguments:

| Argument | Description | Default |
| :--- | :--- | :--- |
| `-f, --file` | Path to your Excel file | `songs.xlsx` |
| `-d, --dest` | Destination folder for MP3s | `downloads` |
| `-n, --name-col` | Column index for custom names (A=0, B=1...) | `0` |
| `-l, --link-col` | Column index for URLs | `3` |
| `-q, --quality` | MP3 Audio quality kbps (`128`, `192`, `256`, `320`) | `192` |
| `-p, --parallel` | Number of concurrent downloads (`0` for no limit) | `1` |

### Advanced Examples

**Change source file and destination:**
```bash
python main.py -f my_playlist.xlsx -d "My Music"
```

**Turbo Mode (Download 5 songs simultaneously):**
```bash
python main.py -p 5
```

**No Limits Mode (Create a thread for every single link):**
```bash
python main.py -p 0
```

## Architecture

- `main.py`: Entry point, parses CLI args, reads Excel, and manages the ThreadPoolExecutor.
- `config_downloader.py`: DataClass holding the runtime configuration.
- `source_manager.py`: The Router. Inspects the URL and delegates the task.
- `downloader.py`: The Engines. Contains specific logic for `yt-dlp` and `subprocess(spotdl)`.
