"""
ASX Disclosures Downloader
Downloads and organizes company disclosures from ASX API and company investor pages
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import json
from datetime import datetime, timedelta
from pathlib import Path
import threading
import queue
from company_scraper import CompanyScraper
from file_organizer import FileOrganizer
from index_generator import IndexGenerator
class ASXDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("ASX Announcements Downloader")
        self.root.geometry("900x850")
        default_path = os.path.join(os.getcwd(), "ASX_Disclosures_2020-2026")
        self.output_dir = tk.StringVar(value=default_path)
        self.download_mode = tk.StringVar(value="company")
        self.date_from = tk.StringVar(value="2020-01-01")
        self.date_to = tk.StringVar(value="2026-12-31")
        self.tickers = {
            "ARU": "Arafura",
            "ILU": "Iluka Resources Ltd",
            "BRE": "Brazilian Rare Earths",
            "SMR": "Stanmore Resources Ltd",
            "DVP": "Develop Global Ltd",
            "FFM": "FireFly Metals Ltd",
            "NEM": "Newmont Corp",
            "NST": "Northern Star Resources Ltd",
            "EVN": "Evolution Mining Ltd",
            "RRL": "Regis Resources Ltd",
            "WGX": "Westgold Resources Ltd",
            "VAU": "Vault Minerals Ltd",
            "CYL": "Catalyst Metals",
            "OBM": "Ora Banda Mining Ltd",
            "BGL": "Bellevue Gold Ltd",
            "NUS": "NuScale Power"
        }
        self.selected_tickers = set()
        self.custom_ticker = tk.StringVar()
        self.company_urls = {
            "ARU": "https://www.arultd.com/investor",
            "BRE": "https://investors.brazilianrareearths.com/",
            "DVP": "https://www.develop.com.au/company-reports/",
            "FFM": "https://fireflymetals.com.au/financial-reports/",
            "ILU": "https://www.iluka.com/investors-media/",
            "NEM": "https://www.newmont.com/investors/reports-and-filings",
            "NST": "https://www.nsrltd.com/investors/reports/",
            "EVN": "https://www.evn.at/en/home/investor-relations/publikationen",
            "RRL": "https://investor.reliance.com/financial-information/",
            "SMR": "https://stanmore.au/investors/",
            "WGX": "https://www.westgold.com.au/investor-centre/asx-announcements",
            "VAU": "https://vaultminerals.com/investors/reports",
            "CYL": "https://catalystmetals.com.au/company-reports/",
            "OBM": "https://www.listcorp.com/asx/obm/ora-banda-mining",
            "BGL": "https://bellevuegold.com.au/investor-centre/"
        }
        self.additional_urls = {
            "https://www.nuscalepower.com/investors": "NUS"
        }
        self.download_queue = queue.Queue()
        self.is_downloading = False
        self.setup_ui()
    def setup_ui(self):
        mode_frame = ttk.LabelFrame(self.root, text="Download Mode", padding=10)
        mode_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Radiobutton(mode_frame, text="Company Investor Pages (all available)", 
                        variable=self.download_mode, value="company").pack(anchor=tk.W)
        
        
        ticker_frame = ttk.LabelFrame(self.root, text="Select Ticker Codes", padding=10)
        ticker_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        ticker_container = tk.Frame(ticker_frame) 
        ticker_container.pack(fill=tk.BOTH, expand=True)
        self.ticker_vars = {}
        ticker_list = list(self.tickers.keys())
        cols = 6
        for i, ticker in enumerate(ticker_list):
            row = i // cols
            col = i % cols
            var = tk.BooleanVar()
            self.ticker_vars[ticker] = var
            cb = ttk.Checkbutton(ticker_container, text=ticker, variable=var,
                               command=lambda t=ticker: self.update_selected_tickers(t))
            cb.grid(row=row, column=col, sticky=tk.W, padx=5, pady=2)
        btn_frame = tk.Frame(ticker_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="Select All", command=self.select_all_tickers).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text=" SelectNone", command=self.deselect_all_tickers).pack(side=tk.LEFT, padx=5)
        custom_frame = tk.Frame(ticker_frame)
        custom_frame.pack(fill=tk.X, pady=5)
        # ttk.Label(custom_frame, text="Add custom:").pack(side=tk.LEFT, padx=5)
        # ttk.Entry(custom_frame, textvariable=self.custom_ticker, width=10).pack(side=tk.LEFT, padx=5)
        # ttk.Button(custom_frame, text="Add", command=self.add_custom_ticker).pack(side=tk.LEFT, padx=5)
        date_frame = ttk.LabelFrame(self.root, text="Date Range Filter", padding=10)
        date_frame.pack(fill=tk.X, padx=10, pady=5)
        date_input_frame = tk.Frame(date_frame)
        date_input_frame.pack(fill=tk.X, pady=5)
        ttk.Label(date_input_frame, text="From:").pack(side=tk.LEFT, padx=5)
        ttk.Entry(date_input_frame, textvariable=self.date_from, width=12).pack(side=tk.LEFT, padx=5)
        ttk.Label(date_input_frame, text="To:").pack(side=tk.LEFT, padx=5)
        ttk.Entry(date_input_frame, textvariable=self.date_to, width=12).pack(side=tk.LEFT, padx=5)
        quick_frame = tk.Frame(date_frame)
        quick_frame.pack(fill=tk.X, pady=5)
        for label, days in [("Last 7 days", 7), ("Last 30 days", 30), 
                           ("Last 90 days", 90), ("Last 1 year", 365)]:
            ttk.Button(quick_frame, text=label, 
                      command=lambda d=days: self.set_date_range(d)).pack(side=tk.LEFT, padx=2)
        output_frame = ttk.LabelFrame(self.root, text="Output Directory", padding=10)
        output_frame.pack(fill=tk.X, padx=10, pady=5)
        dir_frame = tk.Frame(output_frame)
        dir_frame.pack(fill=tk.X)
        ttk.Entry(dir_frame, textvariable=self.output_dir, width=60).pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        ttk.Button(dir_frame, text="Browse...", command=self.browse_directory).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.root, text="Download Announcements", 
                  command=self.start_download, style="Accent.TButton").pack(pady=10)
        progress_frame = ttk.LabelFrame(self.root, text="Progress", padding=10)
        progress_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                           maximum=100, length=400)
        self.progress_bar.pack(fill=tk.X, pady=5)
        self.status_label = ttk.Label(progress_frame, text="Ready")
        self.status_label.pack(pady=5)
        self.log_text = scrolledtext.ScrolledText(progress_frame, height=15, width=80)
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=5)
    def update_selected_tickers(self, ticker):
        if self.ticker_vars[ticker].get():
            self.selected_tickers.add(ticker)
        else:
            self.selected_tickers.discard(ticker)
    def select_all_tickers(self):
        for ticker, var in self.ticker_vars.items():
            var.set(True)
            self.selected_tickers.add(ticker)
    def deselect_all_tickers(self):
        for ticker, var in self.ticker_vars.items():
            var.set(False)
            self.selected_tickers.discard(ticker)
    def add_custom_ticker(self):
        ticker = self.custom_ticker.get().strip().upper()
        if ticker and ticker not in self.tickers:
            self.tickers[ticker] = ticker
            var = tk.BooleanVar()
            self.ticker_vars[ticker] = var
            self.log(f"Added custom ticker: {ticker}")
        self.custom_ticker.set("")
    def set_date_range(self, days):
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        self.date_from.set(start_date.strftime("%Y-%m-%d"))
        self.date_to.set(end_date.strftime("%Y-%m-%d"))
    def browse_directory(self):
        directory = filedialog.askdirectory(initialdir=self.output_dir.get())
        if directory:
            self.output_dir.set(directory)
    def log(self, message):
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    def start_download(self):
        if self.is_downloading:
            messagebox.showwarning("Download in Progress", "A download is already in progress.")
            return
        if not self.selected_tickers:
            messagebox.showwarning("No Tickers Selected", "Please select at least one ticker code.")
            return
        try:
            date_from = datetime.strptime(self.date_from.get(), "%Y-%m-%d")
            date_to = datetime.strptime(self.date_to.get(), "%Y-%m-%d")
            if date_from > date_to:
                raise ValueError("Start date must be before end date")
        except ValueError as e:
            messagebox.showerror("Invalid Date", f"Please enter valid dates in YYYY-MM-DD format.\n{str(e)}")
            return
        self.is_downloading = True
        self.progress_var.set(0)
        self.log_text.delete(1.0, tk.END)
        thread = threading.Thread(target=self.download_worker, daemon=True)
        thread.start()
    def download_worker(self):
        try:
            mode = self.download_mode.get()
            tickers = list(self.selected_tickers)
            date_from = self.date_from.get()
            date_to = self.date_to.get()
            output_dir = self.output_dir.get()
            try:
                output_path = Path(output_dir)
                if output_path.name == "ASX_Disclosures_2020-2026":
                    base_dir = output_path
                else:
                    base_dir = output_path / "ASX_Disclosures_2020-2026"
                try:
                    base_dir.mkdir(parents=True, exist_ok=True)
                except PermissionError as e:
                    error_msg = f"Permission denied: Cannot create directory at {base_dir}\n"
                    error_msg += "Please choose a different output directory with write permissions."
                    self.log(f"ERROR: {error_msg}")
                    messagebox.showerror("Permission Error", error_msg)
                    return
                except OSError as e:
                    error_msg = f"Cannot create directory at {base_dir}\nError: {str(e)}"
                    self.log(f"ERROR: {error_msg}")
                    messagebox.showerror("Directory Error", error_msg)
                    return
            except Exception as e:
                error_msg = f"Error setting up output directory: {str(e)}"
                self.log(f"ERROR: {error_msg}")
                messagebox.showerror("Error", error_msg)
                return
            file_organizer = FileOrganizer(base_dir)
            index_generator = IndexGenerator(base_dir)
            total_downloaded = 0
            total_skipped = 0
            total_failed = 0
            if mode in ["api", "both"]:
                self.log(f"API Mode: Fetching announcements for {len(tickers)} companies...")
                self.log("Note: API returns max 5 most recent announcements per company")
                self.log(f"Date filter: {date_from} to {date_to}")
                api_downloader = ASXAPIDownloader()
                for i, ticker in enumerate(tickers):
                    self.log(f"Fetching {ticker}...")
                    self.progress_var.set((i / len(tickers)) * 50)
                    try:
                        results = api_downloader.download_announcements(
                            ticker, date_from, date_to
                        )
                        if not results:
                            self.log(f"  No announcements found from ASX API for {ticker}")
                            self.log(f"  Tip: Try 'Company Pages' mode to download from investor websites")
                        for announcement in results:
                            try:
                                self.log(f"  Processing: {announcement.get('title', 'Untitled')}")
                                file_info = file_organizer.organize_file(
                                    ticker, announcement, source="ASX"
                                )
                                if file_info:
                                    index_generator.add_document(file_info)
                                    total_downloaded += 1
                                    self.log(f"    ✓ Downloaded: {file_info.get('filename', 'unknown')}")
                                else:
                                    total_skipped += 1
                                    self.log(f"    ✗ Skipped (duplicate or invalid)")
                            except Exception as e:
                                self.log(f"  Error processing announcement: {str(e)}")
                                total_failed += 1
                    except Exception as e:
                        self.log(f"  Error fetching {ticker}: {str(e)}")
                        total_failed += 1
            if mode in ["company", "both"]:
                self.log(f"\nCompany Pages Mode: Scraping investor pages for {len(tickers)} companies...")
                self.log(f"Date filter: {date_from} to {date_to}")
                scraper = CompanyScraper(logger=self.log)
                for i, ticker in enumerate(tickers):
                    self.log(f"Scraping {ticker}...")
                    progress_start = 50 if mode == "both" else 0
                    self.progress_var.set(progress_start + (i / len(tickers)) * 50)
                    if ticker in self.company_urls:
                        url = self.company_urls[ticker]
                        try:
                            if ticker == "BRE":
                                bre_weblink_urls = [
                                    "https://webservices.weblink.com.au/article.aspx?articleID=9VQWHdXUwEWW/6cwn84lmm5StrUTdvw/399Qo19G62k=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=I2kEBzvJ1nPYCrKx2KfWNOvcxoyDTQLSBQVktJHpFWY=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=jS1Xji4/ZgWAKovDd6I4nabJPTKLyCFix5W72G5Lgls=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=j10l2Dv44FJ4D59bjLDELzzjk26ZtC7OIh2nLarKylw=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=kc50pTjeOvZIRWtTKLHtgJ5MT1c3dKEOdAAwK3wZ0D4=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=SkRmENmFjced2Ls2/13tNqZZVmH8VJltzUueZwi4hkI=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=bqp1TPA4xu948nRG6t7H39eqiUZPdWFAhjd7Rg5J1Jg=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=9VQWHdXUwEWW/6cwn84lmm5StrUTdvw/399Qo19G62k=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=vv/5J75w6WUO8G0srsAjhoBRate2UTi9LBmo1D/OIPI=",
                                    "https://webservices.weblink.com.au/article.aspx?articleID=JEG1b8x1bt7gifmxGVEZnkdFvEuoybvD+wMexL//mq4=",
                                ]
                                self.log(f"  BRE: Processing {len(bre_weblink_urls)} specified Weblink URLs + scraping announcements page")
                                documents = []
                                visited_urls = set()
                                date_from_dt = datetime.strptime(date_from, "%Y-%m-%d")
                                date_to_dt = datetime.strptime(date_to, "%Y-%m-%d")
                                for idx, weblink_url in enumerate(bre_weblink_urls, 1):
                                    try:
                                        self.log(f"  Processing Weblink URL {idx}/{len(bre_weblink_urls)}: {weblink_url[:80]}...")
                                        detail_docs = scraper._scrape_announcement_detail_page(
                                            weblink_url, ticker, date_from_dt, date_to_dt, visited_urls
                                        )
                                        if detail_docs:
                                            documents.extend(detail_docs)
                                            self.log(f"    ✓ Found {len(detail_docs)} PDF(s) from this URL")
                                        else:
                                            self.log(f"    ✗ Warning: No PDF found for this URL")
                                        visited_urls.add(weblink_url)
                                    except Exception as e:
                                        self.log(f"  ✗ Error processing Weblink URL {idx}/{len(bre_weblink_urls)} {weblink_url[:80]}: {str(e)}")
                                announcements_url = "https://investors.brazilianrareearths.com/announcements"
                                try:
                                    self.log(f"  Scraping BRE announcements page: {announcements_url}")
                                    announcements_docs = scraper._scrape_page(announcements_url, ticker, date_from, date_to, visited_urls)
                                    if announcements_docs:
                                        documents.extend(announcements_docs)
                                        self.log(f"    ✓ Found {len(announcements_docs)} document(s) from announcements page")
                                    else:
                                        self.log(f"    ✗ Warning: No documents found on announcements page")
                                except Exception as e:
                                    self.log(f"  ✗ Error scraping announcements page: {str(e)}")
                                seen_urls = set()
                                unique_docs = []
                                for doc in documents:
                                    normalized_url = doc['document_url'].lower().rstrip('/')
                                    if normalized_url not in seen_urls:
                                        seen_urls.add(normalized_url)
                                        unique_docs.append(doc)
                                documents = unique_docs
                                self.log(f"  BRE: Processed {len(bre_weblink_urls)} Weblink URLs + announcements page, found {len(documents)} unique PDF documents")
                            else:
                                self.log(f"  Starting from: {url}")
                                documents = scraper.scrape_company_page(ticker, url, date_from, date_to)
                            self.log(f"  Found {len(documents)} documents total")
                            if documents:
                                self.log(f"  Processing {len(documents)} documents...")
                            for doc in documents:
                                try:
                                    doc_title = doc.get('title', 'Untitled')[:60]
                                    self.log(f"  Processing: {doc_title}")
                                    file_info = file_organizer.organize_file(
                                        ticker, doc, source="Company Site"
                                    )
                                    if file_info:
                                        index_generator.add_document(file_info)
                                        total_downloaded += 1
                                        filename = file_info.get('filename', 'unknown')
                                        self.log(f"    ✓ Downloaded: {filename}")
                                    else:
                                        total_skipped += 1
                                        doc_url = doc.get('document_url') or doc.get('url', '')
                                        if not doc_url:
                                            self.log(f"    ✗ Skipped (no document URL)")
                                        elif not doc_url.lower().endswith('.pdf') and 'pdf' not in doc_url.lower():
                                            self.log(f"    ✗ Skipped (not a PDF document - might be navigation link)")
                                        else:
                                            self.log(f"    ✗ Skipped (duplicate or invalid PDF)")
                                except Exception as e:
                                    self.log(f"  Error processing document: {str(e)}")
                                    total_failed += 1
                        except Exception as e:
                            self.log(f"  Error scraping {ticker}: {str(e)}")
                            total_failed += 1
                    else:
                        self.log(f"  No investor page URL configured for {ticker}")
                for url, ticker in self.additional_urls.items():
                    if ticker not in tickers:
                        continue
                    try:
                        self.log(f"Scraping {ticker} from additional URL...")
                        self.log(f"  Starting from: {url}")
                        documents = scraper.scrape_company_page(ticker, url, date_from, date_to)
                        self.log(f"  Found {len(documents)} documents total")
                        if documents:
                            self.log(f"  Processing {len(documents)} documents...")
                        for doc in documents:
                            try:
                                doc_title = doc.get('title', 'Untitled')[:60]
                                self.log(f"  Processing: {doc_title}")
                                file_info = file_organizer.organize_file(
                                    ticker, doc, source="Company Site"
                                )
                                if file_info:
                                    index_generator.add_document(file_info)
                                    total_downloaded += 1
                                    filename = file_info.get('filename', 'unknown')
                                    self.log(f"    ✓ Downloaded: {filename}")
                                else:
                                    total_skipped += 1
                                    self.log(f"    ✗ Skipped (duplicate or invalid)")
                            except Exception as e:
                                self.log(f"  Error processing document: {str(e)}")
                                total_failed += 1
                    except Exception as e:
                        self.log(f"  Error scraping {ticker} from {url}: {str(e)}")
                        total_failed += 1
            self.log("\nGenerating index file...")
            index_generator.generate_index()
            self.progress_var.set(100)
            self.log("=" * 50)
            self.log(f"Complete! Downloaded: {total_downloaded}, Skipped: {total_skipped}, Failed: {total_failed}")
            self.status_label.config(text="Download complete!")
        except Exception as e:
            self.log(f"Fatal error: {str(e)}")
            messagebox.showerror("Error", f"Download failed: {str(e)}")
        finally:
            self.is_downloading = False
if __name__ == "__main__":
    root = tk.Tk()
    app = ASXDownloaderApp(root)
    root.mainloop()
