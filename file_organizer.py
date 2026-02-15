"""
File Organizer
Organizes downloaded files according to specified folder structure and naming conventions
"""
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
import re
import hashlib


class FileOrganizer:
    def __init__(self, base_dir: Path):
        self.base_dir = Path(base_dir)
        self.downloaded_hashes = set()
        self.category_folders = {
            'Annual': '01_Annual_Reports',
            'Half': '02_Half_Year_Reports',
            'Quarterly': '03_Quarterly_Reports',
            'Presentation': '04_Presentations',
            'Res&Res': '05_Resources_Reserves',
            'Transcript': '06_Earnings_Calls_Transcripts',
            'Other': '07_Other_ASX_Releases'
        }
    def organize_file(self, ticker: str, document: Dict, source: str = "ASX") -> Optional[Dict]:
        """
        Download and organize a file
        Returns file info dict if successful, None if skipped/duplicate
        """
        try:
            doc_url = document.get('document_url') or document.get('url', '')
            if not doc_url:
                print(f"  Warning: No document URL for '{document.get('title', 'Untitled')}'")
                return None
            is_announcement_detail_page = '/announcements/' in doc_url.lower() and re.search(r'/announcements/\d+', doc_url.lower())
            if not doc_url.lower().endswith('.pdf') and 'pdf' not in doc_url.lower() and 'download' not in doc_url.lower():
                if not is_announcement_detail_page:
                    title = document.get('title', '').lower()
                    if title in ['annual reports', 'announcements', 'presentations', 'financial reports']:
                        print(f"  Warning: Skipping navigation link '{title}' - not a document")
                        return None
            category = document.get('category', 'Other')
            if not category or category not in self.category_folders:
                title = document.get('title', '')
                category = self.categorize_from_title(title)
            try:
                ticker_dir = self.base_dir / ticker.upper()
                category_dir = ticker_dir / self.category_folders[category]
                category_dir.mkdir(parents=True, exist_ok=True)
            except PermissionError as e:
                print(f"Permission denied: Cannot create directory at {category_dir}")
                return None
            except OSError as e:
                print(f"Cannot create directory at {category_dir}: {str(e)}")
                return None
            filename = self.generate_filename(ticker, category, document)
            file_path = category_dir / filename
            if source == "ASX":
                from asx_api_downloader import ASXAPIDownloader
                downloader = ASXAPIDownloader()
            else:
                from company_scraper import CompanyScraper
                downloader = CompanyScraper()
            if file_path.exists():
                existing_hash = self.get_file_hash(file_path)
                temp_path = file_path.with_suffix('.tmp')
                if downloader.download_pdf(doc_url, str(temp_path)):
                    new_hash = self.get_file_hash(temp_path)
                    if existing_hash == new_hash:
                        temp_path.unlink()
                        return None
                    else:
                        file_path.unlink()
                        temp_path.rename(file_path)
                else:
                    return self.create_file_info(ticker, document, category, file_path, source, doc_url)
            else:
                if not downloader.download_pdf(doc_url, str(file_path)):
                    return None
            if not self.is_valid_pdf(file_path):
                file_path.unlink()
                return None
            file_hash = self.get_file_hash(file_path)
            if file_hash in self.downloaded_hashes:
                file_path.unlink()
                return None
            self.downloaded_hashes.add(file_hash)
            return self.create_file_info(ticker, document, category, file_path, source, doc_url)
        except Exception as e:
            print(f"Error organizing file: {str(e)}")
            return None

    def categorize_from_title(self, title: str) -> str:
        """Categorize document from title"""
        title_lower = title.lower()
        if any(term in title_lower for term in ['annual report', 'annual financial', 'appendix 4e']):
            return 'Annual'
        elif any(term in title_lower for term in ['half year', 'half-year', 'interim', 'appendix 4d']):
            return 'Half'
        elif any(term in title_lower for term in ['quarterly', 'quarter', 'activities report']):
            return 'Quarterly'
        elif any(term in title_lower for term in ['presentation', 'investor day', 'results presentation']):
            return 'Presentation'
        elif any(term in title_lower for term in ['resource', 'reserve', 'jorc']):
            return 'Res&Res'
        elif any(term in title_lower for term in ['earnings', 'transcript', 'webcast']):
            return 'Transcript'
        else:
            return 'Other'

    def generate_filename(self, ticker: str, category: str, document: Dict) -> str:
        """
        Generate filename: TICKER_DocType_Period_YYYY-MM-DD_Title.pdf
        Must follow exactly: TICKER_DocType_Period_YYYY-MM-DD_Title.pdf
        Examples:
        - NST_AnnualReport_FY2024_2024-08-19_Annual_Financial_Report.pdf
        - EVN_Quarterly_4QFY2023_2023-07-27_June_Quarter_Activities_Report.pdf
        - ILU_Presentation_FY2022_2022-08-10_FY22_Results_Presentation.pdf
        - ARU_ReservesResources_FY2021_2021-06-30_Mineral_Resource_Statement.pdf
        """
        doc_type_map = {
            'Annual': 'AnnualReport',
            'Half': 'HalfYear',
            'Quarterly': 'Quarterly',
            'Presentation': 'Presentation',
            'Res&Res': 'ReservesResources',
            'Transcript': 'Transcript',
            'Other': 'Other'
        }
        doc_type = doc_type_map.get(category, 'Other')
        period = self.extract_period(document, category)
        if period == "NA":
            period = "NA"
        date_str = document.get('date', '')
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")
        else:
            try:
                dt = datetime.strptime(date_str, "%Y-%m-%d")
                date_str = dt.strftime("%Y-%m-%d")
            except:
                try:
                    dt = datetime.strptime(date_str, "%Y/%m/%d")
                    date_str = dt.strftime("%Y-%m-%d")
                except:
                    try:
                        dt = datetime.strptime(date_str, "%d/%m/%Y")
                        date_str = dt.strftime("%Y-%m-%d")
                    except:
                        date_str = datetime.now().strftime("%Y-%m-%d")
        title = document.get('title', 'Untitled')
        title = self.clean_title_for_filename(title)
        filename = f"{ticker.upper()}_{doc_type}_{period}_{date_str}_{title}.pdf"
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filename = re.sub(r'\s+', '_', filename)
        filename = re.sub(r'_+', '_', filename)
        filename = filename.strip('_')
        if len(filename) > 200:
            prefix = f"{ticker.upper()}_{doc_type}_{period}_{date_str}_"
            max_title_len = 200 - len(prefix) - 4
            if max_title_len > 0:
                title_part = title[:max_title_len].rstrip('_')
                filename = f"{prefix}{title_part}.pdf"
            else:
                filename = f"{prefix}Document.pdf"
        return filename
    def clean_title_for_filename(self, title: str) -> str:
        """Clean and normalize title for filename (replace spaces with underscores)"""
        title = ' '.join(title.split())
        title = re.sub(r'^(ASX|ASX:|Announcement:?)\s*', '', title, flags=re.I)
        title = re.sub(r'\s*\(.*?\)\s*$', '', title)
        title = re.sub(r'[<>:"/\\|?*\s]+', '_', title)
        title = re.sub(r'_+', '_', title)
        title = title.strip('_')
        if len(title) > 100:
            title = title[:100].rstrip('_')
        return title

    def extract_period(self, document: Dict, category: str = None) -> str:
        """
        Extract period (FY2024, 4QFY2023, 1H2023, etc.) from document
        Must match examples:
        - FY2024 (annual)
        - 4QFY2023 (quarterly)
        - 1H2023 or 2H2023 (half-year)
        """
        title = document.get('title', '').lower()
        date_str = document.get('date', '')
        if not category:
            category = document.get('category', 'Other')
        fy_patterns = [
            r'fy\s*(\d{4})',
            r'fy\s*(\d{2})\b',
            r'financial\s+year\s+(\d{4})',
            r'(\d{4})\s+annual',
        ]
        for pattern in fy_patterns:
            fy_match = re.search(pattern, title, re.I)
            if fy_match:
                year = fy_match.group(1)
                if len(year) == 2:
                    year = '20' + year
                return f"FY{year}"
        q_patterns = [
            r'(\d)\s*q\s*fy\s*(\d{4})',
            r'(\d)\s*q\s*(\d{4})',
            r'q(\d)\s*(\d{4})',
            r'(\d)(?:st|nd|rd|th)\s+quarter\s+(\d{4})',
        ]
        for pattern in q_patterns:
            q_match = re.search(pattern, title, re.I)
            if q_match:
                quarter = q_match.group(1)
                year = q_match.group(2)
                if len(year) == 2:
                    year = '20' + year
                return f"{quarter}QFY{year}"
        h_patterns = [
            r'(\d)\s*h\s*(\d{4})',
            r'h(\d)\s*(\d{4})',
            r'(\d)(?:st|nd)\s+half\s+(\d{4})',
        ]
        for pattern in h_patterns:
            h_match = re.search(pattern, title, re.I)
            if h_match:
                half = h_match.group(1)
                year = h_match.group(2)
                if len(year) == 2:
                    year = '20' + year
                return f"{half}H{year}"
        if date_str:
            try:
                dt = None
                for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y"]:
                    try:
                        dt = datetime.strptime(date_str, fmt)
                        break
                    except:
                        continue
                if dt:
                    year = dt.year
                    month = dt.month
                    if category == 'Annual':
                        if month <= 2:
                            return f"FY{year - 1}"
                        else:
                            return f"FY{year}"
                    elif category == 'Half':
                        if month <= 6:
                            return f"1H{year}"
                        else:
                            return f"2H{year}"
                    elif category == 'Quarterly':
                        if month <= 3:
                            return f"1QFY{year}"
                        elif month <= 6:
                            return f"2QFY{year}"
                        elif month <= 9:
                            return f"3QFY{year}"
                        else:
                            return f"4QFY{year}"
            except:
                pass
        return "NA"
    def get_file_hash(self, file_path: Path) -> str:
        """Get MD5 hash of file for duplicate detection"""
        try:
            with open(file_path, 'rb') as f:
                return hashlib.md5(f.read()).hexdigest()
        except:
            return ""

    def is_valid_pdf(self, file_path: Path) -> bool:
        """Check if file is a valid PDF"""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(4)
                return header == b'%PDF'
        except:
            return False

    def create_file_info(self, ticker: str, document: Dict, category: str, 
                        file_path: Path, source: str, url: str) -> Dict:
        """Create file info dictionary for index"""
        period = self.extract_period(document, category)
        company = document.get('company', '')
        if not company:
            company_names = {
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
                "BGL": "Bellevue Gold Ltd"
            }
            company = company_names.get(ticker.upper(), ticker)
        notes = document.get('notes', '')
        if period == "NA":
            if notes:
                notes = f"{notes}; Period NA - unclear from source"
            else:
                notes = "Period NA - unclear from source"
        return {
            'ticker': ticker.upper(),
            'company': company,
            'category': category,
            'title': document.get('title', 'Untitled'),
            'date': document.get('date', ''),
            'period': period,
            'source': source,
            'url': url,
            'filename': file_path.name,
            'file_path': str(file_path.relative_to(self.base_dir)),
            'notes': notes
        }
