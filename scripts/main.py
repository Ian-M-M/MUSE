import os
import argparse
import openpyxl
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from config_downloader import DownloadConfig, create_configuration, clean_filename
from source_manager import SourceManager

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn

console = Console()

TRACKING_QUERY_PARAMS = {"si", "utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}

def create_folder(destination_folder):
    if not os.path.exists(destination_folder):
        os.makedirs(destination_folder)

def is_http_url(value):
    if not value or not isinstance(value, str):
        return False
    parsed = urlsplit(value.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

def normalize_url_for_dedupe(url):
    parsed = urlsplit(url.strip())
    query_items = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key.lower() not in TRACKING_QUERY_PARAMS and not key.lower().startswith("utm_")
    ]
    return urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        parsed.path.rstrip("/"),
        urlencode(query_items, doseq=True),
        "",
    ))

def get_cell_link(cell):
    if cell is None:
        return None
    if cell.hyperlink and cell.hyperlink.target:
        return cell.hyperlink.target
    return cell.value

def extract_excel_data(config: DownloadConfig):
    # Returns a list of tuples: (url, clean_name, sheet_name)
    tasks = []
    seen_links = set()
    if config.name_col < 0 or config.link_col < 0:
        console.print("[red]❌ Column indexes must be non-negative.[/red]")
        return None

    workbook = None
    try:
        workbook = openpyxl.load_workbook(config.excel_file, data_only=True)
        for sheet_name in workbook.sheetnames:
            sheet = workbook[sheet_name]
            for row in sheet.iter_rows(min_row=2):
                if len(row) > config.link_col:
                    name = row[config.name_col].value if len(row) > config.name_col else None
                    link = get_cell_link(row[config.link_col])
                    
                    if is_http_url(link):
                        link = link.strip()
                        dedupe_key = normalize_url_for_dedupe(link)
                        if dedupe_key in seen_links:
                            continue
                        seen_links.add(dedupe_key)
                        clean_name = clean_filename(name) if (name and str(name).strip()) else None
                        tasks.append((link, clean_name, sheet_name))
        return tasks
    except Exception as e:
        console.print(f"[red]❌ Error reading Excel file:[/red] {e}")
        return None
    finally:
        if workbook is not None:
            workbook.close()

def download_task_wrapper(manager, task, progress_ui, overall_task):
    url, name, sheet_name = task
    display_name = name if name else url.split("?")[0]
    
    task_id = progress_ui.add_task(f"[cyan][{sheet_name}] Downloading: {display_name}", total=None)
    
    try:
        manager.route_and_download(url, name, sheet_name)
        progress_ui.update(task_id, completed=100, total=100, description=f"[green]✔ Done [{sheet_name}]:[/green] {display_name}")
        return True
    except Exception as e:
        progress_ui.update(task_id, completed=100, total=100, description=f"[red]✖ Error [{sheet_name}]:[/red] {display_name}")
        console.print(f"[red]Error on {display_name} ({sheet_name}):[/red] {e}")
        return False
    finally:
        progress_ui.advance(overall_task)

def start_program(config: DownloadConfig):
    tasks = extract_excel_data(config)
    if tasks is None:
        return False
    if not tasks:
        console.print("[yellow]No downloadable links found in the workbook.[/yellow]")
        return False
        
    total = len(tasks)
    console.print(f"[bold green]🎵 Great! {total} links detected across all sheets.[/bold green]")
    create_folder(config.destination_folder)

    manager = SourceManager(config)
    if config.max_parallel < 0:
        console.print("[red]❌ Parallel downloads must be 0 or greater.[/red]")
        return False
    max_workers = total if config.max_parallel == 0 else config.max_parallel
    limit_text = "No limit" if config.max_parallel == 0 else max_workers
    
    console.print(f"[bold blue]🚀 Starting multi-threading process (Concurrent downloads: {limit_text})...[/bold blue]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
    ) as progress_ui:
        
        overall_task = progress_ui.add_task("[bold magenta]Overall Progress", total=total)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [executor.submit(download_task_wrapper, manager, task, progress_ui, overall_task) for task in tasks]
            failures = 0
            for future in as_completed(futures):
                if not future.result():
                    failures += 1
            
    if failures:
        console.print(f"\n[bold yellow]Process finished with {failures} failed download(s).[/bold yellow] Files are organized by sheet inside '{config.destination_folder}'.")
        return False

    console.print(f"\n[bold green]✅ Process finished successfully![/bold green] Files organized by sheet inside '{config.destination_folder}'.")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="M.U.S.E. - Concurrent Audio Downloader organized by Excel sheets.")
    parser.add_argument('-f', '--file', type=str, default='songs.xlsx')
    parser.add_argument('-d', '--dest', type=str, default='downloads')
    parser.add_argument('-n', '--name-col', type=int, default=0)
    parser.add_argument('-l', '--link-col', type=int, default=3)
    parser.add_argument('-q', '--quality', type=str, default='192', choices=['128', '192', '256', '320'])
    parser.add_argument('-p', '--parallel', type=int, default=1)

    args = parser.parse_args()
    config = create_configuration(file=args.file, dest=args.dest, name_col=args.name_col, link_col=args.link_col, quality=args.quality, parallel=args.parallel)
    raise SystemExit(0 if start_program(config) else 1)
