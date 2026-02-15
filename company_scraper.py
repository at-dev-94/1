"""
Company Investor Page Scraper
Scrapes documents from company investor relations pages
Uses Selenium to handle JavaScript-rendered content
"""
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict, Optional
import re
from urllib.parse import urljoin, urlparse
import time
class CompanyScraper:
    def __init__(self, logger=None):
        self.logger = logger
        self.driver = None
        self._init_driver()
        import requests
        self.download_session = requests.Session()
        self.download_session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
    def _init_driver(self):
        """Initialize Selenium WebDriver"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging', 'enable-automation'])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.set_page_load_timeout(60)
            if self.logger:
                self.logger("  Selenium WebDriver initialized successfully")
        except Exception as e:
            if self.logger:
                self.logger(f"  Error initializing WebDriver: {str(e)}")
            else:
                print(f"Error initializing WebDriver: {str(e)}")
            raise
    def _get_page_source(self, url: str, wait_time: int = 20, retries: int = 2) -> Optional[str]:
        """Get page source using Selenium with proper waits and retry logic"""
        for attempt in range(retries + 1):
            try:
                if self.driver is None:
                    self._init_driver()
                self.driver.get(url)
                try:
                    WebDriverWait(self.driver, wait_time).until(
                        EC.presence_of_element_located((By.TAG_NAME, "body"))
                    )
                    if 'evn.at' in url.lower() or 'webservices.weblink.com.au' in url.lower():
                        time.sleep(5)
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.TAG_NAME, "main"))
                            )
                        except:
                            pass
                    elif 'nsrltd.com' in url.lower():
                        time.sleep(4)
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, "div, section, article"))
                            )
                        except:
                            pass
                    elif 'fireflymetals.com.au' in url.lower():
                        time.sleep(3)
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, ".elementor, .e-con-inner"))
                            )
                        except:
                            pass
                    elif 'webservices.weblink.com.au' in url.lower():
                        time.sleep(5)
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, "a, iframe, object, embed"))
                            )
                        except:
                            pass
                    elif 'brazilianrareearths.com' in url.lower():
                        time.sleep(4)
                        try:
                            WebDriverWait(self.driver, 10).until(
                                EC.presence_of_element_located((By.CSS_SELECTOR, "#__next, #quick_links_block, #annual_reports_block"))
                            )
                        except:
                            pass
                    else:
                        time.sleep(2)
                except TimeoutException:
                    if attempt < retries:
                        if self.logger:
                            self.logger(f"    Retry {attempt + 1}/{retries} for {url}...")
                        time.sleep(3)
                        continue
                    else:
                        if self.logger:
                            self.logger(f"    Warning: Timeout waiting for page to load: {url}")
                return self.driver.page_source
            except (WebDriverException, TimeoutException) as e:
                if attempt < retries:
                    if self.logger:
                        self.logger(f"    Retry {attempt + 1}/{retries} for {url} after error: {str(e)[:100]}")
                    time.sleep(3)
                    continue
                else:
                    if self.logger:
                        self.logger(f"    Error loading page {url}: {str(e)}")
                    return None
        return None
    def __del__(self):
        """Cleanup WebDriver on deletion"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
    def scrape_company_page(self, ticker: str, url: str, date_from: str, date_to: str) -> List[Dict]:
        """
        Scrape company investor page for documents
        Returns list of document dictionaries
        """
        documents = []
        visited_urls = set()
        if self.logger:
            self.logger(f"  Scraping main page: {url}")
        try:
            main_page_docs = self._scrape_page(url, ticker, date_from, date_to, visited_urls)
            documents.extend(main_page_docs)
            if self.logger:
                self.logger(f"  Found {len(main_page_docs)} documents on main page")
            if self.logger:
                self.logger(f"  Now searching for related pages...")
            related_page_docs = self._find_and_scrape_related_pages(url, ticker, date_from, date_to, visited_urls)
            documents.extend(related_page_docs)
            if self.logger:
                self.logger(f"  Found {len(related_page_docs)} documents on related pages")
        except Exception as e:
            error_msg = f"Error scraping {ticker} page: {str(e)}"
            if self.logger:
                self.logger(f"  ERROR: {error_msg}")
            else:
                print(error_msg)
            import traceback
            if self.logger:
                self.logger(f"  Traceback: {traceback.format_exc()}")
        seen_urls = set()
        unique_docs = []
        for doc in documents:
            normalized_url = doc['document_url'].lower().rstrip('/')
            if normalized_url not in seen_urls:
                seen_urls.add(normalized_url)
                unique_docs.append(doc)
        unique_docs.sort(key=lambda x: x['date'], reverse=True)
        return unique_docs
    def _scrape_page(self, url: str, ticker: str, date_from: str, date_to: str, visited_urls: set) -> List[Dict]:
        """Scrape a single page for documents"""
        documents = []
        url_without_hash = url.split('#')[0] if '#' in url else url
        if url_without_hash in visited_urls:
            return documents
        visited_urls.add(url_without_hash)
        try:
            page_source = self._get_page_source(url_without_hash)
            if not page_source:
                return documents
            content_preview = page_source[:1000] if page_source else ""
            if self.logger and 'announcements_block' in content_preview.lower():
                self.logger(f"    Page content contains 'announcements_block'")
            elif self.logger and len(content_preview) < 500:
                self.logger(f"    Warning: Page content is very short ({len(content_preview)} chars)")
            soup = BeautifulSoup(page_source, 'html.parser')
            date_from_dt = datetime.strptime(date_from, "%Y-%m-%d")
            date_to_dt = datetime.strptime(date_to, "%Y-%m-%d")
            all_links = set()
            uses_investi = 'catalystmetals.com.au' in url_without_hash.lower() or 'stanmore.au' in url_without_hash.lower()
            if uses_investi:
                site_name = "Catalyst Metals" if 'catalystmetals.com.au' in url_without_hash.lower() else "Stanmore Resources"
                if self.logger:
                    self.logger(f"    Detected {site_name} page (Investi system) - performing depth-first search")
                investi_headlines = soup.find_all('div', class_=re.compile(r'investi-announcement-headline', re.I))
                if investi_headlines:
                    if self.logger:
                        self.logger(f"    Found {len(investi_headlines)} Investi announcement headline containers")
                    for headline in investi_headlines:
                        link = headline.find('a', href=True)
                        if link:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True)
                            if href and ('api.investi.com.au' in href.lower() or '.pdf' in href.lower()):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Investi announcement: {link_text[:50]} -> {href[:60]}")
                investi_summaries = soup.find_all('div', class_=re.compile(r'investi-announcement-summary', re.I))
                if investi_summaries:
                    if self.logger:
                        self.logger(f"    Found {len(investi_summaries)} Investi announcement summary containers")
                    for summary in investi_summaries:
                        announcement_rows = summary.find_all('div', class_=re.compile(r'investi-announcement-row', re.I))
                        for row in announcement_rows:
                            headline = row.find('div', class_=re.compile(r'investi-announcement-headline', re.I))
                            if headline:
                                link = headline.find('a', href=True)
                                if link:
                                    href = link.get('href', '')
                                    link_text = link.get_text(strip=True)
                                    if href and ('api.investi.com.au' in href.lower() or '.pdf' in href.lower()):
                                        full_url = urljoin(url_without_hash, href)
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found Investi summary announcement: {link_text[:50]} -> {href[:60]}")
                investi_tabs = soup.find_all('div', class_=re.compile(r'investi-announcements-tab', re.I))
                if investi_tabs:
                    if self.logger:
                        self.logger(f"    Found {len(investi_tabs)} Investi announcement tabs")
                    for tab in investi_tabs:
                        tab_contents = tab.find_all('div', class_=re.compile(r'investi-tabcontent', re.I))
                        for tab_content in tab_contents:
                            announcement_rows = tab_content.find_all('div', class_=re.compile(r'investi-announcement-row', re.I))
                            for row in announcement_rows:
                                headline = row.find('div', class_=re.compile(r'investi-announcement-headline', re.I))
                                if headline:
                                    link = headline.find('a', href=True)
                                    if link:
                                        href = link.get('href', '')
                                        link_text = link.get_text(strip=True)
                                        if href and ('api.investi.com.au' in href.lower() or '.pdf' in href.lower()):
                                            full_url = urljoin(url_without_hash, href)
                                            if full_url not in [h for _, h, _ in all_links]:
                                                all_links.add((link, full_url, url_without_hash))
                                                if self.logger:
                                                    self.logger(f"      Found Investi tab announcement: {link_text[:50]} -> {href[:60]}")
                        tab_links = tab.find_all('a', href=True)
                        for link in tab_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True)
                            if href and ('.pdf' in href.lower() or 'api.investi.com.au' in href.lower() or 
                                        any(term in link_text.lower() or term in href.lower() for term in 
                                            ['report', 'announcement', 'presentation', 'quarterly', 'annual', 
                                             'half-year', 'interim', 'activities', 'cashflow', 'asx'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found document in Investi tab (fallback): {link_text[:50] or href[:50]} -> {href[:60]}")
                        view_all_links = tab.find_all('a', href=True, string=re.compile(r'view all', re.I))
                        for view_link in view_all_links:
                            href = view_link.get('href', '')
                            if href:
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    fake_link = soup.new_tag('a', href=full_url)
                                    fake_link.string = 'View All Announcements'
                                    all_links.add((fake_link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found 'View All' link: {href[:60]}")
                genesis_columns = soup.find_all('div', class_=re.compile(r'gb-block-layout-column-inner', re.I))
                if genesis_columns:
                    if self.logger:
                        self.logger(f"    Found {len(genesis_columns)} Genesis block columns")
                for column in genesis_columns:
                    investi_summaries = column.find_all('div', class_=re.compile(r'investi-announcement-summary', re.I))
                    for summary in investi_summaries:
                        announcement_rows = summary.find_all('div', class_=re.compile(r'investi-announcement-row', re.I))
                        for row in announcement_rows:
                            headline = row.find('div', class_=re.compile(r'investi-announcement-headline', re.I))
                            if headline:
                                link = headline.find('a', href=True)
                                if link:
                                    href = link.get('href', '')
                                    link_text = link.get_text(strip=True)
                                    if href and ('api.investi.com.au' in href.lower() or '.pdf' in href.lower()):
                                        full_url = urljoin(url_without_hash, href)
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found Investi summary in column: {link_text[:50]} -> {href[:60]}")
                    column_text = column.get_text()
                    if re.search(r'\d{1,2}\s+\w{3}\s+\d{4}', column_text):
                        column_links = column.find_all('a', href=True)
                        for link in column_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True)
                            if href and ('.pdf' in href.lower() or 'api.investi.com.au' in href.lower() or 
                                        any(term in link_text.lower() or term in href.lower() for term in 
                                            ['report', 'announcement', 'presentation', 'quarterly', 'annual', 
                                             'half-year', 'interim', 'activities', 'cashflow', 'view all', 'asx'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found document in Genesis column: {link_text[:50] or href[:50]} -> {href[:60]}")
                if self.logger:
                    self.logger(f"    Performing comprehensive page-wide search for document links")
                announcement_containers = soup.find_all(['div', 'section', 'article'], 
                                                       class_=re.compile(r'announcement|report|presentation|investor', re.I))
                for container in announcement_containers:
                    container_links = container.find_all('a', href=True)
                    for link in container_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['report', 'announcement', 'presentation', 'quarterly', 'annual', 
                                         'half-year', 'interim', 'activities', 'cashflow', 'asx'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found document in announcement container: {link_text[:50] or href[:50]} -> {href[:60]}")
                script_tags = soup.find_all('script')
                for script in script_tags:
                    if script.string:
                        url_patterns = [
                            r'["\']([^"\']*\.pdf[^"\']*)["\']',
                            r'["\']([^"\']*announcement[^"\']*)["\']',
                            r'["\']([^"\']*report[^"\']*)["\']',
                            r'url["\s:=]+["\']([^"\']+)["\']'
                        ]
                        for pattern in url_patterns:
                            matches = re.findall(pattern, script.string, re.I)
                            for match in matches:
                                if match and ('pdf' in match.lower() or 'announcement' in match.lower() or 'report' in match.lower()):
                                    full_url = urljoin(url_without_hash, match)
                                    if urlparse(full_url).netloc == urlparse(url_without_hash).netloc:
                                        if full_url not in [h for _, h, _ in all_links]:
                                            fake_link = soup.new_tag('a', href=full_url)
                                            fake_link.string = 'Document from script'
                                            all_links.add((fake_link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found document URL in script: {match[:60]}")
                if self.logger:
                    self.logger(f"    Investi system search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'iluka.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected Iluka page - searching document listing components")
                doc_listing_components = soup.find_all('div', class_=re.compile(r'document-listing-component', re.I))
                if doc_listing_components:
                    if self.logger:
                        self.logger(f"    Found {len(doc_listing_components)} document listing components")
                    for component in doc_listing_components:
                        doc_lists = component.find_all('div', class_=re.compile(r'document-list', re.I))
                        for doc_list in doc_lists:
                            doc_links = doc_list.find_all('a', class_=re.compile(r'document-link', re.I))
                            for link in doc_links:
                                href = link.get('href', '')
                                if not href:
                                    continue
                                doc_item = link.find('div', class_=re.compile(r'document-item', re.I))
                                if doc_item:
                                    item_text = doc_item.get_text(strip=True)
                                    date_match = re.search(r'(\d{1,2})\s+(\w{3})\s+(\d{4})', item_text)
                                    if date_match:
                                        title = item_text[date_match.end():].strip()
                                    else:
                                        title = item_text
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found Iluka document (slider): {title[:50] if title else 'Untitled'} -> {href[:60]}")
                                doc_section = link.find('div', class_=re.compile(r'document-section', re.I))
                                if doc_section:
                                    section_text = doc_section.get_text(strip=True)
                                    date_match = re.search(r'(\d{1,2})\s+(\w{3})\s+(\d{4})', section_text)
                                    if date_match:
                                        title = section_text[date_match.end():].strip()
                                    else:
                                        title = section_text
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found Iluka document (accordion): {title[:50] if title else 'Untitled'} -> {href[:60]}")
                                if href and ('.pdf' in href.lower() or 
                                              any(term in href.lower() for term in ['report', 'announcement', 'presentation', 'financial'])):
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found Iluka document link: {href[:60]}")
                            doc_filters = doc_list.find_all('div', class_=re.compile(r'document-filter', re.I))
                            for doc_filter in doc_filters:
                                filter_docs = doc_filter.find_all('div', class_=re.compile(r'^document$', re.I))
                                for filter_doc in filter_docs:
                                    filter_links = filter_doc.find_all('a', class_=re.compile(r'document-link', re.I))
                                    for link in filter_links:
                                        href = link.get('href', '')
                                        if not href:
                                            continue
                                        doc_section = link.find('div', class_=re.compile(r'document-section', re.I))
                                        if doc_section:
                                            section_text = doc_section.get_text(strip=True)
                                            full_url = urljoin(url_without_hash, href)
                                            if full_url not in [h for _, h, _ in all_links]:
                                                all_links.add((link, full_url, url_without_hash))
                                                if self.logger:
                                                    self.logger(f"      Found Iluka document (filter): {section_text[:50]} -> {href[:60]}")
                            view_all_links = doc_list.find_all('a', href=True)
                            for view_link in view_all_links:
                                href = view_link.get('href', '')
                                link_text = view_link.get_text(strip=True).lower()
                                if href and any(term in link_text for term in ['view all', 'full year', 'results suite', 'see all', 'more']):
                                    full_url = urljoin(url_without_hash, href)
                                    if urlparse(full_url).netloc == urlparse(url_without_hash).netloc:
                                        if full_url not in [h for _, h, _ in all_links]:
                                            fake_link = soup.new_tag('a', href=full_url)
                                            fake_link.string = link_text
                                            all_links.add((fake_link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found Iluka navigation link: {link_text} -> {href[:60]}")
                all_doc_links = soup.find_all('a', class_=re.compile(r'document-link', re.I))
                for link in all_doc_links:
                    href = link.get('href', '')
                    if not href:
                        continue
                    full_url = urljoin(url_without_hash, href)
                    if full_url not in [h for _, h, _ in all_links]:
                        title = None
                        doc_item = link.find('div', class_=re.compile(r'document-item', re.I))
                        if doc_item:
                            title = doc_item.get_text(strip=True)
                        if not title:
                            doc_section = link.find('div', class_=re.compile(r'document-section', re.I))
                            if doc_section:
                                title = doc_section.get_text(strip=True)
                        if not title:
                            doc_title = link.find('div', class_=re.compile(r'document-title', re.I))
                            if doc_title:
                                title = doc_title.get_text(strip=True)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found Iluka document (direct): {title[:50] if title else 'Untitled'} -> {href[:60]}")
                doc_items = soup.find_all('div', class_=re.compile(r'document-item', re.I))
                for doc_item in doc_items:
                    parent_link = doc_item.find_parent('a', href=True)
                    if parent_link:
                        href = parent_link.get('href', '')
                        item_text = doc_item.get_text(strip=True)
                        if href and item_text:
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((parent_link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Iluka document item (fallback): {item_text[:50]} -> {href[:60]}")
                doc_sections = soup.find_all('div', class_=re.compile(r'document-section', re.I))
                for doc_section in doc_sections:
                    parent_link = doc_section.find_parent('a', href=True)
                    if parent_link:
                        href = parent_link.get('href', '')
                        section_text = doc_section.get_text(strip=True)
                        if href and section_text:
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((parent_link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Iluka document section (fallback): {section_text[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found Iluka PDF link: {href[:60]}")
                if self.logger:
                    self.logger(f"    Iluka search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'nuscalepower.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected NuScale Power page - searching custom page builder structure")
                post_items = soup.find_all('a', class_=re.compile(r'pwr-post-item', re.I))
                if post_items:
                    if self.logger:
                        self.logger(f"    Found {len(post_items)} NuScale post items")
                    for post_item in post_items:
                        href = post_item.get('href', '')
                        if href:
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((post_item, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found NuScale post item: {href[:60]}")
                service_items = soup.find_all('a', class_=re.compile(r'pwr-services-item', re.I))
                if service_items:
                    if self.logger:
                        self.logger(f"    Found {len(service_items)} NuScale service items")
                    for service_item in service_items:
                        href = service_item.get('href', '')
                        link_text = service_item.get_text(strip=True)
                        if href:
                            if '.pdf' in href.lower() or '/hubfs/' in href.lower():
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((service_item, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found NuScale PDF link: {link_text[:30]} -> {href[:60]}")
                            else:
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((service_item, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found NuScale service item link: {link_text[:30]} -> {href[:60]}")
                service_boxes = soup.find_all('div', class_=re.compile(r'pwr-services-box', re.I))
                if service_boxes:
                    if self.logger:
                        self.logger(f"    Found {len(service_boxes)} NuScale service boxes")
                    for service_box in service_boxes:
                        box_link = service_box.find_parent('a', href=True)
                        if not box_link:
                            box_link = service_box.find('a', href=True)
                        if box_link:
                            href = box_link.get('href', '')
                            box_text = service_box.get_text(strip=True)
                            if href:
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((box_link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found NuScale service box link: {box_text[:30]} -> {href[:60]}")
                hubfs_links = soup.find_all('a', href=re.compile(r'/hubfs/.*\.pdf', re.I))
                for link in hubfs_links:
                    href = link.get('href', '')
                    if href:
                        full_url = urljoin(url_without_hash, href)
                        if full_url not in [h for _, h, _ in all_links]:
                            all_links.add((link, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found NuScale HubSpot PDF: {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found NuScale PDF link: {href[:60]}")
                if self.logger:
                    self.logger(f"    NuScale search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'evn.at' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected EVN page - searching for documents with extended wait")
                    page_text_length = len(soup.get_text())
                    all_links_count = len(soup.find_all('a', href=True))
                    if self.logger:
                        self.logger(f"    EVN page debug: {page_text_length} chars of text, {all_links_count} total links found")
                script_tags = soup.find_all('script')
                for script in script_tags:
                    if script.string:
                        pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                        for match in pdf_matches:
                            pdf_url = match.group(1)
                            if not pdf_url.startswith('http'):
                                pdf_url = urljoin(url_without_hash, pdf_url)
                            fake_link = soup.new_tag('a', href=pdf_url)
                            fake_link.string = 'PDF from script'
                            if pdf_url not in [h for _, h, _ in all_links]:
                                all_links.add((fake_link, pdf_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found EVN PDF in script: {pdf_url[:60]}")
                doc_containers = soup.find_all(['div', 'section', 'article'], 
                                              class_=re.compile(r'(document|report|publication|download|financial|investor|annual|quarterly|pdf)', re.I))
                if doc_containers:
                    if self.logger:
                        self.logger(f"    Found {len(doc_containers)} potential document containers on EVN page")
                    for container in doc_containers:
                        container_links = container.find_all('a', href=True)
                        for link in container_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in href.lower() for term in 
                                            ['report', 'annual', 'quarterly', 'half-year', 'interim', 
                                             'presentation', 'financial', 'download', 'publication'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found EVN document in container: {link_text[:50] or href[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found EVN PDF link: {href[:60]}")
                tables = soup.find_all('table')
                for table in tables:
                    table_links = table.find_all('a', href=True)
                    for link in table_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        cell_text = link.find_parent(['td', 'th'])
                        cell_text = cell_text.get_text(strip=True).lower() if cell_text else ''
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in cell_text for term in 
                                        ['report', 'annual', 'quarterly', 'download', 'pdf', 'publication'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found EVN document in table: {link_text[:50] or href[:50]} -> {href[:60]}")
                lists = soup.find_all(['ul', 'ol'])
                for list_elem in lists:
                    list_items = list_elem.find_all('li')
                    for item in list_items:
                        item_links = item.find_all('a', href=True)
                        item_text = item.get_text(strip=True).lower()
                        for link in item_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in item_text for term in 
                                            ['report', 'annual', 'quarterly', 'download', 'pdf', 'publication'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found EVN document in list: {link_text[:50] or href[:50]} -> {href[:60]}")
                nav_links = soup.find_all('a', href=True)
                for link in nav_links:
                    href = link.get('href', '')
                    link_text = link.get_text(strip=True).lower()
                    if href and any(term in link_text or term in href.lower() for term in 
                                  ['publication', 'report', 'annual', 'quarterly', 'financial', 
                                   'investor', 'download', 'document']):
                        if '.pdf' not in href.lower():
                            full_url = urljoin(url_without_hash, href)
                            if urlparse(full_url).netloc == urlparse(url_without_hash).netloc:
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found EVN navigation link: {link_text[:50]} -> {href[:60]}")
                if self.logger:
                    self.logger(f"    EVN search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'arultd.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected Arafura (ARU) page - searching for ASX announcements and reports")
                asx_links = soup.find_all('a', href=True, string=re.compile(r'ASX Announcements.*\d{4}', re.I))
                for link in asx_links:
                    href = link.get('href', '')
                    if href:
                        full_url = urljoin(url_without_hash, href)
                        if full_url not in [h for _, h, _ in all_links]:
                            all_links.add((link, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found ARU ASX Announcements link: {href[:60]}")
                financial_links = soup.find_all('a', href=True, string=re.compile(r'Financial Reports', re.I))
                for link in financial_links:
                    href = link.get('href', '')
                    if href:
                        full_url = urljoin(url_without_hash, href)
                        if full_url not in [h for _, h, _ in all_links]:
                            all_links.add((link, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found ARU Financial Reports link: {href[:60]}")
                presentation_links = soup.find_all('a', href=True, string=re.compile(r'Presentations', re.I))
                for link in presentation_links:
                    href = link.get('href', '')
                    if href:
                        full_url = urljoin(url_without_hash, href)
                        if full_url not in [h for _, h, _ in all_links]:
                            all_links.add((link, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found ARU Presentations link: {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found ARU PDF link: {href[:60]}")
                if self.logger:
                    self.logger(f"    ARU search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'investor.reliance.com' in url_without_hash.lower() or 'reliance.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected Reliance page - using Reliance-specific detection")
                events_container = soup.find('div', id=re.compile(r'EventItemsContainer', re.I))
                if events_container:
                    if self.logger:
                        self.logger(f"    Found Reliance events container")
                    event_links = events_container.find_all('a', class_=re.compile(r'evergreen-event-link|evergreen-item-title', re.I))
                    for link in event_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True)
                        if href and ('event-details' in href.lower() or 'presentation' in href.lower() or 
                                    'earnings' in href.lower() or 'conference' in href.lower()):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Reliance event: {link_text[:50]} -> {href[:60]}")
                    event_items = events_container.find_all('article', class_=re.compile(r'evergreen.*event', re.I))
                    for item in event_items:
                        item_links = item.find_all('a', href=True)
                        for link in item_links:
                            href = link.get('href', '')
                            if href and 'event-details' in href.lower():
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Reliance event item link: {href[:60]}")
                pdf_viewers = soup.find_all('div', class_=re.compile(r'evergreen-pdfviewer|pdfviewer', re.I))
                for viewer in pdf_viewers:
                    if self.logger:
                        self.logger(f"    Found Reliance PDF viewer")
                    download_links = viewer.find_all('a', href=True, string=re.compile(r'download|pdf', re.I))
                    for link in download_links:
                        href = link.get('href', '')
                        if href and '.pdf' in href.lower():
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Reliance PDF download: {href[:60]}")
                    viewer_links = viewer.find_all('a', href=re.compile(r'\.pdf', re.I))
                    for link in viewer_links:
                        href = link.get('href', '')
                        if href:
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Reliance PDF in viewer: {href[:60]}")
                financial_gallery = soup.find('div', id=re.compile(r'FinancialGalleryItemsContainer', re.I))
                if financial_gallery:
                    if self.logger:
                        self.logger(f"    Found Reliance financial gallery container (Annual Reports)")
                    gallery_links = financial_gallery.find_all('a', href=True)
                    for link in gallery_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        year_match = re.search(r'(\d{4})', link_text)
                        if year_match:
                            year = int(year_match.group(1))
                            if 2001 <= year <= 2026:
                                if href and ('.pdf' in href.lower() or 'annual' in link_text):
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found Reliance annual report ({year}): {href[:60]}")
                    gallery_uls = financial_gallery.find_all('ul', class_=re.compile(r'financial-gallery-item-links', re.I))
                    for ul in gallery_uls:
                        ul_links = ul.find_all('a', href=True)
                        ul_text = ul.get_text(strip=True).lower()
                        for link in ul_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            year_match = re.search(r'(\d{4})', ul_text + ' ' + link_text)
                            if year_match:
                                year = int(year_match.group(1))
                                if 2001 <= year <= 2026:
                                    if href and ('.pdf' in href.lower() or 'pdf' in ul_text or 'pdf' in link_text):
                                        full_url = urljoin(url_without_hash, href)
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found Reliance gallery PDF ({year}): {href[:60]}")
                            elif href and ('.pdf' in href.lower() or 'pdf' in ul_text):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Reliance gallery PDF: {href[:60]}")
                    gallery_pdf_links = financial_gallery.find_all('a', href=re.compile(r'\.pdf', re.I))
                    for link in gallery_pdf_links:
                        href = link.get('href', '')
                        if href and href not in [h for _, h, _ in all_links]:
                            full_url = urljoin(url_without_hash, href)
                            all_links.add((link, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found Reliance gallery direct PDF: {href[:60]}")
                financial_details = soup.find('div', id=re.compile(r'FinancialDetailsItemsContainer', re.I))
                if financial_details:
                    if self.logger:
                        self.logger(f"    Found Reliance financial details container (Quarterly Reports)")
                    attachment_items = financial_details.find_all('li', class_=re.compile(r'evergreen-financial-details_attachment|financial-details_attachment', re.I))
                    if attachment_items:
                        if self.logger:
                            self.logger(f"    Found {len(attachment_items)} Reliance financial details attachment items")
                    for item in attachment_items:
                        item_links = item.find_all('a', href=True)
                        item_text = item.get_text(strip=True).lower()
                        for link in item_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            combined_text = link_text + ' ' + item_text
                            year_match = re.search(r'(Q[1-4]|Quarter)\s+(\d{4})|(\d{4})', combined_text)
                            if year_match:
                                year = int(year_match.group(2) if year_match.group(2) else year_match.group(3))
                                if 2001 <= year <= 2026:
                                    if href and ('.pdf' in href.lower() or 'pdf' in link_text or 'pdf' in item_text or 'report' in link_text):
                                        full_url = urljoin(url_without_hash, href)
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found Reliance quarterly attachment ({year}): {href[:60]}")
                            elif href and '.pdf' in href.lower():
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Reliance financial details PDF: {href[:60]}")
                        for attr in ['data-href', 'data-url', 'data-pdf', 'data-src']:
                            pdf_url = item.get(attr)
                            if pdf_url and '.pdf' in pdf_url.lower():
                                full_url = urljoin(url_without_hash, pdf_url)
                                if full_url not in [h for _, h, _ in all_links]:
                                    fake_link = soup.new_tag('a', href=full_url)
                                    fake_link.string = item_text[:50] if item_text else 'PDF'
                                    all_links.add((fake_link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Reliance financial details PDF (data attr): {pdf_url[:60]}")
                    details_pdf_links = financial_details.find_all('a', href=re.compile(r'\.pdf', re.I))
                    for link in details_pdf_links:
                        href = link.get('href', '')
                        if href and href not in [h for _, h, _ in all_links]:
                            full_url = urljoin(url_without_hash, href)
                            all_links.add((link, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found Reliance financial details direct PDF: {href[:60]}")
                financial_accordion = soup.find('div', id=re.compile(r'FinancialAccordionItemsContainer', re.I))
                if financial_accordion:
                    if self.logger:
                        self.logger(f"    Found Reliance financial accordion container (Quarterly Reports)")
                    year_selectors = financial_accordion.find_parent('div', class_=re.compile(r'evergreen-financial-accordion-container', re.I))
                    if not year_selectors:
                        year_selectors = soup.find('div', class_=re.compile(r'evergreen-financial-accordion-container', re.I))
                    if year_selectors:
                        year_buttons = year_selectors.find_all(['button', 'a', 'option'], string=re.compile(r'\d{4}', re.I))
                        if year_buttons and self.driver:
                            if self.logger:
                                self.logger(f"    Found {len(year_buttons)} year selector options in accordion")
                    accordion_links = financial_accordion.find_all('li', class_=re.compile(r'evergreen-financial-accordion-link', re.I))
                    for item in accordion_links:
                        item_links = item.find_all('a', href=True)
                        for link in item_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            parent_text = item.get_text(strip=True).lower()
                            year_match = re.search(r'(Q[1-4]|Quarter|First|Second|Third|Fourth)\s+(\d{4})|(\d{4})', link_text + ' ' + parent_text)
                            if year_match:
                                year = int(year_match.group(2) if year_match.group(2) else year_match.group(3))
                                if 2001 <= year <= 2026:
                                    if href and ('.pdf' in href.lower() or 'pdf' in link_text or 'pdf' in parent_text or 'report' in link_text):
                                        full_url = urljoin(url_without_hash, href)
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found Reliance accordion attachment ({year}): {href[:60]}")
                            elif href and '.pdf' in href.lower():
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Reliance accordion PDF: {href[:60]}")
                    pdf_items = financial_accordion.find_all('li', class_=re.compile(r'PDF', re.I))
                    if pdf_items:
                        if self.logger:
                            self.logger(f"    Found {len(pdf_items)} Reliance accordion PDF items")
                    for item in pdf_items:
                        item_links = item.find_all('a', href=True)
                        item_text = item.get_text(strip=True).lower()
                        for link in item_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            combined_text = link_text + ' ' + item_text
                            year_match = re.search(r'(\d{4})', combined_text)
                            if year_match:
                                year = int(year_match.group(1))
                                if 2001 <= year <= 2026:
                                    if href and '.pdf' in href.lower():
                                        full_url = urljoin(url_without_hash, href)
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found Reliance accordion PDF link ({year}): {href[:60]}")
                            elif href and '.pdf' in href.lower():
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Reliance accordion PDF link: {href[:60]}")
                        for attr in ['data-href', 'data-url', 'data-pdf', 'data-src']:
                            pdf_url = item.get(attr)
                            if pdf_url and '.pdf' in pdf_url.lower():
                                full_url = urljoin(url_without_hash, pdf_url)
                                if full_url not in [h for _, h, _ in all_links]:
                                    fake_link = soup.new_tag('a', href=full_url)
                                    fake_link.string = item_text[:50] if item_text else 'PDF'
                                    all_links.add((fake_link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Reliance accordion PDF (data attr): {pdf_url[:60]}")
                    accordion_pdf_links = financial_accordion.find_all('a', href=re.compile(r'\.pdf', re.I))
                    for link in accordion_pdf_links:
                        href = link.get('href', '')
                        if href and href not in [h for _, h, _ in all_links]:
                            full_url = urljoin(url_without_hash, href)
                            all_links.add((link, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found Reliance accordion direct PDF: {href[:60]}")
                evergreen_containers = soup.find_all('div', class_=re.compile(r'evergreen-container', re.I))
                for container in evergreen_containers:
                    container_links = container.find_all('a', href=True)
                    for link in container_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in href.lower() or term in link_text for term in 
                                        ['report', 'presentation', 'annual', 'quarterly', 'earnings', 
                                         'conference', 'download', 'financial'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Reliance document in container: {link_text[:50] or href[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found Reliance PDF link: {href[:60]}")
                if self.logger:
                    self.logger(f"    Reliance search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'westgold.com.au' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected Westgold page - using enhanced Westgold-specific detection")
                year_filter = soup.find('div', class_=re.compile(r'listpageYearlyFilter|yearlyFilter', re.I))
                if year_filter:
                    year_links = year_filter.find_all('a', {'data-page': 'ShowListPageXml'})
                    if year_links:
                        if self.logger:
                            self.logger(f"    Found {len(year_links)} Westgold year filter links")
                        for year_link in year_links:
                            href = year_link.get('href', '')
                            year_text = year_link.get_text(strip=True)
                            year_match = re.search(r'year=(\d{4})', href)
                            if not year_match:
                                year_match = re.search(r'(\d{4})', year_text)
                            if year_match:
                                year = int(year_match.group(1))
                                if 2020 <= year <= 2026:
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((year_link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found Westgold year filter: {year} -> {href[:60]}")
                list_content = soup.find('div', class_=re.compile(r'listPageContent|list-content', re.I))
                if not list_content:
                    list_content = soup.find('div', id=re.compile(r'list-items-container', re.I))
                if list_content:
                    list_items = list_content.find_all('div', id=re.compile(r'list-item-id-', re.I))
                    if list_items:
                        if self.logger:
                            self.logger(f"    Found {len(list_items)} Westgold list items")
                        for item in list_items:
                            item_link = item.find('a', class_=re.compile(r'list-url', re.I))
                            if not item_link:
                                item_link = item.find('a', href=True)
                            if item_link:
                                href = item_link.get('href', '')
                                link_text = item_link.get_text(strip=True)
                                if href and ('.pdf' in href.lower() or 
                                            any(term in href.lower() or term in link_text.lower() for term in 
                                                ['announcement', 'report', 'presentation', 'quarterly', 'annual', 
                                                 'half-year', 'interim', 'webinar', 'webcast', 'download', 'results'])):
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((item_link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found Westgold list item: {link_text[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found Westgold PDF link: {href[:60]}")
                entry_content = soup.find('div', class_=re.compile(r'entry-content|text-resize', re.I))
                if not entry_content:
                    aspnet_form = soup.find('form', id='aspnetForm')
                    if aspnet_form:
                        entry_content = aspnet_form.find('div', class_=re.compile(r'entry-content|text-resize', re.I))
                if entry_content:
                    if self.logger:
                        self.logger(f"    Found Westgold entry-content area (fallback)")
                    content_links = entry_content.find_all('a', href=True)
                    for link in content_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True)
                        if href and ('.pdf' in href.lower() or 
                                    any(term in href.lower() or term in link_text.lower() for term in 
                                        ['announcement', 'report', 'presentation', 'quarterly', 'annual', 
                                         'half-year', 'interim', 'webinar', 'webcast', 'download'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Westgold document: {link_text[:50] or href[:50]} -> {href[:60]}")
                if self.logger:
                    self.logger(f"    Westgold search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'listcorp.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected ListCorp page - searching table structures")
                reports_table = soup.find('div', class_=re.compile(r'CompanyPage2CompanyPageReports__table', re.I))
                if reports_table:
                    if self.logger:
                        self.logger(f"    Found ListCorp Annual Reports table")
                    table = reports_table.find('table', class_=re.compile(r'v-datatable|v-table', re.I))
                    if table:
                        rows = table.find_all('tr')
                        if self.logger:
                            self.logger(f"    Found {len(rows)} rows in ListCorp Annual Reports table")
                        for row in rows:
                            row_links = row.find_all('a', href=True)
                            for link in row_links:
                                href = link.get('href', '')
                                link_text = link.get_text(strip=True).lower()
                                row_text = row.get_text(strip=True).lower()
                                if href and ('.pdf' in href.lower() or 
                                            'annual' in link_text or 'report' in link_text or 
                                            'annual' in row_text or 'report' in row_text or 
                                            '/news/' in href.lower()):
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found ListCorp report link (row): {link_text[:50] or row_text[:50]} -> {href[:60]}")
                            row_href = row.get('onclick') or row.get('data-href') or row.get('data-url')
                            if row_href:
                                if 'onclick' in str(row_href):
                                    url_match = re.search(r'["\']([^"\']+)["\']', str(row_href))
                                    if url_match:
                                        row_href = url_match.group(1)
                                if row_href and not row_href.startswith('javascript:'):
                                    full_url = urljoin(url_without_hash, row_href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        fake_link = soup.new_tag('a', href=full_url)
                                        fake_link.string = row.get_text(strip=True)[:50]
                                        all_links.add((fake_link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found ListCorp report link (row clickable): {row.get_text(strip=True)[:50]} -> {row_href[:60]}")
                            cells = row.find_all('td', class_=re.compile(r'CompanyPage2CompanyPageReports__table-cell|table-cell', re.I))
                            for cell in cells:
                                cell_links = cell.find_all('a', href=True)
                                for link in cell_links:
                                    href = link.get('href', '')
                                    cell_text = cell.get_text(strip=True).lower()
                                    if href and ('.pdf' in href.lower() or 
                                                'annual' in cell_text or 'report' in cell_text or 
                                                '/news/' in href.lower()):
                                        full_url = urljoin(url_without_hash, href)
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((link, full_url, url_without_hash))
                                            if self.logger:
                                                self.logger(f"      Found ListCorp report link (cell): {cell_text[:50]} -> {href[:60]}")
                    report_links = reports_table.find_all('a', class_=re.compile(r'CompanyPage2CompanyPageReports__table-link|table-link', re.I))
                    if not report_links:
                        report_links = reports_table.find_all('a', href=True)
                    for link in report_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    'annual' in link_text or 'report' in link_text or '/news/' in href.lower()):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found ListCorp report link: {link_text[:50]} -> {href[:60]}")
                articles_table = soup.find('div', class_=re.compile(r'CompanyPage2CompanyPageLatestArticles__table', re.I))
                if articles_table:
                    if self.logger:
                        self.logger(f"    Found ListCorp Latest Articles table")
                    article_links = articles_table.find_all('a', class_=re.compile(r'CompanyPage2CompanyPageLatestArticles__table-link|table-link', re.I))
                    if not article_links:
                        article_links = articles_table.find_all('a', href=True)
                    for link in article_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and any(term in link_text or term in href.lower() for term in 
                                      ['annual', 'quarterly', 'half-year', 'interim', 'report', 'presentation', 
                                       'appendix', 'financial', 'results', '/news/']):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found ListCorp article link: {link_text[:50]} -> {href[:60]}")
                all_tables = soup.find_all('table', class_=re.compile(r'v-datatable|v-table', re.I))
                for table in all_tables:
                    table_links = table.find_all('a', href=True)
                    for link in table_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('/news/' in href.lower() or 
                                    any(term in link_text for term in 
                                        ['annual', 'quarterly', 'half-year', 'interim', 'report', 'presentation', 
                                         'appendix', 'financial', 'results', 'activities'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found ListCorp table link: {link_text[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found ListCorp PDF link: {href[:60]}")
                resource_lists = soup.find_all('ul', class_=re.compile(r'CompanyPage2CompanyPageResourceLinks|ResourceLinks', re.I))
                for resource_list in resource_lists:
                    resource_links = resource_list.find_all('a', class_=re.compile(r'lcGreyLink|ResourceLinks__anchor', re.I))
                    for link in resource_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and any(term in link_text or term in href.lower() for term in 
                                      ['investor', 'relation', 'report', 'financial', 'annual', 'quarterly', 
                                       'presentation', 'document', 'download']):
                            full_url = urljoin(url_without_hash, href)
                            if (urlparse(full_url).netloc == urlparse(url_without_hash).netloc or 
                                any(domain in full_url.lower() for domain in ['orabandamining.com.au', 'investor', 'annualreport'])):
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found ListCorp resource link: {link_text[:50]} -> {href[:60]}")
                all_vuetify_tables = soup.find_all('table', class_=re.compile(r'v-datatable|v-table', re.I))
                for table in all_vuetify_tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        row_onclick = row.get('onclick') or row.get('@click') or row.get('v-on:click')
                        row_data_href = row.get('data-href') or row.get('data-url') or row.get('href')
                        if row_onclick or row_data_href:
                            if row_onclick:
                                url_match = re.search(r'["\']([^"\']+)["\']', str(row_onclick))
                                if url_match:
                                    row_url = url_match.group(1)
                                else:
                                    continue
                            else:
                                row_url = row_data_href
                            if row_url and not row_url.startswith('javascript:'):
                                full_url = urljoin(url_without_hash, row_url)
                                row_text = row.get_text(strip=True)
                                if any(term in row_text.lower() or term in full_url.lower() for term in 
                                      ['report', 'annual', 'quarterly', 'presentation', 'document', '/news/']):
                                    if full_url not in [h for _, h, _ in all_links]:
                                        fake_link = soup.new_tag('a', href=full_url)
                                        fake_link.string = row_text[:50] if row_text else 'Document'
                                        all_links.add((fake_link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found ListCorp clickable row: {row_text[:50]} -> {row_url[:60]}")
                if self.logger:
                    self.logger(f"    ListCorp search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'nsrltd.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected Northern Star Resources (NST) page - searching for documents")
                nav_mega_menu = soup.find('div', class_=re.compile(r'nav__mega-menu', re.I))
                if nav_mega_menu:
                    if self.logger:
                        self.logger(f"    Found NST navigation mega menu")
                    mega_menu_links = nav_mega_menu.find_all('a', href=True)
                    for link in mega_menu_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['asx-announcements', 'presentations', 'reports', 'key-dates', 
                                       'debt-investors', 'investor']):
                            full_url = urljoin(url_without_hash, href)
                            if urlparse(full_url).netloc == urlparse(url_without_hash).netloc:
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found NST navigation link: {link_text} -> {href[:60]}")
                doc_containers = soup.find_all(['div', 'section', 'article'], 
                                              class_=re.compile(r'(document|report|result|listing|item|card)', re.I))
                if doc_containers:
                    if self.logger:
                        self.logger(f"    Found {len(doc_containers)} potential document containers on NST page")
                    for container in doc_containers:
                        container_links = container.find_all('a', href=True)
                        for link in container_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in href.lower() for term in 
                                            ['report', 'annual', 'quarterly', 'half-year', 'half-yearly', 'interim', 
                                             'sustainability', 'presentation', 'download', 'financial'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found NST document in container: {link_text[:50] or href[:50]} -> {href[:60]}")
                tables = soup.find_all('table')
                for table in tables:
                    table_links = table.find_all('a', href=True)
                    for link in table_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        cell_text = link.find_parent(['td', 'th'])
                        cell_text = cell_text.get_text(strip=True).lower() if cell_text else ''
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in cell_text for term in 
                                        ['report', 'annual', 'quarterly', 'half-year', 'half-yearly', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found NST document in table: {link_text[:50] or href[:50]} -> {href[:60]}")
                lists = soup.find_all(['ul', 'ol'])
                for list_elem in lists:
                    list_items = list_elem.find_all('li')
                    for item in list_items:
                        item_links = item.find_all('a', href=True)
                        item_text = item.get_text(strip=True).lower()
                        for link in item_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in item_text for term in 
                                            ['report', 'annual', 'quarterly', 'half-year', 'half-yearly', 'download', 'pdf'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found NST document in list: {link_text[:50] or href[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found NST PDF link: {href[:60]}")
                script_tags = soup.find_all('script')
                for script in script_tags:
                    if script.string:
                        pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                        for match in pdf_matches:
                            pdf_url = match.group(1)
                            if not pdf_url.startswith('http'):
                                pdf_url = urljoin(url_without_hash, pdf_url)
                            fake_link = soup.new_tag('a', href=pdf_url)
                            fake_link.string = 'PDF from script'
                            if pdf_url not in [h for _, h, _ in all_links]:
                                all_links.add((fake_link, pdf_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found NST PDF in script: {pdf_url[:60]}")
                if self.logger:
                    self.logger(f"    NST search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'brazilianrareearths.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected Brazilian Rare Earths page - searching React/Next.js blocks and cards")
                quick_links_block = soup.find('div', id=re.compile(r'quick_links_block', re.I))
                if quick_links_block:
                    if self.logger:
                        self.logger(f"    Found BRE quick links block")
                    card_links = quick_links_block.find_all('a', href=True)
                    for link in card_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and any(term in link_text or term in href.lower() for term in 
                                      ['announcement', 'annual', 'report', 'presentation', 'investor']):
                            full_url = urljoin(url_without_hash, href)
                            if urlparse(full_url).netloc == urlparse(url_without_hash).netloc:
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found BRE quick link: {link_text} -> {href[:60]}")
                announcements_block = soup.find('div', id=re.compile(r'announcements_block', re.I))
                if announcements_block:
                    if self.logger:
                        self.logger(f"    Found BRE announcements block")
                    announcement_links = announcements_block.find_all('a', href=True)
                    for link in announcement_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['announcement', 'report', 'document', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found BRE announcement link: {link_text[:50] or href[:50]} -> {href[:60]}")
                    table_rows = announcements_block.find_all('tr')
                    for row in table_rows:
                        row_links = row.find_all('a', href=True)
                        row_text = row.get_text(strip=True).lower()
                        for link in row_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            is_announcement_detail = re.search(r'/announcements/\d+', href)
                            if href and (is_announcement_detail or 
                                        '.pdf' in href.lower() or 
                                        any(term in link_text or term in row_text for term in 
                                            ['announcement', 'report', 'document', 'download', 'pdf', 'quarterly', 'annual', 'presentation'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found BRE announcement in table row: {link_text[:50] or href[:50]} -> {href[:60]}")
                    table_cells = announcements_block.find_all('td')
                    for cell in table_cells:
                        cell_links = cell.find_all('a', href=True)
                        for link in cell_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            is_announcement_detail = re.search(r'/announcements/\d+', href)
                            if href and (is_announcement_detail or 
                                        '.pdf' in href.lower() or 
                                        any(term in link_text for term in 
                                            ['announcement', 'report', 'document', 'download', 'pdf', 'quarterly', 'annual', 'presentation'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found BRE announcement in table cell: {link_text[:50] or href[:50]} -> {href[:60]}")
                annual_reports_block = soup.find('div', id=re.compile(r'annual_reports_block', re.I))
                if annual_reports_block:
                    if self.logger:
                        self.logger(f"    Found BRE annual reports block")
                    report_cards = annual_reports_block.find_all('a', class_=re.compile(r'group|relative', re.I))
                    for card in report_cards:
                        href = card.get('href', '')
                        card_text = card.get_text(strip=True).lower()
                        card_children = card.find_all('a', href=True)
                        for child_link in card_children:
                            child_href = child_link.get('href', '')
                            child_text = child_link.get_text(strip=True).lower()
                            if child_href and ('.pdf' in child_href.lower() or 
                                             any(term in child_text or term in child_href.lower() for term in 
                                                 ['annual', 'report', 'shareholder', 'download', 'pdf'])):
                                full_url = urljoin(url_without_hash, child_href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((child_link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found BRE annual report in card child: {child_text[:50] or child_href[:50]} -> {child_href[:60]}")
                        if href and ('.pdf' in href.lower() or 
                                    any(term in card_text or term in href.lower() for term in 
                                        ['annual', 'report', 'shareholder', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((card, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found BRE annual report card: {card_text[:50] or href[:50]} -> {href[:60]}")
                    block_links = annual_reports_block.find_all('a', href=True)
                    for link in block_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['annual', 'report', 'shareholder', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found BRE annual report link: {link_text[:50] or href[:50]} -> {href[:60]}")
                    nested_divs = annual_reports_block.find_all('div', class_=re.compile(r'absolute|relative|overflow|block', re.I))
                    for nested_div in nested_divs:
                        nested_links = nested_div.find_all('a', href=True)
                        for link in nested_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in href.lower() for term in 
                                            ['annual', 'report', 'shareholder', 'download', 'pdf'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found BRE annual report in nested div: {link_text[:50] or href[:50]} -> {href[:60]}")
                presentations_block = soup.find('div', id=re.compile(r'investor_presentations_block', re.I))
                if presentations_block:
                    if self.logger:
                        self.logger(f"    Found BRE investor presentations block")
                    presentation_cards = presentations_block.find_all('a', class_=re.compile(r'group|relative', re.I))
                    for card in presentation_cards:
                        href = card.get('href', '')
                        card_text = card.get_text(strip=True).lower()
                        card_children = card.find_all('a', href=True)
                        for child_link in card_children:
                            child_href = child_link.get('href', '')
                            child_text = child_link.get_text(strip=True).lower()
                            if child_href and ('.pdf' in child_href.lower() or 
                                             any(term in child_text or term in child_href.lower() for term in 
                                                 ['presentation', 'investor', 'download', 'pdf'])):
                                full_url = urljoin(url_without_hash, child_href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((child_link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found BRE presentation in card child: {child_text[:50] or child_href[:50]} -> {child_href[:60]}")
                        if href and ('.pdf' in href.lower() or 
                                    any(term in card_text or term in href.lower() for term in 
                                        ['presentation', 'investor', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((card, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found BRE presentation card: {card_text[:50] or href[:50]} -> {href[:60]}")
                    block_links = presentations_block.find_all('a', href=True)
                    for link in block_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['presentation', 'investor', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found BRE presentation link: {link_text[:50] or href[:50]} -> {href[:60]}")
                    nested_divs = presentations_block.find_all('div', class_=re.compile(r'absolute|relative|overflow|block|flex', re.I))
                    for nested_div in nested_divs:
                        nested_links = nested_div.find_all('a', href=True)
                        for link in nested_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in href.lower() for term in 
                                            ['presentation', 'investor', 'download', 'pdf'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found BRE presentation in nested div: {link_text[:50] or href[:50]} -> {href[:60]}")
                all_cards = soup.find_all('a', class_=re.compile(r'group.*relative|relative.*group', re.I))
                for card in all_cards:
                    href = card.get('href', '')
                    card_text = card.get_text(strip=True).lower()
                    card_children = card.find_all('a', href=True)
                    for child_link in card_children:
                        child_href = child_link.get('href', '')
                        child_text = child_link.get_text(strip=True).lower()
                        if child_href and ('.pdf' in child_href.lower() or 
                                         any(term in child_text or term in child_href.lower() for term in 
                                             ['report', 'annual', 'quarterly', 'presentation', 'investor', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, child_href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((child_link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found BRE document in card child: {child_text[:50] or child_href[:50]} -> {child_href[:60]}")
                    if href and ('.pdf' in href.lower() or 
                                any(term in card_text or term in href.lower() for term in 
                                    ['report', 'annual', 'quarterly', 'presentation', 'investor', 'download', 'pdf'])):
                        full_url = urljoin(url_without_hash, href)
                        if full_url not in [h for _, h, _ in all_links]:
                            all_links.add((card, full_url, url_without_hash))
                            if self.logger:
                                self.logger(f"      Found BRE card link: {card_text[:50] or href[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found BRE PDF link: {href[:60]}")
                grid_containers = soup.find_all('div', class_=re.compile(r'grid', re.I))
                for grid in grid_containers:
                    grid_links = grid.find_all('a', href=True)
                    for link in grid_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['report', 'annual', 'quarterly', 'presentation', 'investor', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found BRE document in grid: {link_text[:50] or href[:50]} -> {href[:60]}")
                if self.logger:
                    self.logger(f"    BRE search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'fireflymetals.com.au' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected FireFly Metals page - searching Elementor containers and child tags")
                widget_containers = soup.find_all('div', class_=re.compile(r'elementor-widget-container', re.I))
                if widget_containers:
                    if self.logger:
                        self.logger(f"    Found {len(widget_containers)} Elementor widget containers on FFM page")
                    for widget in widget_containers:
                        widget_links = widget.find_all('a', href=True)
                        for link in widget_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in href.lower() for term in 
                                            ['report', 'annual', 'quarterly', 'half-year', 'half-yearly', 'interim', 
                                             'presentation', 'financial', 'download', 'document', 'shareholder', 'pdf'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found FFM document in widget container: {link_text[:50] or href[:50]} -> {href[:60]}")
                elementor_children = soup.find_all('div', class_=re.compile(r'e-con-full.*e-con.*e-child|elementor-element.*e-con-full', re.I))
                if not elementor_children:
                    elementor_children = soup.find_all('div', attrs={'data-id': True, 'data-element_type': 'container'})
                if elementor_children:
                    if self.logger:
                        self.logger(f"    Found {len(elementor_children)} Elementor child containers on FFM page")
                    for child in elementor_children:
                        child_links = child.find_all('a', href=True)
                        for link in child_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in href.lower() for term in 
                                            ['report', 'annual', 'quarterly', 'half-year', 'half-yearly', 'interim', 
                                             'presentation', 'financial', 'download', 'document', 'shareholder', 'pdf'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found FFM document in child container: {link_text[:50] or href[:50]} -> {href[:60]}")
                elementor_containers = soup.find_all('div', class_=re.compile(r'elementor', re.I))
                if elementor_containers:
                    if self.logger:
                        self.logger(f"    Found {len(elementor_containers)} total Elementor containers on FFM page")
                    for container in elementor_containers:
                        if container in widget_containers or container in elementor_children:
                            continue
                        container_links = container.find_all('a', href=True)
                        for link in container_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in href.lower() for term in 
                                            ['report', 'annual', 'quarterly', 'half-year', 'half-yearly', 'interim', 
                                             'presentation', 'financial', 'download', 'document', 'shareholder'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found FFM document in Elementor container: {link_text[:50] or href[:50]} -> {href[:60]}")
                elementor_inners = soup.find_all('div', class_=re.compile(r'e-con-inner', re.I))
                for inner in elementor_inners:
                    inner_links = inner.find_all('a', href=True)
                    for link in inner_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['report', 'annual', 'quarterly', 'half-year', 'presentation', 'financial', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found FFM document in Elementor inner: {link_text[:50] or href[:50]} -> {href[:60]}")
                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href and href not in [h for _, h, _ in all_links]:
                        full_url = urljoin(url_without_hash, href)
                        all_links.add((link, full_url, url_without_hash))
                        if self.logger:
                            self.logger(f"      Found FFM PDF link: {href[:60]}")
                tables = soup.find_all('table')
                for table in tables:
                    table_links = table.find_all('a', href=True)
                    for link in table_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text for term in 
                                        ['report', 'annual', 'quarterly', 'half-year', 'download', 'pdf'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found FFM document in table: {link_text[:50] or href[:50]} -> {href[:60]}")
                lists = soup.find_all(['ul', 'ol'])
                for list_elem in lists:
                    list_items = list_elem.find_all('li')
                    for item in list_items:
                        item_links = item.find_all('a', href=True)
                        item_text = item.get_text(strip=True).lower()
                        for link in item_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True).lower()
                            if href and ('.pdf' in href.lower() or 
                                        any(term in link_text or term in item_text for term in 
                                            ['report', 'annual', 'quarterly', 'half-year', 'download', 'pdf'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found FFM document in list: {link_text[:50] or href[:50]} -> {href[:60]}")
                paragraphs = soup.find_all(['p', 'div'], class_=re.compile(r'text|content|description', re.I))
                for para in paragraphs:
                    para_links = para.find_all('a', href=True)
                    for link in para_links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        para_text = para.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in para_text for term in 
                                        ['report', 'annual', 'quarterly', 'half-year', 'download', 'pdf', 'document'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found FFM document in text content: {link_text[:50] or href[:50]} -> {href[:60]}")
                if self.logger:
                    self.logger(f"    FFM search complete - found {len([h for _, h, _ in all_links])} document links")
            if 'newmont.com' in url_without_hash.lower():
                if self.logger:
                    self.logger(f"    Detected Newmont page - using Newmont-specific detection")
                    self.logger(f"    URL: {url_without_hash}")
                doc_listing_container = soup.find('div', class_=re.compile(r'document-listing.*result', re.I))
                doc_listing = None
                if doc_listing_container:
                    doc_listing = doc_listing_container.find('ul', class_=re.compile(r'result-item', re.I))
                if not doc_listing:
                    doc_listing = soup.find('ul', class_=re.compile(r'document-listing.*result-item', re.I))
                if not doc_listing:
                    doc_listing_container = soup.find('div', class_=re.compile(r'document-listing', re.I))
                    if doc_listing_container:
                        doc_listing = doc_listing_container.find('ul', class_=re.compile(r'result-item', re.I))
                if not doc_listing:
                    doc_listing = soup.find('ul', class_=re.compile(r'result-item', re.I))
                if self.logger:
                    if doc_listing:
                        self.logger(f"    Found document listing ul element")
                    else:
                        self.logger(f"    Document listing ul not found, checking for results container...")
                        results_div = soup.find('div', class_=re.compile(r'document-listing.*result', re.I))
                        if results_div:
                            self.logger(f"    Found document-listing__results container but no ul inside")
                            all_lis = soup.find_all('li')
                            self.logger(f"    Found {len(all_lis)} total <li> elements on page")
                        else:
                            self.logger(f"    No document-listing__results container found")
                if doc_listing:
                    if self.logger:
                        self.logger(f"    Found Newmont document listing structure")
                    list_items = doc_listing.find_all('li')
                    if self.logger:
                        self.logger(f"    Found {len(list_items)} document items in listing")
                    for li in list_items:
                        li_text = li.get_text(strip=True)
                        if not li_text:
                            continue
                        download_link = None
                        all_links_in_li = li.find_all('a', href=True)
                        for link in all_links_in_li:
                            link_text = link.get_text(strip=True).lower()
                            if 'download' in link_text or '.pdf' in link.get('href', '').lower():
                                download_link = link
                                break
                        if not download_link and all_links_in_li:
                            download_link = all_links_in_li[0]
                        if not download_link:
                            pdf_links_in_li = li.find_all('a', href=re.compile(r'\.pdf', re.I))
                            if pdf_links_in_li:
                                download_link = pdf_links_in_li[0]
                        if download_link:
                            href = download_link.get('href', '')
                            if href:
                                full_url = urljoin(url_without_hash, href)
                                fake_link = soup.new_tag('a', href=full_url)
                                fake_link.string = li_text
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((fake_link, full_url, url_without_hash))
                                    if self.logger:
                                        title_match = re.search(r'^(.+?)\s+\d{1,2}\s+\w{3}\s+\d{4}', li_text)
                                        title = title_match.group(1).strip() if title_match else li_text[:50]
                                        self.logger(f"      Found Newmont document: {title} -> {href[:60]}")
                        else:
                            onclick = li.get('onclick', '')
                            if onclick and ('.pdf' in onclick.lower() or 'download' in onclick.lower()):
                                url_match = re.search(r'["\']([^"\']+\.pdf[^"\']*)["\']', onclick)
                                if url_match:
                                    href = url_match.group(1)
                                    full_url = urljoin(url_without_hash, href)
                                    fake_link = soup.new_tag('a', href=full_url)
                                    fake_link.string = li_text
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((fake_link, full_url, url_without_hash))
                                        if self.logger:
                                            title_match = re.search(r'^(.+?)\s+\d{1,2}\s+\w{3}\s+\d{4}', li_text)
                                            title = title_match.group(1).strip() if title_match else li_text[:50]
                                            self.logger(f"      Found Newmont document (onclick): {title} -> {href[:60]}")
                tables = soup.find_all('table')
                if self.logger and len(tables) > 0:
                    self.logger(f"    Found {len(tables)} tables on Newmont page")
                for table in tables:
                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        for cell in cells:
                            links = cell.find_all('a', href=True)
                            for link in links:
                                href = link.get('href', '')
                                link_text = link.get_text(strip=True).lower()
                                cell_text = cell.get_text(strip=True).lower()
                                if href and ('.pdf' in href.lower() or 
                                            any(term in link_text or term in cell_text for term in 
                                                ['annual', 'report', 'quarterly', '10-k', '10-q', 'form', 
                                                 'filing', 'presentation', 'earnings', 'financial', 'download'])):
                                    full_url = urljoin(url_without_hash, href)
                                    if full_url not in [h for _, h, _ in all_links]:
                                        all_links.add((link, full_url, url_without_hash))
                                        if self.logger:
                                            self.logger(f"      Found Newmont document in table: {link_text[:50]} -> {href[:60]}")
                doc_containers = soup.find_all(['div', 'section', 'article'], 
                                             class_=re.compile(r'(document|report|filing|download|content|list|item)', re.I))
                if self.logger and len(doc_containers) > 0:
                    self.logger(f"    Found {len(doc_containers)} document containers on Newmont page")
                for container in doc_containers:
                    links = container.find_all('a', href=True)
                    for link in links:
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True).lower()
                        container_text = container.get_text(strip=True).lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in container_text for term in 
                                        ['annual', 'report', 'quarterly', '10-k', '10-q', 'form', 
                                         'filing', 'presentation', 'earnings', 'financial', 'download'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Newmont document in container: {link_text[:50]} -> {href[:60]}")
                if self.logger:
                    if not doc_listing:
                        self.logger(f"    Document listing structure not found, searching entire page for document links")
                    elif len(all_links) == 0:
                        self.logger(f"    Document listing found but no links extracted, trying fallback methods")
                if not doc_listing or len(all_links) == 0:
                    results_div = soup.find('div', class_=re.compile(r'document-listing.*result', re.I))
                    if results_div:
                        if self.logger:
                            self.logger(f"    Found document-listing__results container, extracting links")
                        results_links = results_div.find_all('a', href=True)
                        for link in results_links:
                            href = link.get('href', '')
                            link_text = link.get_text(strip=True)
                            if href and ('download' in link_text.lower() or '.pdf' in href.lower() or 
                                        any(term in link_text.lower() for term in ['mb', 'kb', 'download'])):
                                full_url = urljoin(url_without_hash, href)
                                if full_url not in [h for _, h, _ in all_links]:
                                    all_links.add((link, full_url, url_without_hash))
                                    if self.logger:
                                        self.logger(f"      Found Newmont document link in results: {link_text[:50] or href[:50]} -> {href[:60]}")
                    all_lis = soup.find_all('li')
                    for li in all_lis:
                        li_text = li.get_text(strip=True)
                        if li_text and len(li_text) > 20:
                            if (re.search(r'\d{1,2}\s+\w{3}\s+\d{4}', li_text) and
                                any(term in li_text.lower() for term in ['mb', 'kb', 'download', 'report', 'announcement'])):
                                download_link = li.find('a', href=True)
                                if download_link:
                                    href = download_link.get('href', '')
                                    if href:
                                        full_url = urljoin(url_without_hash, href)
                                        fake_link = soup.new_tag('a', href=full_url)
                                        fake_link.string = li_text
                                        if full_url not in [h for _, h, _ in all_links]:
                                            all_links.add((fake_link, full_url, url_without_hash))
                                            if self.logger:
                                                title_match = re.search(r'^(.+?)\s+\d{1,2}\s+\w{3}\s+\d{4}', li_text)
                                                title = title_match.group(1).strip() if title_match else li_text[:50]
                                                self.logger(f"      Found Newmont document in li: {title} -> {href[:60]}")
                all_page_links = soup.find_all('a', href=True)
                if self.logger and len(all_page_links) > 0 and len(all_links) == 0:
                    self.logger(f"    Found {len(all_page_links)} total links on Newmont page, searching for document links")
                for link in all_page_links:
                    href = link.get('href', '')
                    if href:
                        href_lower = href.lower()
                        link_text = link.get_text(strip=True).lower()
                        if ('.pdf' in href_lower or 
                            any(term in href_lower for term in ['annual-report', 'quarterly-report', '10-k', '10-q', 
                                                                 'form-10', 'filing', 'presentation', 'earnings']) or
                            any(term in link_text for term in ['annual report', 'quarterly', '10-k', '10-q', 
                                                               'form 10', 'filing', 'presentation', 'earnings', 'download'])):
                            full_url = urljoin(url_without_hash, href)
                            if full_url not in [h for _, h, _ in all_links]:
                                all_links.add((link, full_url, url_without_hash))
                                if self.logger:
                                    self.logger(f"      Found Newmont document link: {link_text[:50] or href[:50]} -> {href[:60]}")
            pdf_links = soup.find_all('a', href=re.compile(r'\.pdf$', re.I))
            for link in pdf_links:
                href = link.get('href', '')
                if href:
                    all_links.add((link, href, url_without_hash))
            doc_keywords = [
                'annual', 'report', 'annual report', 'annual financial', 'appendix 4e', 'appendix 4d',
                'quarterly', 'quarter', 'q1', 'q2', 'q3', 'q4', 'activities report', 'cashflow', 'cash flow',
                'half-year', 'half year', 'interim', 'interim report', 'h1', 'h2',
                'financial', 'filing', '10-k', '10-q', 'form',
                'market update', 'investor update', 'investor material', 'investor briefing',
                'presentation', 'investor', 'results', 'investor day', 'conference deck', 'analyst presentation',
                'results presentation', 'corporate presentation', 'agm presentation',
                'jorc', 'resource', 'reserve', 'ore reserve', 'mineral resource', 'resource statement',
                'reserve statement', 'jorc update', 'resource upgrade', 'reserve upgrade',
                'earnings', 'transcript', 'webcast', 'call', 'earnings call', 'conference call', 'results call',
                'conference', 'deck', 'asx', 'announcement', 'activities'
            ]
            for keyword in doc_keywords:
                keyword_links = soup.find_all('a', href=re.compile(keyword, re.I))
                for link in keyword_links:
                    href = link.get('href', '')
                    link_text = link.get_text().lower()
                    if href and ('.pdf' in href.lower() or 'download' in href.lower() or 
                                keyword in href.lower() or any(kw in link_text for kw in doc_keywords)):
                        if href not in [h for _, h, _ in all_links]:
                            all_links.add((link, href, url_without_hash))
            text_pattern_links = soup.find_all('a', string=re.compile(r'annual\s+report|half[- ]?year|quarterly|interim', re.I))
            for link in text_pattern_links:
                href = link.get('href', '')
                if href:
                    if href not in [h for _, h, _ in all_links]:
                        all_links.add((link, href, url_without_hash))
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    for cell in cells:
                        links = cell.find_all('a', href=True)
                        for link in links:
                            href = link.get('href', '')
                            text = cell.get_text().lower()
                            if href and any(term in text for term in doc_keywords):
                                if href not in [h for _, h, _ in all_links]:
                                    all_links.add((link, href, url_without_hash))
            lists = soup.find_all(['ul', 'ol'])
            for list_elem in lists:
                items = list_elem.find_all('li')
                for item in items:
                    links = item.find_all('a', href=True)
                    for link in links:
                        href = link.get('href', '')
                        text = item.get_text().lower()
                        if href and any(term in text for term in doc_keywords):
                            if href not in [h for _, h, _ in all_links]:
                                all_links.add((link, href, url))
            containers = soup.find_all(['div', 'section', 'article'], 
                                     class_=re.compile(r'(report|document|download|financial|investor|filing|annual|quarterly|announcement|asx)', re.I))
            for container in containers:
                links = container.find_all('a', href=True)
                for link in links:
                    href = link.get('href', '')
                    if href:
                        if href not in [h for _, h, _ in all_links]:
                            all_links.add((link, href, url_without_hash))
            card_elements = soup.find_all('div', class_=re.compile(r'card|module', re.I))
            for card in card_elements:
                card_text = card.get_text().lower().strip()
                if any(term in card_text for term in ['annual report', 'announcement', 'financial report']):
                    parent_link = card.find_parent('a', href=True)
                    if parent_link:
                        href = parent_link.get('href', '')
                        if href and not href.startswith('#') and not href.startswith('javascript:'):
                            if href not in [h for _, h, _ in all_links]:
                                all_links.add((parent_link, href, url))
                                continue
                    link_container = card.find_parent(['a', 'div'], class_=re.compile(r'link|clickable|card', re.I))
                    if link_container and link_container.name == 'a' and link_container.get('href'):
                        href = link_container.get('href')
                        if href and not href.startswith('#') and not href.startswith('javascript:'):
                            if href not in [h for _, h, _ in all_links]:
                                all_links.add((link_container, href, url))
                                continue
                    for attr in ['data-href', 'data-url', 'data-link', 'href', 'onclick']:
                        attr_value = card.get(attr)
                        if attr_value:
                            if attr == 'onclick' and 'href' in attr_value.lower():
                                url_match = re.search(r'["\']([^"\']+)["\']', attr_value)
                                if url_match:
                                    href = url_match.group(1)
                                else:
                                    continue
                            else:
                                href = attr_value
                            if href and not href.startswith('#') and not href.startswith('javascript:'):
                                fake_link = soup.new_tag('a', href=href)
                                fake_link.string = card_text
                                if href not in [h for _, h, _ in all_links]:
                                    all_links.add((fake_link, href, url))
                                break
                    if not parent_link:
                        next_sibling = card.find_next_sibling(['a', 'div'])
                        if next_sibling and next_sibling.name == 'a' and next_sibling.get('href'):
                            href = next_sibling.get('href')
                            if href and not href.startswith('#') and not href.startswith('javascript:'):
                                if href not in [h for _, h, _ in all_links]:
                                    all_links.add((next_sibling, href, url))
                        else:
                            parent_container = card.find_parent(['div', 'section'])
                            if parent_container:
                                nearby_links = parent_container.find_all('a', href=True, limit=3)
                                for nearby_link in nearby_links:
                                    href = nearby_link.get('href', '')
                                    if href and not href.startswith('#') and not href.startswith('javascript:'):
                                        if any(term in nearby_link.get_text().lower() for term in ['annual', 'announcement', 'report']):
                                            if href not in [h for _, h, _ in all_links]:
                                                all_links.add((nearby_link, href, url))
                                                break
            quick_links_block = soup.find('div', id='quick_links_block')
            if quick_links_block:
                if self.logger:
                    self.logger(f"    Found quick_links_block - following navigation cards")
                quick_link_cards = quick_links_block.find_all('a', href=True)
                for card_link in quick_link_cards:
                    href = card_link.get('href', '')
                    card_text = card_link.get_text().lower().strip()
                    if href and not href.startswith('#') and not href.startswith('javascript:'):
                        if any(term in card_text for term in ['announcement', 'annual report', 'presentation', 
                                                              'financial report', 'quarterly', 'half-year']):
                            pass
            block_ids = ['annual_reports_block', 'investor_presentations_block', 'announcements_block', 
                        'financial_reports_block', 'reports_block', 'presentations_block']
            block_links_found = 0
            for block_id in block_ids:
                block = soup.find('div', id=block_id)
                if block:
                    if self.logger:
                        self.logger(f"    Found block: {block_id}")
                    block_links = []
                    direct_links = block.find_all('a', href=True)
                    block_links.extend(direct_links)
                    grids_in_block = block.find_all(['div', 'section'], class_=re.compile(r'grid', re.I))
                    for grid in grids_in_block:
                        grid_links = grid.find_all('a', href=True)
                        for gl in grid_links:
                            if gl not in block_links:
                                block_links.append(gl)
                    all_anchors = block.find_all('a')
                    for anchor in all_anchors:
                        href = anchor.get('href', '')
                        if href:
                            existing_hrefs = [l.get('href', '') for l in block_links]
                            if href not in existing_hrefs:
                                block_links.append(anchor)
                    pattern_links = block.find_all('a', href=re.compile(r'/announcements/\d+|\.pdf|annual|report|presentation', re.I))
                    for pl in pattern_links:
                        pl_href = pl.get('href', '')
                        if pl_href and pl not in block_links:
                            block_links.append(pl)
                    href_elements = block.find_all(attrs={'href': True})
                    for elem in href_elements:
                        if elem.name != 'a':
                            href = elem.get('href', '')
                            if href and re.search(r'/announcements/\d+|\.pdf', href, re.I):
                                fake_link = soup.new_tag('a', href=href)
                                fake_link.string = elem.get_text(strip=True)
                                if href not in [l.get('href', '') for l in block_links]:
                                    block_links.append(fake_link)
                    if self.logger:
                        self.logger(f"      Found {len(block_links)} anchor tags in {block_id} (direct: {len(direct_links)}, from grids: {len(grids_in_block)})")
                        if len(block_links) == 0:
                            block_html = str(block)[:500]
                            self.logger(f"      Debug: Block HTML preview: {block_html}...")
                            all_elements = block.find_all(True)
                            self.logger(f"      Debug: Block has {len(all_elements)} total elements")
                            if len(grids_in_block) == 0:
                                self.logger(f"      Debug: No grids found in block")
                    for link in block_links:
                        href = link.get('href', '')
                        if href and not href.startswith('#') and not href.startswith('javascript:'):
                            link_text = ''
                            all_text_elements = link.find_all(['div', 'span', 'p', 'h1', 'h2', 'h3', 'h4', 'strong', 'b'])
                            special_elements = link.find_all(['div', 'span'], class_=re.compile(r'absolute|z-20|z-10|gradient|opacity', re.I))
                            for special_elem in special_elements:
                                if special_elem not in all_text_elements:
                                    all_text_elements.append(special_elem)
                            for elem in all_text_elements:
                                elem_text = elem.get_text(strip=True)
                                if elem_text and len(elem_text) > 5:
                                    if (re.search(r'\d{4}', elem_text) or re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', elem_text)):
                                        if any(term in elem_text.lower() for term in 
                                              ['annual', 'report', 'presentation', 'quarterly', 'half', 'shareholder', 
                                               'agm', 'corporate', 'announcement', 'update', 'activities', 'bauxite', 
                                               'ceasing', 'substantial', 'holder', 'change']):
                                            link_text = elem_text
                                            break
                            if not link_text:
                                for elem in all_text_elements:
                                    elem_text = elem.get_text(strip=True)
                                    if elem_text and len(elem_text) > 10:
                                        if any(term in elem_text.lower() for term in 
                                              ['annual', 'report', 'presentation', 'quarterly', 'half', 'shareholder', 
                                               'agm', 'corporate', 'announcement', 'update', 'activities', 'bauxite',
                                               'ceasing', 'substantial', 'holder', 'change']):
                                            link_text = elem_text
                                            break
                            if not link_text:
                                all_text = link.get_text(separator=' ', strip=True)
                                text_parts = re.split(r'\s{2,}|\n', all_text)
                                for part in sorted(text_parts, key=len, reverse=True):
                                    part = part.strip()
                                    if len(part) > 10 and part.lower() not in ['view', 'download', 'read more', 'link']:
                                        link_text = part
                                        break
                            if not link_text:
                                link_text = link.get_text(separator=' ', strip=True)
                                link_text = re.sub(r'\s+', ' ', link_text).strip()
                                if len(link_text) < 5 or link_text.lower() in ['view', 'download', 'read more', 'link']:
                                    link_text = ''
                            is_announcement_detail = re.search(r'/announcements/\d+', href)
                            if href:
                                if is_announcement_detail:
                                    block_links_found += 1
                                    if self.logger:
                                        display_text = link_text[:60] if link_text else href[:60]
                                        self.logger(f"      Found announcement detail link: {display_text}...")
                                elif link_text or href.lower().endswith('.pdf') or 'pdf' in href.lower():
                                    if href not in [h for _, h, _ in all_links]:
                                        all_links.add((link, href, url_without_hash))
                                        block_links_found += 1
                                        if self.logger:
                                            display_text = link_text[:60] if link_text else href[:60]
                                            self.logger(f"      Found document link: {display_text}...")
            if self.logger and block_links_found > 0:
                self.logger(f"    Found {block_links_found} document links in blocks")
            grids = soup.find_all(['div', 'section'], class_=re.compile(r'grid', re.I))
            for grid in grids:
                grid_links = grid.find_all('a', href=True)
                for link in grid_links:
                    href = link.get('href', '')
                    link_text = link.get_text(strip=True).lower()
                    if href and (re.search(r'\d{4}', link_text) or
                                any(term in link_text for term in ['annual report', 'presentation', 'quarterly', 'half year'])):
                        if href not in [h for _, h, _ in all_links]:
                            all_links.add((link, href, url_without_hash))
            announcement_detail_links = []
            seen_hrefs = set()
            page_ann_links = soup.find_all('a', href=re.compile(r'/announcements/\d+', re.I))
            for link in page_ann_links:
                href = link.get('href', '')
                if href and href not in seen_hrefs:
                    announcement_detail_links.append(link)
                    seen_hrefs.add(href)
            for block_id in block_ids:
                block = soup.find('div', id=block_id)
                if block:
                    block_ann_links = block.find_all('a', href=re.compile(r'/announcements/\d+', re.I))
                    for link in block_ann_links:
                        href = link.get('href', '')
                        if href and href not in seen_hrefs:
                            announcement_detail_links.append(link)
                            seen_hrefs.add(href)
            if self.logger:
                if len(announcement_detail_links) > 0:
                    self.logger(f"    Found {len(announcement_detail_links)} announcement detail page links")
                else:
                    all_page_links = soup.find_all('a', href=True)
                    self.logger(f"    Debug: Page has {len(all_page_links)} total links, but 0 announcement detail links")
                    page_text = soup.get_text()
                    if 'announcements_block' in page_text.lower() and len(announcement_detail_links) == 0:
                        self.logger(f"    Warning: announcements_block found in page but no links - content may be JavaScript-rendered")
            for link in announcement_detail_links:
                href = link.get('href', '')
                if href:
                    full_url = urljoin(url_without_hash, href)
                    if full_url not in visited_urls:
                        link_text = ''
                        all_text_elements = link.find_all(['div', 'span', 'p', 'h1', 'h2', 'h3', 'h4'])
                        for elem in all_text_elements:
                            elem_text = elem.get_text(strip=True)
                            if elem_text and len(elem_text) > 5:
                                if (re.search(r'\d{4}', elem_text) or 
                                    any(term in elem_text.lower() for term in ['annual', 'report', 'presentation', 'announcement'])):
                                    link_text = elem_text
                                    break
                        if not link_text:
                            link_text = link.get_text(strip=True)
                        if self.logger:
                            display_text = link_text[:50] if link_text else href
                            self.logger(f"  Following announcement detail page: {display_text}...")
                        detail_docs = self._scrape_announcement_detail_page(full_url, ticker, date_from_dt, date_to_dt, visited_urls)
                        documents.extend(detail_docs)
                        visited_urls.add(full_url)
            announcement_containers = soup.find_all(['div', 'section'], 
                                                   class_=re.compile(r'announcement|asx', re.I))
            for container in announcement_containers:
                pdf_links = container.find_all('a', href=re.compile(r'\.pdf|download|attachment', re.I))
                for link in pdf_links:
                    href = link.get('href', '')
                    if href:
                        if href not in [h for _, h, _ in all_links]:
                            all_links.add((link, href, url_without_hash))
            pdf_count = 0
            for link, href, base_url in all_links:
                if 'reliance.com' in href.lower() and 'event-details' in href.lower():
                    full_url = urljoin(base_url, href)
                    if full_url not in visited_urls:
                        if self.logger:
                            link_text = link.get_text(strip=True)[:50] if link else href[:50]
                            self.logger(f"  Scraping Reliance event detail page: {link_text}...")
                        event_docs = self._scrape_announcement_detail_page(full_url, ticker, date_from_dt, date_to_dt, visited_urls)
                        documents.extend(event_docs)
                        visited_urls.add(full_url)
                        continue
                doc_info = self._process_link(link, href, base_url, ticker, date_from_dt, date_to_dt)
                if doc_info:
                    documents.append(doc_info)
                    pdf_count += 1
            total_docs = len(documents)
            if self.logger:
                if total_docs > 0:
                    self.logger(f"  Found {total_docs} documents total")
                elif pdf_count > 0:
                    self.logger(f"    Found {pdf_count} PDF documents on this page")
                else:
                    self.logger(f"    Found 0 documents (processed {len(all_links)} direct links)")
                    if len(all_links) > 0 and 'newmont.com' in url_without_hash.lower():
                        sample_links = list(all_links)[:5]
                        self.logger(f"    Debug: Sample links found (first 5):")
                        for link, href, _ in sample_links:
                            link_text = link.get_text(strip=True)[:40] if link else href[:40]
                            self.logger(f"      - {link_text} -> {href[:60]}")
        except Exception as e:
            if self.logger:
                self.logger(f"    Error scraping page {url}: {str(e)}")
            else:
                print(f"Error scraping page {url}: {str(e)}")
        return documents
    def _scrape_announcement_detail_page(self, url: str, ticker: str, date_from_dt: datetime, date_to_dt: datetime, visited_urls: set) -> List[Dict]:
        """Scrape an announcement detail page to find the embedded PDF"""
        documents = []
        try:
            if url in visited_urls:
                return documents
            visited_urls.add(url)
            page_source = self._get_page_source(url)
            if not page_source:
                return documents
            soup = BeautifulSoup(page_source, 'html.parser')
            title = ''
            doc_date = date_from_dt
            title_elem = soup.find(['h1', 'h2', 'h3'], class_=re.compile(r'title|heading', re.I))
            if not title_elem:
                title_elem = soup.find(['h1', 'h2', 'h3'])
            if title_elem:
                title = title_elem.get_text(strip=True)
            page_text = soup.get_text()
            date_match = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', page_text)
            if date_match:
                try:
                    day = int(date_match.group(1))
                    month = int(date_match.group(2))
                    year = int(date_match.group(3))
                    if 2020 <= year <= 2026 and 1 <= month <= 12 and 1 <= day <= 31:
                        doc_date = datetime(year, month, day)
                except:
                    pass
            if doc_date == date_from_dt:
                released_match = re.search(r'Released\s+(\d{1,2})\s+(\w{3})\s+(\d{4})', page_text, re.I)
                if released_match:
                    try:
                        day = int(released_match.group(1))
                        month_name = released_match.group(2).lower()[:3]
                        year = int(released_match.group(3))
                        month_map = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
                                   'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12}
                        if month_name in month_map:
                            doc_date = datetime(year, month_map[month_name], day)
                    except:
                        pass
            pdf_url = None
            download_links = soup.find_all('a', href=re.compile(r'\.pdf|download', re.I))
            for link in download_links:
                href = link.get('href', '')
                link_text = link.get_text().lower()
                if href and ('.pdf' in href.lower() or 'download' in link_text or 'pdf' in link_text):
                    pdf_url = urljoin(url, href)
                    break
            if not pdf_url:
                script_tags = soup.find_all('script')
                for script in script_tags:
                    if script.string:
                        pdf_match = re.search(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                        if pdf_match:
                            pdf_url = pdf_match.group(1)
                            if not pdf_url.startswith('http'):
                                pdf_url = urljoin(url, pdf_url)
                            break
            if not pdf_url:
                react_pdf_div = soup.find('div', class_=re.compile(r'react-pdf', re.I))
                if react_pdf_div:
                    parent = react_pdf_div.find_parent(['div', 'section'])
                    if parent:
                        data_pdf = parent.get('data-pdf') or parent.get('data-src') or parent.get('data-url')
                        if data_pdf:
                            pdf_url = urljoin(url, data_pdf)
            if not pdf_url and ('reliance.com' in url.lower()):
                pdf_viewer = soup.find('div', class_=re.compile(r'evergreen-pdfviewer|pdfviewer', re.I))
                if pdf_viewer:
                    download_link = pdf_viewer.find('a', href=True, string=re.compile(r'download|pdf', re.I))
                    if download_link:
                        href = download_link.get('href', '')
                        if href:
                            pdf_url = urljoin(url, href)
                    else:
                        pdf_link = pdf_viewer.find('a', href=re.compile(r'\.pdf', re.I))
                        if pdf_link:
                            pdf_url = urljoin(url, pdf_link.get('href', ''))
                if not pdf_url:
                    event_links = soup.find_all('a', href=True)
                    for link in event_links:
                        href = link.get('href', '')
                        link_text = link.get_text().lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['presentation', 'transcript', 'webcast', 'download', 'pdf'])):
                            pdf_url = urljoin(url, href)
                            break
            if not pdf_url and ('brazilianrareearths.com' in url.lower()):
                if self.logger:
                    self.logger(f"      Scraping BRE announcement detail page for PDFs: {url}")
                download_buttons = soup.find_all('a', href=True, string=re.compile(r'download|pdf|view|attachment', re.I))
                for button in download_buttons:
                    href = button.get('href', '')
                    if href and ('.pdf' in href.lower() or 'download' in href.lower() or 'attachment' in href.lower()):
                        pdf_url = urljoin(url, href)
                        if self.logger:
                            self.logger(f"        Found BRE PDF download button: {href[:60]}")
                        break
                if not pdf_url:
                    content_areas = soup.find_all(['div', 'section', 'article'], 
                                                 class_=re.compile(r'content|article|detail|main|announcement|document', re.I))
                    for area in content_areas:
                        area_links = area.find_all('a', href=re.compile(r'\.pdf|download|attachment', re.I))
                        for link in area_links:
                            href = link.get('href', '')
                            link_text = link.get_text().lower()
                            if href and ('.pdf' in href.lower() or 'download' in link_text or 'attachment' in link_text):
                                pdf_url = urljoin(url, href)
                                if self.logger:
                                    self.logger(f"        Found BRE PDF in content: {href[:60]}")
                                break
                        if pdf_url:
                            break
                if not pdf_url:
                    iframes = soup.find_all('iframe', src=True)
                    for iframe in iframes:
                        src = iframe.get('src', '')
                        if src and '.pdf' in src.lower():
                            pdf_url = urljoin(url, src)
                            if self.logger:
                                self.logger(f"        Found BRE PDF in iframe: {src[:60]}")
                            break
                if not pdf_url:
                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string:
                            pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                            for match in pdf_matches:
                                potential_url = match.group(1)
                                if not potential_url.startswith('http'):
                                    potential_url = urljoin(url, potential_url)
                                pdf_url = potential_url
                                if self.logger:
                                    self.logger(f"        Found BRE PDF in script: {potential_url[:60]}")
                                break
                        if pdf_url:
                            break
                if not pdf_url:
                    ann_id_match = re.search(r'/announcements/(\d+)', url)
                    if ann_id_match:
                        ann_id = ann_id_match.group(1)
                        base_domain = urlparse(url).scheme + '://' + urlparse(url).netloc
                        possible_urls = [
                            f"{base_domain}/api/announcements/{ann_id}/pdf",
                            f"{base_domain}/api/announcements/{ann_id}/document",
                            f"{base_domain}/api/announcements/{ann_id}/attachment",
                            f"{base_domain}/announcements/{ann_id}/pdf",
                            f"{base_domain}/announcements/{ann_id}/document.pdf",
                            f"{base_domain}/announcements/{ann_id}/attachment.pdf",
                            f"{base_domain}/documents/{ann_id}.pdf",
                            f"{base_domain}/files/{ann_id}.pdf",
                        ]
                        for test_url in possible_urls:
                            try:
                                test_response = self.download_session.head(test_url, timeout=10, allow_redirects=True)
                                if test_response.status_code == 200 and 'pdf' in test_response.headers.get('Content-Type', '').lower():
                                    pdf_url = test_url
                                    if self.logger:
                                        self.logger(f"        Found BRE PDF via API pattern: {test_url[:60]}")
                                    break
                            except:
                                continue
                if not pdf_url:
                    all_links = soup.find_all('a', href=True)
                    for link in all_links:
                        href = link.get('href', '')
                        link_text = link.get_text().lower()
                        if href and ('.pdf' in href.lower() or 
                                    any(term in link_text or term in href.lower() for term in 
                                        ['attachment', 'document', 'download', 'pdf', 'file'])):
                            pdf_url = urljoin(url, href)
                            if self.logger:
                                self.logger(f"        Found BRE PDF link: {href[:60]}")
                            break
            if not pdf_url and ('webservices.weblink.com.au' in url.lower() and 'article.aspx' in url.lower()):
                if self.logger:
                    self.logger(f"      Scraping Weblink article page for PDFs: {url}")
                all_links_method1 = soup.find_all('a', href=True)
                for link in all_links_method1:
                    href = link.get('href', '')
                    link_text = link.get_text().lower()
                    if href and ('.pdf' in href.lower() or 
                                'download' in link_text or 
                                'attachment' in link_text or 
                                'pdf' in link_text or
                                'file' in link_text or
                                any(term in href.lower() for term in ['download', 'attachment', 'file', 'document', 'pdf', '.pdf'])):
                        pdf_url = urljoin(url, href)
                        if self.logger:
                            self.logger(f"        Found Weblink PDF link (Method 1): {href[:60]}")
                        break
                if not pdf_url:
                    onclick_links = soup.find_all('a', onclick=True)
                    for link in onclick_links:
                        onclick = link.get('onclick', '').lower()
                        href = link.get('href', '')
                        if onclick and ('pdf' in onclick or 'download' in onclick or 'attachment' in onclick):
                            url_match = re.search(r'["\']([^"\']*\.pdf[^"\']*)["\']', onclick, re.I)
                            if url_match:
                                pdf_url = urljoin(url, url_match.group(1))
                                if self.logger:
                                    self.logger(f"        Found Weblink PDF in onclick: {pdf_url[:60]}")
                                break
                            elif href:
                                pdf_url = urljoin(url, href)
                                if self.logger:
                                    self.logger(f"        Found Weblink PDF from onclick link: {href[:60]}")
                                break
                if not pdf_url:
                    iframes = soup.find_all('iframe', src=True)
                    for iframe in iframes:
                        src = iframe.get('src', '')
                        if src and ('.pdf' in src.lower() or 'pdf' in src.lower()):
                            pdf_url = urljoin(url, src)
                            if self.logger:
                                self.logger(f"        Found Weblink PDF in iframe: {src[:60]}")
                            break
                if not pdf_url:
                    scripts = soup.find_all('script')
                    for script in scripts:
                        if script.string:
                            pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                            for match in pdf_matches:
                                potential_url = match.group(1)
                                if not potential_url.startswith('http'):
                                    potential_url = urljoin(url, potential_url)
                                pdf_url = potential_url
                                if self.logger:
                                    self.logger(f"        Found Weblink PDF in script: {potential_url[:60]}")
                                break
                        if pdf_url:
                            break
                if not pdf_url:
                    download_elements = soup.find_all(['a', 'button'], 
                                                     class_=re.compile(r'download|pdf|attachment|file|document', re.I))
                    for elem in download_elements:
                        href = elem.get('href', '') or elem.get('data-href', '') or elem.get('data-url', '')
                        if href and ('.pdf' in href.lower() or 'pdf' in href.lower()):
                            pdf_url = urljoin(url, href)
                            if self.logger:
                                self.logger(f"        Found Weblink PDF download element: {href[:60]}")
                            break
                if not pdf_url:
                    article_id_match = re.search(r'articleID=([^&]+)', url)
                    if article_id_match:
                        article_id = article_id_match.group(1)
                        base_domain = urlparse(url).scheme + '://' + urlparse(url).netloc
                        from urllib.parse import quote
                        encoded_article_id = quote(article_id, safe='')
                        possible_urls = [
                            f"{base_domain}/article.aspx?articleID={encoded_article_id}&format=pdf",
                            f"{base_domain}/article.aspx?articleID={encoded_article_id}&download=pdf",
                            f"{base_domain}/article.aspx?articleID={encoded_article_id}&attachment=pdf",
                            f"{base_domain}/article.aspx?articleID={encoded_article_id}&action=download",
                            f"{base_domain}/article.aspx?articleID={encoded_article_id}&type=pdf",
                            f"{base_domain}/pdf/{encoded_article_id}.pdf",
                            f"{base_domain}/attachments/{encoded_article_id}.pdf",
                            f"{base_domain}/documents/{encoded_article_id}.pdf",
                            f"{base_domain}/files/{encoded_article_id}.pdf",
                            f"{base_domain}/article.aspx?articleID={article_id}&format=pdf",
                            f"{base_domain}/article.aspx?articleID={article_id}&download=pdf",
                            f"{base_domain}/article.aspx?articleID={article_id}&attachment=pdf",
                        ]
                        if self.logger:
                            self.logger(f"        Trying {len(possible_urls)} Weblink PDF URL patterns...")
                        for test_url in possible_urls:
                            try:
                                test_response = self.download_session.head(test_url, timeout=10, allow_redirects=True)
                                content_type = test_response.headers.get('Content-Type', '').lower()
                                if test_response.status_code == 200 and ('pdf' in content_type or 
                                                                        test_url.lower().endswith('.pdf')):
                                    pdf_url = test_url
                                    if self.logger:
                                        self.logger(f"        Found Weblink PDF via URL pattern: {test_url[:60]}")
                                    break
                            except Exception as e:
                                if self.logger:
                                    self.logger(f"        Pattern test failed for {test_url[:60]}: {str(e)[:40]}")
                                continue
                if not pdf_url:
                    all_links = soup.find_all('a', href=True)
                    for link in all_links:
                        href = link.get('href', '')
                        link_text = link.get_text().lower()
                        if href and (any(term in link_text for term in ['view pdf', 'download pdf', 'pdf', 'attachment', 'document', 'file', 'download']) or
                                    '.pdf' in href.lower() or
                                    any(term in href.lower() for term in ['pdf', 'download', 'attachment', 'file'])):
                            pdf_url = urljoin(url, href)
                            if self.logger:
                                self.logger(f"        Found Weblink PDF via link text: {href[:60]}")
                            break
                if not pdf_url:
                    objects = soup.find_all(['object', 'embed'], data=True)
                    for obj in objects:
                        data_src = obj.get('data', '') or obj.get('src', '')
                        if data_src and ('.pdf' in data_src.lower() or 'pdf' in data_src.lower()):
                            pdf_url = urljoin(url, data_src)
                            if self.logger:
                                self.logger(f"        Found Weblink PDF in object/embed: {data_src[:60]}")
                            break
                if not pdf_url:
                    meta_tags = soup.find_all('meta', property=True)
                    for meta in meta_tags:
                        content = meta.get('content', '')
                        if content and '.pdf' in content.lower():
                            pdf_url = urljoin(url, content)
                            if self.logger:
                                self.logger(f"        Found Weblink PDF in meta tag: {content[:60]}")
                            break
                    if not pdf_url:
                        data_elements = soup.find_all(['div', 'section'], attrs=lambda x: x and any(k.startswith('data-') for k in x.keys()))
                        for elem in data_elements:
                            for attr in ['data-pdf', 'data-src', 'data-url', 'data-href', 'data-file']:
                                data_value = elem.get(attr, '')
                                if data_value and ('.pdf' in data_value.lower() or 'pdf' in data_value.lower()):
                                    pdf_url = urljoin(url, data_value)
                                    if self.logger:
                                        self.logger(f"        Found Weblink PDF in data attribute {attr}: {data_value[:60]}")
                                    break
                                if pdf_url:
                                    break
                if not pdf_url and self.logger:
                    all_page_links = soup.find_all('a', href=True)
                    self.logger(f"        Debug: Page has {len(all_page_links)} links total")
                    for i, link in enumerate(all_page_links[:5]):
                        href = link.get('href', '')
                        link_text = link.get_text(strip=True)[:40]
                        self.logger(f"          Link {i+1}: {link_text} -> {href[:60]}")
            if not pdf_url and ('listcorp.com' in url.lower()):
                if self.logger:
                    self.logger(f"      Scraping ListCorp detail page for PDFs: {url}")
                download_buttons = soup.find_all('a', href=True, string=re.compile(r'download|pdf|view', re.I))
                for button in download_buttons:
                    href = button.get('href', '')
                    if href and ('.pdf' in href.lower() or 'download' in href.lower()):
                        pdf_url = urljoin(url, href)
                        if self.logger:
                            self.logger(f"        Found ListCorp PDF download button: {href[:60]}")
                        break
                if not pdf_url:
                    content_areas = soup.find_all(['div', 'section'], class_=re.compile(r'content|article|detail|main', re.I))
                    for area in content_areas:
                        area_links = area.find_all('a', href=re.compile(r'\.pdf', re.I))
                        for link in area_links:
                            href = link.get('href', '')
                            if href:
                                pdf_url = urljoin(url, href)
                                if self.logger:
                                    self.logger(f"        Found ListCorp PDF in content: {href[:60]}")
                                break
                        if pdf_url:
                            break
                if not pdf_url:
                    iframes = soup.find_all('iframe', src=True)
                    for iframe in iframes:
                        src = iframe.get('src', '')
                        if src and '.pdf' in src.lower():
                            pdf_url = urljoin(url, src)
                            if self.logger:
                                self.logger(f"        Found ListCorp PDF in iframe: {src[:60]}")
                            break
                if not pdf_url:
                    script_tags = soup.find_all('script')
                    for script in script_tags:
                        if script.string:
                            pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                            for match in pdf_matches:
                                potential_url = match.group(1)
                                if not potential_url.startswith('http'):
                                    potential_url = urljoin(url, potential_url)
                                pdf_url = potential_url
                                if self.logger:
                                    self.logger(f"        Found ListCorp PDF in script: {potential_url[:60]}")
                                break
                        if pdf_url:
                            break
            if not pdf_url:
                ann_id_match = re.search(r'/(announcements|news)/(\d+)', url)
                if not ann_id_match:
                    ann_id_match = re.search(r'/(\d+)\.html', url)
                if ann_id_match:
                    ann_id = ann_id_match.group(2) if len(ann_id_match.groups()) > 1 else ann_id_match.group(1)
                    base_domain = urlparse(url).scheme + '://' + urlparse(url).netloc
                    possible_urls = [
                        f"{base_domain}/api/announcements/{ann_id}/pdf",
                        f"{base_domain}/api/announcements/{ann_id}/document",
                        f"{base_domain}/announcements/{ann_id}/pdf",
                        f"{base_domain}/announcements/{ann_id}/document.pdf",
                        f"{base_domain}/asx/obm/ora-banda-mining/news/{ann_id}.pdf",
                    ]
                    for test_url in possible_urls:
                        try:
                            test_response = self.download_session.head(test_url, timeout=10, allow_redirects=True)
                            if test_response.status_code == 200 and 'pdf' in test_response.headers.get('Content-Type', '').lower():
                                pdf_url = test_url
                                break
                        except:
                            continue
            if pdf_url:
                if date_from_dt <= doc_date <= date_to_dt:
                    doc_info = {
                        'ticker': ticker,
                        'title': title or 'Announcement',
                        'date': doc_date.strftime("%Y-%m-%d"),
                        'document_url': pdf_url,
                        'source_url': url,
                        'category': self.categorize_document(title, pdf_url)
                    }
                    documents.append(doc_info)
                    if self.logger:
                        self.logger(f"      Found PDF on announcement page: {title[:50] if title else 'Announcement'}...")
            else:
                if self.logger:
                    self.logger(f"      Warning: Could not find PDF URL on announcement page: {url}")
        except Exception as e:
            if self.logger:
                self.logger(f"      Error scraping announcement detail page {url}: {str(e)}")
        return documents
    def _find_and_scrape_related_pages(self, base_url: str, ticker: str, date_from: str, date_to: str, visited_urls: set) -> List[Dict]:
        """Find and scrape related pages (reports, presentations, etc.)"""
        documents = []
        if self.logger:
            self.logger(f"  Looking for related pages from: {base_url}")
        try:
            page_source = self._get_page_source(base_url)
            if not page_source:
                if self.logger:
                    self.logger(f"  Error: Could not load page {base_url}")
                return documents
            soup = BeautifulSoup(page_source, 'html.parser')
            if self.logger:
                self.logger(f"  Successfully fetched page, looking for navigation...")
            if 'listcorp.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected ListCorp site - searching for resource links")
                resource_links = soup.find_all('a', class_=re.compile(r'CompanyPage2CompanyPageResourceLink|lcGreyLink', re.I))
                for link in resource_links:
                    href = link.get('href', '')
                    link_text = link.get_text().strip().lower()
                    if href and any(term in link_text for term in ['investor', 'relation', 'report', 'financial']):
                        full_url = urljoin(base_url, href)
                        if (urlparse(full_url).netloc == urlparse(base_url).netloc or 
                            any(domain in full_url.lower() for domain in ['orabandamining.com.au', 'investor', 'annualreport'])):
                            if full_url not in visited_urls:
                                if 'related_links' not in locals():
                                    related_links = []
                                related_links.append((full_url, link_text))
                                if self.logger:
                                    self.logger(f"    Found ListCorp resource link: {link_text} -> {full_url}")
            related_keywords = [
                'report', 'annual', 'quarterly', 'half-year', 'half year', 'interim', 'financial',
                'filing', 'appendix 4e', 'appendix 4d', 'activities', 'cashflow',
                'market update', 'investor update', 'investor material',
                'presentation', 'investor day', 'conference', 'analyst', 'results presentation',
                'resource', 'reserve', 'jorc', 'ore reserve', 'mineral resource',
                'earnings', 'transcript', 'webcast', 'call',
                'document', 'investor', 'asx-announcement', 'announcement', 'asx'
            ]
            related_links = []
            if 'listcorp.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected ListCorp site - searching for resource links")
                resource_links = soup.find_all('a', class_=re.compile(r'CompanyPage2CompanyPageResourceLink|lcGreyLink', re.I))
                for link in resource_links:
                    href = link.get('href', '')
                    link_text = link.get_text().strip().lower()
                    if href and any(term in link_text for term in ['investor', 'relation', 'report', 'financial']):
                        full_url = urljoin(base_url, href)
                        if (urlparse(full_url).netloc == urlparse(base_url).netloc or 
                            any(domain in full_url.lower() for domain in ['orabandamining.com.au', 'investor', 'annualreport'])):
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, link_text))
                                if self.logger:
                                    self.logger(f"    Found ListCorp resource link: {link_text} -> {full_url}")
            if 'evn.at' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected EVN site - searching for navigation links")
                main_nav = soup.find('nav', class_=re.compile(r'main|navigation|menu', re.I))
                if not main_nav:
                    main_nav = soup.find('div', class_=re.compile(r'nav|menu', re.I))
                if main_nav:
                    if self.logger:
                        self.logger(f"    Found EVN navigation")
                    nav_links = main_nav.find_all('a', href=True)
                    for link in nav_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['publication', 'report', 'annual', 'quarterly', 'financial', 
                                       'investor', 'download', 'document']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found EVN nav link: {link_text} -> {full_url}")
                common_urls = [
                    '/en/home/investor-relations/annual-reports/',
                    '/en/home/investor-relations/quarterly-reports/',
                    '/en/home/investor-relations/financial-reports/',
                    '/en/home/investor-relations/presentations/',
                    '/en/home/investor-relations/downloads/',
                    '/en/investor-relations/annual-reports/',
                    '/en/investor-relations/quarterly-reports/',
                    '/en/investor-relations/financial-reports/',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added EVN common URL: {url_suffix}")
            if 'nsrltd.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Northern Star Resources site - searching navigation mega menu")
                nav_mega_menu = soup.find('div', class_=re.compile(r'nav__mega-menu', re.I))
                if not nav_mega_menu:
                    nav_container = soup.find('nav', class_=re.compile(r'nav', re.I))
                    if nav_container:
                        nav_mega_menu = nav_container.find('div', class_=re.compile(r'mega-menu', re.I))
                if nav_mega_menu:
                    if self.logger:
                        self.logger(f"    Found NST navigation mega menu")
                    mega_menu_links = nav_mega_menu.find_all('a', href=True)
                    for link in mega_menu_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['asx-announcements', 'presentations', 'reports', 'key-dates', 
                                       'debt-investors', 'investor']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found NST nav link: {link_text} -> {full_url}")
                common_urls = [
                    '/investors/asx-announcements/',
                    '/investors/presentations/',
                    '/investors/reports/',
                    '/investors/key-dates/',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added NST common URL: {url_suffix}")
            if 'brazilianrareearths.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Brazilian Rare Earths site - searching React/Next.js navigation")
                quick_links_block = soup.find('div', id=re.compile(r'quick_links_block', re.I))
                if quick_links_block:
                    if self.logger:
                        self.logger(f"    Found BRE quick links block")
                    card_links = quick_links_block.find_all('a', href=True)
                    for link in card_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in link_text or term in href.lower() for term in 
                                      ['announcement', 'annual', 'report', 'presentation', 'investor']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found BRE nav link: {link_text} -> {full_url}")
                common_urls = [
                    '/announcements',
                    '/annual-reports',
                    '/investor-presentations',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added BRE common URL: {url_suffix}")
            if 'fireflymetals.com.au' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected FireFly Metals site - searching Elementor navigation")
                elementor_nav = soup.find('nav', class_=re.compile(r'elementor-nav|elementor-menu', re.I))
                if not elementor_nav:
                    elementor_nav = soup.find(['nav', 'ul', 'div'], class_=re.compile(r'elementor', re.I))
                if elementor_nav:
                    if self.logger:
                        self.logger(f"    Found FFM Elementor navigation")
                    nav_links = elementor_nav.find_all('a', href=True)
                    for link in nav_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['asx-announcements', 'presentations', 'financial-reports', 'financial reports',
                                       'shareholder-services', 'shareholder services', 'investor-resources', 
                                       'investor resources', 'investor']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found FFM nav link: {link_text} -> {full_url}")
                common_urls = [
                    '/asx-announcements/',
                    '/presentations/',
                    '/financial-reports/',
                    '/shareholder-services/',
                    '/investor-resources/',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added FFM common URL: {url_suffix}")
            if 'iluka.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Iluka site - searching navigation and document sections")
                main_nav = soup.find('nav', class_=re.compile(r'main|navigation', re.I))
                if main_nav:
                    if self.logger:
                        self.logger(f"    Found Iluka main navigation")
                    nav_links = main_nav.find_all('a', href=True)
                    for link in nav_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['investor', 'media', 'report', 'financial', 'presentation', 
                                       'announcement', 'asx', 'results', 'annual', 'quarterly']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found Iluka nav link: {link_text} -> {full_url}")
                doc_listing_components = soup.find_all('div', class_=re.compile(r'document-listing-component', re.I))
                for component in doc_listing_components:
                    view_all_links = component.find_all('a', href=True)
                    for link in view_all_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in link_text or term in href.lower() for term in 
                                      ['view all', 'full year', 'results suite', 'see all', 'more', 
                                       'financial-results', 'annual-report', 'quarterly', 'half-year']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found Iluka document section link: {link_text} -> {full_url}")
                common_urls = [
                    '/investors-media/financial-results/',
                    '/investors-media/annual-reports/',
                    '/investors-media/quarterly-reports/',
                    '/investors-media/presentations/',
                    '/investors-media/asx-announcements/',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added Iluka common URL: {url_suffix}")
            if 'investor.reliance.com' in base_url.lower() or 'reliance.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Reliance site - searching evergreen navigation")
                primary_nav = soup.find('nav', id=re.compile(r'navPrimaryNavigation', re.I))
                if not primary_nav:
                    primary_nav = soup.find('nav', class_=re.compile(r'evergreen.*navigation', re.I))
                if primary_nav:
                    if self.logger:
                        self.logger(f"    Found Reliance primary navigation")
                    nav_links = primary_nav.find_all('a', href=True)
                    for link in nav_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip()
                        if href and any(term in href.lower() or term in link_text.lower() for term in 
                                      ['financial', 'event', 'presentation', 'report', 'annual', 'quarterly',
                                       'earnings', 'conference', 'press', 'release', 'governance']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found Reliance nav link: {link_text} -> {full_url}")
                    dropdown_menus = primary_nav.find_all(['ul', 'div'], class_=re.compile(r'menu|dropdown|submenu', re.I))
                    for menu in dropdown_menus:
                        menu_links = menu.find_all('a', href=True)
                        for link in menu_links:
                            href = link.get('href', '')
                            link_text = link.get_text().strip()
                            if href and any(term in href.lower() or term in link_text.lower() for term in 
                                          ['financial', 'event', 'presentation', 'report', 'annual', 'quarterly']):
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, link_text))
                                        if self.logger:
                                            self.logger(f"    Found Reliance dropdown link: {link_text} -> {full_url}")
                common_urls = [
                    '/financial-information/annual-reports',
                    '/financial-information/quarterly-reports',
                    '/events-and-presentations',
                    '/press-releases',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added Reliance common URL: {url_suffix}")
            if 'westgold.com.au' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Westgold site - searching sidebar navigation")
                sidenav = soup.find('ul', id='sidenav')
                if not sidenav:
                    sidenav = soup.find('ul', class_=re.compile(r'sidenav', re.I))
                if sidenav:
                    if self.logger:
                        self.logger(f"    Found Westgold sidebar navigation")
                    expandable_items = sidenav.find_all('li', class_=re.compile(r'expandable', re.I))
                    for item in expandable_items:
                        link = item.find('a', href=True)
                        if link:
                            href = link.get('href', '')
                            link_text = link.get_text().strip()
                            if href and any(term in href.lower() or term in link_text.lower() for term in 
                                          ['presentation', 'quarterly', 'annual', 'report', 'financial', 
                                           'announcement', 'asx', 'webinar', 'media']):
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, link_text))
                                        if self.logger:
                                            self.logger(f"    Found Westgold nav link: {link_text} -> {full_url}")
                main_nav = soup.find('ul', id='nav')
                if main_nav:
                    nav_links = main_nav.find_all('a', href=True)
                    for link in nav_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['presentation', 'quarterly', 'annual', 'report', 'announcement', 'asx', 'tsx', 'technical']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found Westgold main nav link: {link_text} -> {full_url}")
                common_urls = [
                    '/investor-centre/presentations',
                    '/investor-centre/financial-reports',
                    '/investor-centre/annual-reports',
                    '/investor-centre/tsx-technical-reports',
                    '/investor-centre/asx-announcements',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added Westgold common URL: {url_suffix}")
            if 'stanmore.au' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Stanmore site - searching Elementor navigation")
                elementor_nav = soup.find('nav', class_=re.compile(r'elementor-nav-menu', re.I))
                if elementor_nav:
                    if self.logger:
                        self.logger(f"    Found Stanmore Elementor navigation menu")
                    menu_links = elementor_nav.find_all('a', href=True)
                    for link in menu_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['investor', 'exchange', 'release', 'report', 'result', 'annual', 
                                       'general', 'meeting', 'shareholder', 'presentation', 'financial']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found Stanmore nav link: {link_text} -> {full_url}")
                elementor_containers = soup.find_all('a', class_=re.compile(r'elementor-element', re.I), href=True)
                for container in elementor_containers:
                    href = container.get('href', '')
                    if href and '/investors/' in href.lower():
                        full_url = urljoin(base_url, href)
                        if urlparse(full_url).netloc == urlparse(base_url).netloc:
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                container_text = container.get_text(strip=True).lower()
                                related_links.append((full_url, container_text or href))
                                if self.logger:
                                    self.logger(f"    Found Stanmore container link: {container_text or href} -> {full_url}")
                view_all_links = soup.find_all('a', href=True, string=re.compile(r'view all', re.I))
                for view_link in view_all_links:
                    href = view_link.get('href', '')
                    if href and '/investors/' in href.lower():
                        full_url = urljoin(base_url, href)
                        if urlparse(full_url).netloc == urlparse(base_url).netloc:
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, 'View All'))
                                if self.logger:
                                    self.logger(f"    Found Stanmore 'View All' link: {full_url}")
                common_urls = [
                    '/investors/exchange-releases/',
                    '/investors/reports-and-results/',
                    '/investors/annual-general-meeting/',
                    '/investors/shareholder-information/',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added Stanmore common URL: {url_suffix}")
            if 'arultd.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Arafura site - searching navigation menu")
                nav_links = soup.find_all('a', href=True)
                for link in nav_links:
                    href = link.get('href', '')
                    link_text = link.get_text().strip().lower()
                    if href and any(term in link_text or term in href.lower() for term in 
                                  ['asx announcement', 'financial report', 'presentation', 'fact sheet']):
                        full_url = urljoin(base_url, href)
                        if urlparse(full_url).netloc == urlparse(base_url).netloc:
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, link_text))
                                if self.logger:
                                    self.logger(f"    Found ARU nav link: {link_text[:30]} -> {full_url}")
                common_urls = [
                    '/investor/asx-announcements/',
                    '/investor/financial-reports/',
                    '/investor/presentations/',
                    '/investor/fact-sheets/',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added ARU common URL: {url_suffix}")
            if 'nuscalepower.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected NuScale site - searching service boxes and navigation")
                service_boxes = soup.find_all('div', class_=re.compile(r'pwr-services-box', re.I))
                for service_box in service_boxes:
                    box_link = service_box.find_parent('a', href=True)
                    if not box_link:
                        box_link = service_box.find('a', href=True)
                    if box_link:
                        href = box_link.get('href', '')
                        box_text = service_box.get_text(strip=True).lower()
                        if href and any(term in box_text or term in href.lower() for term in 
                                      ['sec filing', 'investor event', 'governance', 'quarterly', 
                                       'annual report', 'presentation', 'transcript', 'results']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, box_text))
                                    if self.logger:
                                        self.logger(f"    Found NuScale service box link: {box_text[:30]} -> {full_url}")
                service_items = soup.find_all('a', class_=re.compile(r'pwr-services-item', re.I))
                for service_item in service_items:
                    href = service_item.get('href', '')
                    link_text = service_item.get_text(strip=True).lower()
                    if href and '.pdf' not in href.lower():
                        if any(term in link_text or term in href.lower() for term in 
                              ['sec filing', 'investor event', 'governance', 'quarterly', 
                               'annual report', 'presentation', 'transcript', 'results', 'investor']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text))
                                    if self.logger:
                                        self.logger(f"    Found NuScale service item link: {link_text[:30]} -> {full_url}")
                common_urls = [
                    '/investors/sec-filings/',
                    '/investors/quarterly-results/',
                    '/investors/annual-reports/',
                    '/investors/investor-events/',
                    '/investors/governance/',
                    '/investors/resources/',
                ]
                for url_suffix in common_urls:
                    full_url = urljoin(base_url, url_suffix)
                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                        related_links.append((full_url, url_suffix))
                        if self.logger:
                            self.logger(f"    Added NuScale common URL: {url_suffix}")
            if 'newmont.com' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Newmont site - searching corporate navigation menu")
                reports_url = urljoin(base_url, '/investors/reports-and-filings/default.aspx')
                if reports_url not in visited_urls and reports_url not in [u for u, _ in related_links]:
                    related_links.append((reports_url, 'Reports & Filings'))
                    if self.logger:
                        self.logger(f"    Added Newmont Reports & Filings page as fallback: {reports_url}")
                nav_menu = soup.find('nav', class_=re.compile(r'corporate-nav|module-corporate-nav', re.I))
                if not nav_menu:
                    nav_menus = soup.find_all('nav')
                    for nav in nav_menus:
                        level1_ul = nav.find('ul', class_=re.compile(r'level1', re.I))
                        if level1_ul:
                            nav_menu = nav
                            break
                if nav_menu:
                    if self.logger:
                        self.logger(f"    Found Newmont corporate navigation menu (old structure)")
                    level2_uls = nav_menu.find_all('ul', class_=re.compile(r'level2', re.I))
                    for level2_ul in level2_uls:
                        links = level2_ul.find_all('a', href=True)
                        for link in links:
                            href = link.get('href', '')
                            link_text = link.get_text().strip()
                            aria_label = link.get('aria-label', '')
                            if aria_label:
                                link_text = aria_label
                            if href and any(term in href.lower() or term in link_text.lower() for term in 
                                          ['report', 'filing', 'presentation', 'event', 'news', 'release', 'announcement']):
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, link_text))
                                        if self.logger:
                                            self.logger(f"    Found Newmont nav link: {link_text} -> {full_url}")
                    level1_ul = nav_menu.find('ul', class_=re.compile(r'level1', re.I))
                    if level1_ul:
                        level1_links = level1_ul.find_all('a', href=True)
                        for link in level1_links:
                            href = link.get('href', '')
                            link_text = link.get_text().strip()
                mega_menu_nav = soup.find('nav', class_=re.compile(r'^nav$|nav--', re.I))
                if not mega_menu_nav:
                    header = soup.find('header')
                    if header:
                        mega_menu_nav = header.find('nav')
                        if self.logger and mega_menu_nav:
                            self.logger(f"    Found nav in header")
                if mega_menu_nav:
                    if self.logger:
                        self.logger(f"    Found Newmont mega menu navigation")
                    if self.logger:
                        nav_class = mega_menu_nav.get('class', [])
                        self.logger(f"    Nav classes: {nav_class}")
                    mega_menus = mega_menu_nav.find_all('div', class_=re.compile(r'mega-menu', re.I))
                    for mega_menu in mega_menus:
                        sub_navs = mega_menu.find_all('div', class_=re.compile(r'sub-nav|subnav', re.I))
                        for sub_nav in sub_navs:
                            links = sub_nav.find_all('a', href=True)
                            for link in links:
                                href = link.get('href', '')
                                link_text = link.get_text().strip()
                                if href and any(term in href.lower() or term in link_text.lower() for term in 
                                              ['report', 'filing', 'presentation', 'event', 'news', 'release', 
                                               'announcement', 'asx', 'financial', 'quarterly', 'annual']):
                                    full_url = urljoin(base_url, href)
                                    if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                        if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                            related_links.append((full_url, link_text))
                                            if self.logger:
                                                self.logger(f"    Found Newmont mega menu link: {link_text} -> {full_url}")
                    nav_uls = mega_menu_nav.find_all('ul')
                    for nav_ul in nav_uls:
                        nav_items = nav_ul.find_all('li')
                        for item in nav_items:
                            links = item.find_all('a', href=True)
                            for link in links:
                                href = link.get('href', '')
                                link_text = link.get_text().strip()
                                if href and any(term in href.lower() or term in link_text.lower() for term in 
                                              ['report', 'filing', 'presentation', 'announcement', 'asx']):
                                    full_url = urljoin(base_url, href)
                                    if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                        if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                            related_links.append((full_url, link_text))
                                            if self.logger:
                                                self.logger(f"    Found Newmont nav link: {link_text} -> {full_url}")
                if self.logger:
                    if not related_links:
                        self.logger(f"    No navigation links found yet, searching all links for Newmont investor pages")
                    else:
                        self.logger(f"    Found {len(related_links)} navigation links so far, also searching all links")
                    all_links = soup.find_all('a', href=True)
                    for link in all_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and urlparse(href).netloc in ['', urlparse(base_url).netloc]:
                            href_lower = href.lower()
                            if any(term in href_lower or term in link_text for term in 
                                  ['report', 'filing', 'announcement', 'presentation', 'document-listing']):
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, link_text or href))
                                        if self.logger:
                                            self.logger(f"    Found Newmont link: {link_text or href} -> {full_url}")
                            aria_label = link.get('aria-label', '')
                            if aria_label:
                                link_text = aria_label
                            if href and ('report' in href.lower() or 'presentation' in href.lower() or 
                                        'announcement' in href.lower() or 'filing' in href.lower() or
                                        'news' in href.lower() or 'event' in href.lower()):
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, link_text))
                                        if self.logger:
                                            self.logger(f"    Found Newmont level1 link: {link_text} -> {full_url}")
            if 'catalystmetals.com.au' in base_url.lower():
                if self.logger:
                    self.logger(f"    Detected Catalyst Metals site - searching Genesis mega menu")
                mega_menu_wrap = soup.find('div', id=re.compile(r'mega-menu-wrap', re.I))
                if not mega_menu_wrap:
                    mega_menu_wrap = soup.find('div', class_=re.compile(r'mega-menu-wrap', re.I))
                if mega_menu_wrap:
                    if self.logger:
                        self.logger(f"    Found Catalyst Metals mega menu wrapper")
                    mega_menu_links = mega_menu_wrap.find_all('a', class_=re.compile(r'mega-menu-link', re.I))
                    for link in mega_menu_links:
                        href = link.get('href', '')
                        link_text = link.get_text().strip().lower()
                        if href and any(term in href.lower() or term in link_text for term in 
                                      ['report', 'presentation', 'announcement', 'asx', 'financial', 
                                       'investor', 'company report', 'dashboard']):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, link_text or href))
                                    if self.logger:
                                        self.logger(f"    Found Catalyst Metals menu link: {link_text or href} -> {full_url}")
                    mega_sub_menus = mega_menu_wrap.find_all('ul', class_=re.compile(r'mega-sub-menu', re.I))
                    for sub_menu in mega_sub_menus:
                        sub_links = sub_menu.find_all('a', href=True)
                        for link in sub_links:
                            href = link.get('href', '')
                            link_text = link.get_text().strip().lower()
                            if href and any(term in href.lower() or term in link_text for term in 
                                          ['report', 'presentation', 'announcement', 'asx', 'financial', 
                                           'investor', 'company report', 'dashboard']):
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, link_text or href))
                                        if self.logger:
                                            self.logger(f"    Found Catalyst Metals sub-menu link: {link_text or href} -> {full_url}")
            nav_containers = soup.find_all(['nav', 'ul', 'div', 'header'], 
                                          class_=re.compile(r'nav|menu|elementor-nav|elementor-menu|header|mega-menu', re.I))
            elementor_sub_items = soup.find_all('a', class_=re.compile(r'elementor-sub-item|elementor-item', re.I))
            for sub_item in elementor_sub_items:
                href = sub_item.get('href', '')
                link_text = sub_item.get_text().lower().strip()
                if href:
                    full_url = urljoin(base_url, href)
                    if urlparse(full_url).netloc == urlparse(base_url).netloc:
                        follow_terms = [
                            'announcement', 'presentation', 'financial', 'report', 'annual', 'quarterly',
                            'half-year', 'half year', 'interim', 'activities', 'cashflow', 'appendix 4e', 'appendix 4d',
                            'market update', 'investor update', 'investor material',
                            'investor day', 'conference', 'analyst', 'results presentation',
                            'resource', 'reserve', 'jorc', 'ore reserve', 'mineral resource',
                            'earnings', 'transcript', 'webcast', 'call',
                            'shareholder', 'investor', 'asx'
                        ]
                        if any(term in link_text for term in follow_terms):
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, link_text))
                                if self.logger:
                                    self.logger(f"    Found Elementor menu link: {link_text} -> {full_url}")
            next_js_containers = soup.find_all(['div'], id=re.compile(r'__next|app', re.I))
            for container in next_js_containers:
                headers = container.find_all(['header', 'nav', 'div'], 
                                            class_=re.compile(r'header|nav|menu', re.I))
                nav_containers.extend(headers)
            for nav in nav_containers:
                links = nav.find_all('a', href=True)
                text_elements = nav.find_all(['div', 'span'], 
                                            string=re.compile(r'announcement|financial\s+report', re.I))
                for elem in text_elements:
                    parent_link = elem.find_parent('a', href=True)
                    if parent_link and parent_link not in links:
                        links.append(parent_link)
                for link in links:
                    href = link.get('href', '')
                    link_text = link.get_text().lower().strip()
                    if not link_text:
                        child_text = ' '.join([child.get_text().lower() for child in link.find_all(['div', 'span']) if child.get_text().strip()])
                        if child_text:
                            link_text = child_text.strip()
                    if href and any(term in link_text or term in href.lower() for term in 
                                   ['financial report', 'asx announcement', 'announcement', 'presentation', 'report', 'financial']):
                        full_url = urljoin(base_url, href)
                        if urlparse(full_url).netloc == urlparse(base_url).netloc:
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, link_text))
                                if any(term in href.lower() or term in link_text for term in ['financial-report', 'asx-announcement', 'announcement']):
                                    related_links.insert(0, (full_url, link_text))
            for keyword in related_keywords:
                links = soup.find_all('a', href=re.compile(keyword, re.I))
                for link in links:
                    href = link.get('href', '')
                    link_text = link.get_text().lower()
                    if href:
                        full_url = urljoin(base_url, href)
                        if urlparse(full_url).netloc == urlparse(base_url).netloc:
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, link_text))
            important_patterns = [
                r'financial\s+report',
                r'asx\s+announcement',
                r'announcement',
                r'annual\s+report',
                r'presentation',
                r'investor\s+centre',
                r'investor\s+presentation'
            ]
            quick_links_block = soup.find('div', id='quick_links_block')
            if quick_links_block:
                if self.logger:
                    self.logger(f"    Found quick_links_block - extracting navigation links")
                quick_links = quick_links_block.find_all('a', href=True)
                for link in quick_links:
                    href = link.get('href', '')
                    link_text = link.get_text().lower().strip()
                    if not link_text:
                        child_divs = link.find_all(['div', 'span'])
                        link_text = ' '.join([d.get_text().lower().strip() for d in child_divs if d.get_text().strip()]).strip()
                    if href and not href.startswith('#') and not href.startswith('javascript:'):
                        full_url = urljoin(base_url, href)
                        if urlparse(full_url).netloc == urlparse(base_url).netloc:
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, link_text))
                                if self.logger:
                                    self.logger(f"    Found quick link: {link_text} -> {full_url}")
            for pattern in important_patterns:
                links = soup.find_all('a', string=re.compile(pattern, re.I))
                for link in links:
                    href = link.get('href', '')
                    if href:
                        full_url = urljoin(base_url, href)
                        if urlparse(full_url).netloc == urlparse(base_url).netloc:
                            if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                related_links.append((full_url, link.get_text().lower()))
                text_elements = soup.find_all(['div', 'span'], string=re.compile(pattern, re.I))
                for elem in text_elements:
                    parent_link = elem.find_parent('a', href=True)
                    if parent_link:
                        href = parent_link.get('href', '')
                        if href:
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, elem.get_text().lower().strip()))
            card_elements = soup.find_all('div', class_=re.compile(r'card|module', re.I))
            for card in card_elements:
                card_text = card.get_text().lower().strip()
                if any(term in card_text for term in ['annual report', 'announcement', 'financial report', 'presentation']):
                    parent_link = card.find_parent('a', href=True)
                    if parent_link:
                        href = parent_link.get('href', '')
                        if href:
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, card_text))
                    sibling_link = None
                    if not parent_link:
                        sibling_link = card.find_next_sibling('a', href=True)
                        if sibling_link:
                            href = sibling_link.get('href', '')
                            if href:
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, card_text))
                    next_link = None
                    if not parent_link and not sibling_link:
                        next_div = card.find_next_sibling('div')
                        if next_div:
                            next_link = next_div.find('a', href=True)
                            if next_link:
                                href = next_link.get('href', '')
                                if href:
                                    full_url = urljoin(base_url, href)
                                    if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                        if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                            related_links.append((full_url, card_text))
                    if not parent_link and not sibling_link and not next_link:
                        for attr in ['data-href', 'data-url', 'data-link', 'href']:
                            if card.get(attr):
                                href = card.get(attr)
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, card_text))
                                        break
            card_elements = soup.find_all('div', class_=re.compile(r'card|module', re.I))
            for card in card_elements:
                card_text = card.get_text().lower().strip()
                if any(term in card_text for term in ['annual report', 'announcement', 'financial report', 'presentation']):
                    parent_link = card.find_parent('a', href=True)
                    if parent_link:
                        href = parent_link.get('href', '')
                        if href and not href.startswith('#') and not href.startswith('javascript:'):
                            full_url = urljoin(base_url, href)
                            if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                    related_links.append((full_url, card_text))
                                    if 'annual report' in card_text or 'announcement' in card_text:
                                        related_links.insert(0, (full_url, card_text))
                                    continue
                    for attr in ['data-href', 'data-url', 'data-link', 'href']:
                        if card.get(attr):
                            href = card.get(attr)
                            if href and not href.startswith('#') and not href.startswith('javascript:'):
                                full_url = urljoin(base_url, href)
                                if urlparse(full_url).netloc == urlparse(base_url).netloc:
                                    if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                                        related_links.append((full_url, card_text))
                                        if 'annual report' in card_text or 'announcement' in card_text:
                                            related_links.insert(0, (full_url, card_text))
                                        break
            asx_announcement_links = soup.find_all('a', href=re.compile(r'asx-announcement.*20[0-2][0-9]', re.I))
            for link in asx_announcement_links:
                href = link.get('href', '')
                if href:
                    full_url = urljoin(base_url, href)
                    if urlparse(full_url).netloc == urlparse(base_url).netloc:
                        if full_url not in visited_urls and full_url not in [u for u, _ in related_links]:
                            related_links.append((full_url, link.get_text().lower()))
            related_links = related_links[:20]
            if self.logger:
                self.logger(f"  Found {len(related_links)} related links to check")
                for url, text in related_links[:5]:
                    self.logger(f"    - {text or url}")
            for related_url, link_text in related_links:
                should_follow = any(term in link_text or term in related_url.lower() for term in 
                      ['report', 'presentation', 'document', 'filing', 'asx-announcement', 'announcement',
                       'financial', 'investor'])
                if should_follow:
                    log_msg = f"  Following link: {link_text or related_url}"
                    if self.logger:
                        self.logger(log_msg)
                    else:
                        print(log_msg)
                    page_docs = self._scrape_page(related_url, ticker, date_from, date_to, visited_urls)
                    if self.logger and page_docs:
                        self.logger(f"    Found {len(page_docs)} documents on {link_text or 'this page'}")
                    documents.extend(page_docs)
                    time.sleep(1)
        except Exception as e:
            error_msg = f"Error finding related pages: {str(e)}"
            if self.logger:
                self.logger(f"  ERROR: {error_msg}")
            else:
                print(error_msg)
            import traceback
            if self.logger:
                self.logger(f"  Traceback: {traceback.format_exc()}")
        if self.logger:
            self.logger(f"  Returning {len(documents)} documents from related pages")
        return documents
    def _process_link(self, link, href: str, base_url: str, ticker: str, date_from_dt: datetime, date_to_dt: datetime) -> Optional[Dict]:
        """Process a single link and extract document information"""
        try:
            doc_url = urljoin(base_url, href)
            link_text = ''
            all_text_elements = link.find_all(['div', 'span', 'p', 'h1', 'h2', 'h3', 'h4'])
            for elem in all_text_elements:
                elem_text = elem.get_text(strip=True)
                if elem_text and (re.search(r'\d{4}', elem_text) or re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', elem_text)):
                    if any(term in elem_text.lower() for term in 
                          ['annual', 'report', 'presentation', 'quarterly', 'half', 'shareholder', 'agm', 'corporate']):
                        link_text = elem_text
                        break
            if not link_text:
                for elem in all_text_elements:
                    elem_text = elem.get_text(strip=True)
                    if elem_text and len(elem_text) > 10:
                        if any(term in elem_text.lower() for term in 
                              ['annual', 'report', 'presentation', 'quarterly', 'half', 'shareholder', 'agm', 'corporate', 'bauxite']):
                            link_text = elem_text
                            break
            if not link_text:
                link_text = link.get_text(separator=' ', strip=True)
                link_text = re.sub(r'\s+', ' ', link_text).strip()
            link_text_lower = link_text.lower().strip()
            is_navigation_link = (
                link_text.strip().lower() in ['annual reports', 'announcements', 'presentations', 'financial reports', 
                                     'reports', 'documents', 'investor centre', 'investor center', 'annual report',
                                     'announcement'] or
                (any(term in link_text_lower for term in ['annual report', 'announcement', 'presentation']) and 
                 not re.search(r'\d{4}', link_text) and
                 not re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', link_text) and
                 not doc_url.lower().endswith('.pdf') and
                 'download' not in doc_url.lower() and
                 'pdf' not in doc_url.lower())
            )
            if is_navigation_link:
                return None
            is_newmont_page = 'newmont.com' in base_url.lower()
            is_iluka_page = 'iluka.com' in base_url.lower()
            is_bre_page = 'brazilianrareearths.com' in base_url.lower()
            is_document_link = (
                doc_url.lower().endswith('.pdf') or
                ('pdf' in doc_url.lower() and ('download' in doc_url.lower() or 'file' in doc_url.lower())) or
                (re.search(r'\d{4}', link_text) and 
                 any(term in link_text_lower for term in ['annual report', 'half year', 'quarterly', 'interim', 'financial report', 'report', 'shareholder', 'presentation'])) or
                (re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', link_text) and 
                 any(term in link_text_lower for term in ['presentation', 'report', 'annual', 'quarterly', 'agm', 'corporate'])) or
                (is_iluka_page and re.search(r'\d{1,2}\s+\w{3}\s+\d{4}', link_text) and
                 any(term in link_text_lower for term in ['report', 'presentation', 'quarterly', 'annual', 'half year', 'interim', 'results'])) or
                ('download' in doc_url.lower() and any(term in link_text_lower for term in ['download', 'pdf', 'file'])) or
                (any(block_id in doc_url.lower() for block_id in ['annual_report', 'presentation', 'announcement']) or
                 link.find_parent('div', id=re.compile(r'(annual_report|presentation|announcement).*block', re.I)) or
                 any(link.find_parent('div', id=block_id) for block_id in ['annual_reports_block', 'investor_presentations_block', 
                                                                          'announcements_block', 'financial_reports_block', 
                                                                          'reports_block', 'presentations_block'])) or
                (is_iluka_page and (
                    link.find_parent('div', class_=re.compile(r'document-listing-component', re.I)) or
                    link.find_parent('div', class_=re.compile(r'document-list', re.I)) or
                    'document-link' in ' '.join(link.get('class', [])) or
                    link.find_parent('a', class_=re.compile(r'document-link', re.I)) or
                    any(term in doc_url.lower() for term in ['document', 'report', 'presentation', 'quarterly', 'annual', 'half-year', 'interim']))) or
                (is_newmont_page and (
                    link.find_parent('td') or link.find_parent('tr') or
                    any(term in doc_url.lower() for term in ['annual-report', 'quarterly-report', '10-k', '10-q', 'form-10', 
                                                              'filing', 'presentation', 'earnings', 'financial']) or
                    any(term in link_text_lower for term in ['annual report', 'quarterly', '10-k', '10-q', 'form 10', 
                                                               'filing', 'presentation', 'earnings', 'financial', 'download']))) or
                (is_bre_page and (
                    re.search(r'/announcements/\d+', doc_url) or
                    link.find_parent('div', id=re.compile(r'(annual_report|investor_presentation|announcement).*block', re.I)) or
                    (any(term in link_text_lower for term in ['annual report', 'presentation', 'quarterly', 'agm', 'corporate', 'bauxite']) and
                     (re.search(r'\d{4}', link_text) or re.search(r'\d{1,2}[/-]\d{1,2}[/-]\d{4}', link_text) or
                      re.search(r'\w{3}\s+\d{1,2},\s+\d{4}', link_text))) or
                    any(term in doc_url.lower() for term in ['announcement', 'report', 'presentation', 'document', 'attachment'])))
            )
            if not is_document_link:
                return None
            title = link_text.strip() if link_text else link.get_text(strip=True) or link.get('title', '') or ''
            if title:
                title = re.sub(r'\s+', ' ', title).strip()
            if not title:
                parent = link.parent
                if parent:
                    title = parent.get_text(strip=True)
                    title = re.sub(r'\s+', ' ', title).strip()
            doc_date = self.extract_date(link, date_from_dt)
            if not doc_date or doc_date == date_from_dt:
                month_map = {'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
                           'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12}
                date_match = re.search(r'(\w{3})\s+(\d{1,2}),\s+(\d{4})', title, re.I)
                if date_match:
                    try:
                        month_name = date_match.group(1).lower()[:3]
                        if month_name in month_map:
                            month = month_map[month_name]
                            day = int(date_match.group(2))
                            year = int(date_match.group(3))
                            if 2020 <= year <= 2026:
                                doc_date = datetime(year, month, day)
                    except:
                        pass
                if not doc_date or doc_date == date_from_dt:
                    date_match = re.search(r'(\d{1,2})\s+(\w{3})\s+(\d{4})', title, re.I)
                    if date_match:
                        try:
                            day = int(date_match.group(1))
                            month_name = date_match.group(2).lower()[:3]
                            if month_name in month_map:
                                month = month_map[month_name]
                                year = int(date_match.group(3))
                                if 2020 <= year <= 2026:
                                    doc_date = datetime(year, month, day)
                        except:
                            pass
                if not doc_date or doc_date == date_from_dt:
                    date_match = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', title)
                    if date_match:
                        try:
                            day = int(date_match.group(1))
                            month = int(date_match.group(2))
                            year = int(date_match.group(3))
                            if 2020 <= year <= 2026 and 1 <= month <= 12 and 1 <= day <= 31:
                                doc_date = datetime(year, month, day)
                        except:
                            pass
                if not doc_date or doc_date == date_from_dt:
                    title_year_match = re.search(r'\b(20[0-2][0-9])\b', title)
                    if title_year_match:
                        try:
                            year = int(title_year_match.group(1))
                            if 2020 <= year <= 2026:
                                doc_date = datetime(year, 12, 31)
                        except:
                            pass
            if not doc_date or doc_date == date_from_dt:
                url_date_match = re.search(r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})', doc_url)
                if url_date_match:
                    try:
                        parts = url_date_match.groups()
                        if len(parts[0]) == 4:
                            doc_date = datetime(int(parts[0]), int(parts[1]), int(parts[2]))
                    except:
                        pass
                url_year_match = re.search(r'/(\d{4})/', doc_url)
                if url_year_match:
                    try:
                        year = int(url_year_match.group(1))
                        if 2020 <= year <= 2026:
                            doc_date = datetime(year, 12, 31)
                    except:
                        pass
            if doc_date:
                if not (date_from_dt <= doc_date <= date_to_dt):
                    return None
            else:
                doc_date = date_from_dt
            category = self.categorize_document(title, doc_url)
            return {
                'ticker': ticker,
                'title': title or 'Untitled Document',
                'date': doc_date.strftime("%Y-%m-%d"),
                'url': doc_url,
                'document_url': doc_url,
                'category': category,
                'source': 'Company Site',
                'company': self.get_company_name(ticker)
            }
        except Exception as e:
            print(f"Error processing link {href}: {str(e)}")
            return None
    def get_company_name(self, ticker: str) -> str:
        """Get company name from ticker"""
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
        return company_names.get(ticker, ticker)
    def extract_date(self, element, default_date: datetime) -> Optional[datetime]:
        """Extract date from element or nearby elements"""
        text = element.get_text()
        date_patterns = [
            r'(\d{1,2})[-/](\w{3})[-/](\d{4})',
            r'(\w{3})\s+(\d{1,2}),\s+(\d{4})',
            r'(\d{1,2})\s+(\w{3})\s+(\d{4})',
            r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})',
            r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})',
            r'(\d{4})',
        ]
        month_map = {
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
        }
        for pattern in date_patterns:
            match = re.search(pattern, text, re.I)
            if match:
                try:
                    if len(match.groups()) == 3:
                        parts = match.groups()
                        if parts[1].isalpha() and len(parts[1]) >= 3:
                            month_name = parts[1][:3].lower()
                            if month_name in month_map:
                                month = month_map[month_name]
                                day = int(parts[0])
                                year = int(parts[2])
                                if 2020 <= year <= 2026:
                                    return datetime(year, month, day)
                        elif parts[0].isalpha() and len(parts[0]) >= 3:
                            month_name = parts[0][:3].lower()
                            if month_name in month_map:
                                month = month_map[month_name]
                                day = int(parts[1])
                                year = int(parts[2])
                                if 2020 <= year <= 2026:
                                    return datetime(year, month, day)
                        elif len(parts[0]) == 4:
                            return datetime(int(parts[0]), int(parts[1]), int(parts[2]))
                        else:
                            day = int(parts[0])
                            month = int(parts[1])
                            year = int(parts[2])
                            if 2020 <= year <= 2026 and 1 <= month <= 12 and 1 <= day <= 31:
                                return datetime(year, month, day)
                    elif len(match.groups()) == 1:
                        year = int(match.group(1))
                        if 2020 <= year <= 2026:
                            return datetime(year, 12, 31)
                except:
                    continue
        parent = element.parent
        if parent:
            parent_text = parent.get_text()
            for pattern in date_patterns:
                match = re.search(pattern, parent_text)
                if match:
                    try:
                        if len(match.groups()) == 3:
                            parts = match.groups()
                            if len(parts[0]) == 4:
                                return datetime(int(parts[0]), int(parts[1]), int(parts[2]))
                            else:
                                return datetime(int(parts[2]), int(parts[1]), int(parts[0]))
                    except:
                        continue
        return default_date
    def categorize_document(self, title: str, url: str) -> str:
        """Categorize document based on title and URL"""
        title_lower = title.lower()
        url_lower = url.lower()
        combined = title_lower + " " + url_lower
        annual_terms = [
            'annual report', 'annual financial', 'appendix 4e', 'annual financial report',
            'fy2020', 'fy2021', 'fy2022', 'fy2023', 'fy2024', 'fy2025', 'fy2026',
            'fy20', 'fy21', 'fy22', 'fy23', 'fy24', 'fy25', 'fy26',
            'financial year', 'year end', 'yearend'
        ]
        if any(term in combined for term in annual_terms):
            return 'Annual'
        half_terms = [
            'half year', 'half-year', 'half year report', 'interim report', 'interim',
            'appendix 4d', '1h', '2h', 'first half', 'second half', 'h1', 'h2',
            'six month', '6 month'
        ]
        if any(term in combined for term in half_terms):
            return 'Half'
        quarterly_terms = [
            'quarterly', 'quarter', 'quarter report', 'q1', 'q2', 'q3', 'q4',
            'activities report', 'cashflow', 'cash flow', 'quarterly activities',
            'quarterly cashflow', 'quarterly report', '3 month', 'three month',
            'quarterly activities report', 'quarterly cashflow report', 'quarterly update',
            'quarterly activities', 'quarterly cashflow', 'quarterly cash flow',
            'quarterly activities and cashflow', 'quarterly activities and cash flow'
        ]
        if any(term in combined for term in quarterly_terms):
            return 'Quarterly'
        resource_terms = [
            'resource', 'reserve', 'jorc', 'ore reserve', 'mineral resource',
            'resource statement', 'reserve statement', 'jorc code', 'jorc compliant',
            'mineral resource estimate', 'ore reserve estimate', 'resource upgrade',
            'reserve upgrade', 'annual resource', 'annual reserve', 'jorc update',
            'mineral resource and ore reserve', 'resource and reserve statement',
            'jorc compliant resource', 'jorc compliant reserve', 'resource reserve',
            'mineral resource statement', 'ore reserve statement', 'annual resource statement',
            'annual reserve statement', 'resource and reserve', 'mineral resource and ore reserve statement',
            'jorc update', 'resource upgrade', 'reserve upgrade', 'annual resource and reserve'
        ]
        if any(term in combined for term in resource_terms):
            return 'Res&Res'
        presentation_terms = [
            'presentation', 'investor day', 'results presentation', 'conference',
            'deck', 'slide', 'investor presentation', 'analyst presentation',
            'results day', 'investor update', 'market update', 'investor briefing',
            'investor day', 'conference deck', 'analyst day', 'investor material',
            'market update', 'investor update', 'corporate presentation', 'agm presentation',
            'investor day presentation', 'analyst day presentation', 'conference presentation',
            'results presentation', 'investor deck', 'analyst deck', 'conference deck',
            'investor material', 'market update', 'investor update', 'investor briefing'
        ]
        if any(term in combined for term in presentation_terms):
            return 'Presentation'
        earnings_terms = [
            'earnings', 'transcript', 'webcast', 'call', 'earnings call',
            'earnings transcript', 'conference call', 'results call',
            'earnings call transcript', 'earnings webcast', 'earnings call materials',
            'earnings conference call', 'quarterly earnings call', 'earnings call recording'
        ]
        if any(term in combined for term in earnings_terms):
            return 'Transcript'
        if any(term in combined for term in ['financial', 'report', 'filing', 'asx']):
            return 'Other'
        return 'Other'
    def download_pdf(self, url: str, output_path: str) -> bool:
        """Download a PDF file from URL, handling redirects and HTML pages with embedded PDFs"""
        try:
            response = self.download_session.get(url, timeout=60, stream=True, allow_redirects=True)
            if response.status_code == 200:
                content_type = response.headers.get('Content-Type', '').lower()
                if 'pdf' in content_type or url.lower().endswith('.pdf'):
                    with open(output_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    return True
                if 'html' in content_type:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    pdf_embed = soup.find(['iframe', 'embed', 'object'], 
                                         src=re.compile(r'\.pdf', re.I))
                    if pdf_embed:
                        pdf_url = urljoin(url, pdf_embed.get('src', ''))
                        return self.download_pdf(pdf_url, output_path)
                    pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                    download_pdf_link = None
                    for link in pdf_links:
                        link_text = link.get_text().lower()
                        if 'download' in link_text or 'pdf' in link_text:
                            download_pdf_link = link
                            break
                    if download_pdf_link:
                        pdf_url = urljoin(url, download_pdf_link.get('href', ''))
                        return self.download_pdf(pdf_url, output_path)
                    elif pdf_links:
                        pdf_url = urljoin(url, pdf_links[0].get('href', ''))
                        return self.download_pdf(pdf_url, output_path)
                    if len(pdf_links) == 0 or 'iluka.com' in url.lower() or 'nsrltd.com' in url.lower():
                        try:
                            page_source = self._get_page_source(url)
                            if page_source:
                                soup = BeautifulSoup(page_source, 'html.parser')
                                if 'iluka.com' in url.lower():
                                    doc_containers = soup.find_all(['div', 'section'], class_=re.compile(r'document|content|main', re.I))
                                    for container in doc_containers:
                                        container_pdf_links = container.find_all('a', href=re.compile(r'\.pdf', re.I))
                                        if container_pdf_links:
                                            pdf_url = urljoin(url, container_pdf_links[0].get('href', ''))
                                            return self.download_pdf(pdf_url, output_path)
                                    download_btns = soup.find_all(['button', 'a'], class_=re.compile(r'download', re.I))
                                    for btn in download_btns:
                                        btn_href = btn.get('href', '')
                                        if btn_href and '.pdf' in btn_href.lower():
                                            pdf_url = urljoin(url, btn_href)
                                            return self.download_pdf(pdf_url, output_path)
                                if 'nsrltd.com' in url.lower():
                                    doc_containers = soup.find_all(['div', 'section', 'article'], 
                                                                  class_=re.compile(r'document|report|result|listing|item|card|search', re.I))
                                    for container in doc_containers:
                                        container_pdf_links = container.find_all('a', href=re.compile(r'\.pdf', re.I))
                                        if container_pdf_links:
                                            pdf_url = urljoin(url, container_pdf_links[0].get('href', ''))
                                            return self.download_pdf(pdf_url, output_path)
                                    download_btns = soup.find_all(['button', 'a'], class_=re.compile(r'download', re.I))
                                    for btn in download_btns:
                                        btn_href = btn.get('href', '')
                                        if btn_href and '.pdf' in btn_href.lower():
                                            pdf_url = urljoin(url, btn_href)
                                            return self.download_pdf(pdf_url, output_path)
                                    scripts = soup.find_all('script')
                                    for script in scripts:
                                        if script.string:
                                            pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                                            for match in pdf_matches:
                                                pdf_url = match.group(1)
                                                if not pdf_url.startswith('http'):
                                                    pdf_url = urljoin(url, pdf_url)
                                                return self.download_pdf(pdf_url, output_path)
                                pdf_links = soup.find_all('a', href=re.compile(r'\.pdf', re.I))
                                if pdf_links:
                                    pdf_url = urljoin(url, pdf_links[0].get('href', ''))
                                    return self.download_pdf(pdf_url, output_path)
                        except Exception as e:
                            if self.logger:
                                self.logger(f"    Error using Selenium for {url}: {str(e)}")
                    download_links = soup.find_all('a', href=re.compile(r'(download|pdf)', re.I))
                    for download_link in download_links:
                        href = download_link.get('href', '')
                        if href:
                            pdf_url = urljoin(url, href)
                            return self.download_pdf(pdf_url, output_path)
                    download_buttons = soup.find_all(['button', 'div'], class_=re.compile(r'download', re.I))
                    for button in download_buttons:
                        button_link = button.find('a', href=re.compile(r'\.pdf|download', re.I))
                        if button_link:
                            pdf_url = urljoin(url, button_link.get('href', ''))
                            return self.download_pdf(pdf_url, output_path)
                    if 'iluka.com' in url.lower():
                        doc_containers = soup.find_all(['div', 'section'], class_=re.compile(r'document|content|main', re.I))
                        for container in doc_containers:
                            container_pdf_links = container.find_all('a', href=re.compile(r'\.pdf', re.I))
                            if container_pdf_links:
                                pdf_url = urljoin(url, container_pdf_links[0].get('href', ''))
                                return self.download_pdf(pdf_url, output_path)
                            download_btns = container.find_all(['button', 'a'], class_=re.compile(r'download', re.I))
                            for btn in download_btns:
                                btn_href = btn.get('href', '')
                                if btn_href and '.pdf' in btn_href.lower():
                                    pdf_url = urljoin(url, btn_href)
                                    return self.download_pdf(pdf_url, output_path)
                        scripts = soup.find_all('script')
                        for script in scripts:
                            if script.string:
                                pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                                for match in pdf_matches:
                                    pdf_url = match.group(1)
                                    if not pdf_url.startswith('http'):
                                        pdf_url = urljoin(url, pdf_url)
                                    return self.download_pdf(pdf_url, output_path)
                    if 'nsrltd.com' in url.lower():
                        doc_containers = soup.find_all(['div', 'section', 'article'], 
                                                      class_=re.compile(r'document|report|result|listing|item|card|search', re.I))
                        for container in doc_containers:
                            container_pdf_links = container.find_all('a', href=re.compile(r'\.pdf', re.I))
                            if container_pdf_links:
                                pdf_url = urljoin(url, container_pdf_links[0].get('href', ''))
                                return self.download_pdf(pdf_url, output_path)
                            download_btns = container.find_all(['button', 'a'], class_=re.compile(r'download', re.I))
                            for btn in download_btns:
                                btn_href = btn.get('href', '')
                                if btn_href and '.pdf' in btn_href.lower():
                                    pdf_url = urljoin(url, btn_href)
                                    return self.download_pdf(pdf_url, output_path)
                        scripts = soup.find_all('script')
                        for script in scripts:
                            if script.string:
                                pdf_matches = re.finditer(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                                for match in pdf_matches:
                                    pdf_url = match.group(1)
                                    if not pdf_url.startswith('http'):
                                        pdf_url = urljoin(url, pdf_url)
                                    return self.download_pdf(pdf_url, output_path)
                    react_pdf = soup.find('div', class_=re.compile(r'react-pdf', re.I))
                    if react_pdf:
                        scripts = soup.find_all('script')
                        for script in scripts:
                            if script.string:
                                pdf_match = re.search(r'["\']([^"\']*\.pdf[^"\']*)["\']', script.string, re.I)
                                if pdf_match:
                                    pdf_url = pdf_match.group(1)
                                    if not pdf_url.startswith('http'):
                                        pdf_url = urljoin(url, pdf_url)
                                    return self.download_pdf(pdf_url, output_path)
                        parent = react_pdf.find_parent(['div', 'section'])
                        if parent:
                            data_pdf = parent.get('data-pdf') or parent.get('data-src') or parent.get('data-url')
                            if data_pdf:
                                pdf_url = urljoin(url, data_pdf)
                                return self.download_pdf(pdf_url, output_path)
                if response.content[:4] == b'%PDF':
                    with open(output_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    return True
        except Exception as e:
            print(f"Error downloading PDF from {url}: {str(e)}")
        return False
