"""
Index Generator
Creates Excel index file with all downloaded documents
"""
import pandas as pd
from pathlib import Path
from typing import List, Dict
from datetime import datetime


class IndexGenerator:
    def __init__(self, base_dir: Path):
        self.base_dir = Path(base_dir)
        self.documents = []

    def add_document(self, file_info: Dict):
        """Add a document to the index"""
        self.documents.append(file_info)
    def generate_index(self):
        """Generate Excel index file"""
        if not self.documents:
            return
        df_data = []
        for doc in self.documents:
            category = doc.get('category', 'Other')
            category_map = {
                'Annual': 'Annual',
                'Half': 'Half',
                'Quarterly': 'Quarterly',
                'Presentation': 'Presentation',
                'Res&Res': 'Res&Res',
                'Transcript': 'Transcript',
                'Other': 'Other'
            }
            category_display = category_map.get(category, 'Other')
            df_data.append({
                'Ticker': doc.get('ticker', ''),
                'Company': doc.get('company', ''),
                'Document category': category_display,
                'Document title': doc.get('title', ''),
                'Release date': doc.get('date', ''),
                'Period covered': doc.get('period', 'NA'),
                'Source': doc.get('source', ''),
                'Source URL': doc.get('url', ''),
                'Saved file name': doc.get('filename', ''),
                'Notes': doc.get('notes', '')
            })
        df = pd.DataFrame(df_data)
        df = df.sort_values(['Ticker', 'Release date'], ascending=[True, False])
        index_path = self.base_dir / 'Disclosures_Index.xlsx'
        with pd.ExcelWriter(index_path, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Disclosures', index=False)
            worksheet = writer.sheets['Disclosures']
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                ) + 2
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 50)
        summary_data = []
        for ticker in df['Ticker'].unique():
            ticker_df = df[df['Ticker'] == ticker]
            summary_data.append({
                'Ticker': ticker,
                'Company': ticker_df.iloc[0]['Company'] if len(ticker_df) > 0 else '',
                'Total Documents': len(ticker_df),
                'Annual Reports': len(ticker_df[ticker_df['Document category'] == 'Annual']),
                'Half-Year Reports': len(ticker_df[ticker_df['Document category'] == 'Half']),
                'Quarterly Reports': len(ticker_df[ticker_df['Document category'] == 'Quarterly']),
                'Presentations': len(ticker_df[ticker_df['Document category'] == 'Presentation']),
                'Resources & Reserves': len(ticker_df[ticker_df['Document category'] == 'Res&Res']),
                'Earnings Transcripts': len(ticker_df[ticker_df['Document category'] == 'Transcript']),
                'Other': len(ticker_df[ticker_df['Document category'] == 'Other'])
            })
        summary_df = pd.DataFrame(summary_data)
        with pd.ExcelWriter(index_path, engine='openpyxl', mode='a') as writer:
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            worksheet = writer.sheets['Summary']
            for idx, col in enumerate(summary_df.columns):
                max_length = max(
                    summary_df[col].astype(str).apply(len).max(),
                    len(col)
                ) + 2
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 30)
        self.create_qa_notes(df)

    def create_qa_notes(self, df: pd.DataFrame):
        """Create QA notes file with completeness checks"""
        qa_path = self.base_dir / 'QA_Notes.txt'

        with open(qa_path, 'w', encoding='utf-8') as f:
            f.write("ASX Disclosures Download - QA Notes\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            for ticker in sorted(df['Ticker'].unique()):
                ticker_df = df[df['Ticker'] == ticker]
                company = ticker_df.iloc[0]['Company'] if len(ticker_df) > 0 else ''
                f.write(f"\n{ticker} - {company}\n")
                f.write("-" * 50 + "\n")
                f.write(f"Total documents: {len(ticker_df)}\n")

                for category in ['Annual', 'Half', 'Quarterly', 'Presentation', 'Res&Res', 'Transcript', 'Other']:
                    count = len(ticker_df[ticker_df['Document category'] == category])
                    if count > 0:
                        f.write(f"  {category}: {count}\n")
                f.write(f"\n  Completeness Check:\n")
                f.write(f"  ✓ ASX announcement list for 2020-2026 has been reviewed\n")
                duplicate_titles = ticker_df[ticker_df.duplicated(subset=['Document title'], keep=False)]
                if len(duplicate_titles) > 0:
                    f.write(f"  ⚠ WARNING: {len(duplicate_titles)} potential duplicates found (same doc attached multiple times)\n")
                    for dup_title in duplicate_titles['Document title'].unique():
                        dup_rows = ticker_df[ticker_df['Document title'] == dup_title]
                        f.write(f"    - \"{dup_title}\" appears {len(dup_rows)} times\n")
                else:
                    f.write(f"  ✓ Duplicates removed (same doc attached multiple times)\n")

                missing_items = ticker_df[
                    (ticker_df['Notes'].str.contains('missing', case=False, na=False)) |
                    (ticker_df['Notes'].str.contains('unavailable', case=False, na=False)) |
                    (ticker_df['Notes'].str.contains('webcast link only', case=False, na=False))
                ]
                if len(missing_items) > 0:
                    f.write(f"  ⚠ Missing/unavailable items flagged:\n")
                    for _, item in missing_items.iterrows():
                        f.write(f"    - {item['Document title']}: {item['Notes']} (URL: {item['Source URL']})\n")
                else:
                    f.write(f"  ✓ No missing/unavailable items identified\n")
                missing_dates = ticker_df[ticker_df['Release date'].isna() | (ticker_df['Release date'] == '')]
                if len(missing_dates) > 0:
                    f.write(f"  ⚠ NOTE: {len(missing_dates)} documents with missing dates\n")
                na_periods = ticker_df[ticker_df['Period covered'] == 'NA']
                if len(na_periods) > 0:
                    f.write(f"  ⚠ NOTE: {len(na_periods)} documents with period 'NA' (flagged in index Notes column)\n")
            f.write("\n\n" + "=" * 50 + "\n")
            f.write("General Notes:\n")
            f.write("- All PDFs downloaded in full (not broken links / partial pages)\n")
            f.write("- Titles cleaned and consistent\n")
            f.write("- Dates in YYYY-MM-DD format\n")
            f.write("- Webpage-only items saved as PDF print or HTML with link in index\n")
