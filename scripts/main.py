import os
import argparse
import openpyxl
from concurrent.futures import ThreadPoolExecutor, as_completed
from config_downloader import DownloadConfig, create_configuration, clean_filename
from source_manager import SourceManager

# --- NEW: Rich Library Imports ---
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn

console = Console()

def create_folder(destination_folder):
    if not os.path.exists(destination_folder):
        os.makedirs(destination_folder)

def extract_excel_data(config: DownloadConfig):
    data = {} 
    try:
        workbook = openpyxl.load_workbook(config.excel_file, data_only=True)
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            for row in sheet.iter_rows(min_row=2, values_only=True):
                if len(row) > config.link_col:
                    name = row[config.name_col] 
                    link = row[config.link_col] 
                    
                    if link and isinstance(link, str) and "http" in link:
                        link = link.strip()
                        if name and str(name).strip():
                            data[link] = clean_filename(name)
                        else:
                            data[link] = None 
        return data
    except Exception as e:
        console.print(f"[red]❌ Error reading Excel file:[/red] {e}")
        return None

def download_task_wrapper(manager, url, name, progress_ui, overall_task):
    """Wrapper to manage individual task progress bars in the UI."""
    display_name = name if name else url.split("?")[0]
    
    # Create an indeterminate spinner for this specific download
    task_id = progress_ui.add_task(f"[cyan]Downloading: {display_name}", total=None)
    
    try:
        manager.route_and_download(url, name)
        # Mark as done
        progress_ui.update(task_id, completed=100, total=100, description=f"[green]✔ Done:[/green] {display_name}")
    except Exception as e:
        progress_ui.update(task_id, completed=100, total=100, description=f"[red]✖ Error:[/red] {display_name}")
        console.print(f"[red]Error on {display_name}:[/red] {e}")
    finally:
        # Advance the overall progress bar
        progress_ui.advance(overall_task)

def start_program(config: DownloadConfig):
    data = extract_excel_data(config)
    if not data: return
        
    total = len(data)
    console.print(f"[bold green]🎵 Great! {total} links detected in the document.[/bold green]")
    create_folder(config.destination_folder)

    manager = SourceManager(config)
    max_workers = total if config.max_parallel == 0 else config.max_parallel
    limit_text = "No limit" if config.max_parallel == 0 else max_workers
    
    console.print(f"[bold blue]🚀 Starting multi-threading process (Concurrent downloads: {limit_text})...[/bold blue]\n")

    # --- NEW: Rich Progress Context Manager ---
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress_ui:
        
        # The Master Bar
        overall_task = progress_ui.add_task("[bold magenta]Overall Progress", total=total)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for url, name in data.items():
                future = executor.submit(download_task_wrapper, manager, url, name, progress_ui, overall_task)
                futures.append(future)
            
            # Wait for all to finish
            for future in as_completed(futures):
                pass
            
    console.print(f"\n[bold green]✅ Process finished successfully![/bold green] Check your '{config.destination_folder}' folder.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Concurrent Audio Downloader for YouTube and Spotify.")
    parser.add_argument('-f', '--file', type=str, default='songs.xlsx')
    parser.add_argument('-d', '--dest', type=str, default='downloads')
    parser.add_argument('-n', '--name-col', type=int, default=0)
    parser.add_argument('-l', '--link-col', type=int, default=3)
    parser.add_argument('-q', '--quality', type=str, default='192', choices=['128', '192', '256', '320'])
    parser.add_argument('-p', '--parallel', type=int, default=1)

    args = parser.parse_args()
    
    config = create_configuration(
        file=args.file, dest=args.dest, name_col=args.name_col, 
        link_col=args.link_col, quality=args.quality, parallel=args.parallel
    )
    
    start_program(config)
