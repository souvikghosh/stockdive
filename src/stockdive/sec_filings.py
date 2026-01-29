"""SEC EDGAR API integration for fetching company filings."""

import httpx
from dataclasses import dataclass
from typing import Optional
from datetime import datetime
import re


SEC_BASE_URL = "https://data.sec.gov"
SEC_SUBMISSIONS_URL = f"{SEC_BASE_URL}/submissions"
SEC_HEADERS = {
    "User-Agent": "StockDive CLI research@stockdive.local",
    "Accept-Encoding": "gzip, deflate",
}


@dataclass
class Filing:
    """SEC Filing information."""
    form_type: str
    filing_date: str
    description: str
    accession_number: str
    primary_document: str
    filing_url: str


def get_cik_from_ticker(ticker: str) -> Optional[str]:
    """Convert ticker symbol to CIK number."""
    try:
        url = "https://www.sec.gov/cgi-bin/browse-edgar"
        params = {
            "action": "getcompany",
            "CIK": ticker,
            "type": "",
            "dateb": "",
            "owner": "include",
            "count": "1",
            "output": "atom"
        }

        with httpx.Client(headers=SEC_HEADERS, timeout=30) as client:
            response = client.get(url, params=params)

            # Extract CIK from the response
            match = re.search(r'CIK=(\d+)', response.text)
            if match:
                return match.group(1).zfill(10)

        # Fallback: try the company tickers JSON
        tickers_url = "https://www.sec.gov/files/company_tickers.json"
        with httpx.Client(headers=SEC_HEADERS, timeout=30) as client:
            response = client.get(tickers_url)
            data = response.json()

            for entry in data.values():
                if entry.get('ticker', '').upper() == ticker.upper():
                    return str(entry.get('cik_str', '')).zfill(10)

        return None
    except Exception as e:
        print(f"Error getting CIK: {e}")
        return None


def get_recent_filings(ticker: str, filing_types: list[str] = None, limit: int = 10) -> list[Filing]:
    """Fetch recent SEC filings for a company."""
    if filing_types is None:
        filing_types = ["10-K", "10-Q", "8-K", "4", "SC 13G", "SC 13D"]

    try:
        cik = get_cik_from_ticker(ticker)
        if not cik:
            return []

        url = f"{SEC_SUBMISSIONS_URL}/CIK{cik}.json"

        with httpx.Client(headers=SEC_HEADERS, timeout=30) as client:
            response = client.get(url)
            response.raise_for_status()
            data = response.json()

        filings = []
        recent = data.get('filings', {}).get('recent', {})

        forms = recent.get('form', [])
        dates = recent.get('filingDate', [])
        accessions = recent.get('accessionNumber', [])
        primary_docs = recent.get('primaryDocument', [])
        descriptions = recent.get('primaryDocDescription', [])

        for i in range(min(len(forms), 100)):  # Check first 100 filings
            form_type = forms[i]

            # Filter by form type
            if filing_types and not any(ft in form_type for ft in filing_types):
                continue

            accession = accessions[i].replace('-', '')
            filing_url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/{primary_docs[i]}"

            filings.append(Filing(
                form_type=form_type,
                filing_date=dates[i],
                description=descriptions[i] if i < len(descriptions) else "",
                accession_number=accessions[i],
                primary_document=primary_docs[i],
                filing_url=filing_url
            ))

            if len(filings) >= limit:
                break

        return filings

    except Exception as e:
        print(f"Error fetching SEC filings: {e}")
        return []


def get_insider_transactions(ticker: str, limit: int = 20) -> list[dict]:
    """Fetch insider trading transactions (Form 4 filings)."""
    try:
        cik = get_cik_from_ticker(ticker)
        if not cik:
            return []

        url = f"{SEC_SUBMISSIONS_URL}/CIK{cik}.json"

        with httpx.Client(headers=SEC_HEADERS, timeout=30) as client:
            response = client.get(url)
            response.raise_for_status()
            data = response.json()

        transactions = []
        recent = data.get('filings', {}).get('recent', {})

        forms = recent.get('form', [])
        dates = recent.get('filingDate', [])
        accessions = recent.get('accessionNumber', [])

        for i in range(min(len(forms), 200)):
            if forms[i] == '4':
                transactions.append({
                    'filing_date': dates[i],
                    'accession_number': accessions[i],
                    'form_type': forms[i]
                })

                if len(transactions) >= limit:
                    break

        return transactions

    except Exception as e:
        print(f"Error fetching insider transactions: {e}")
        return []


def get_latest_10k_summary(ticker: str) -> Optional[dict]:
    """Get summary info from latest 10-K filing."""
    filings = get_recent_filings(ticker, filing_types=["10-K"], limit=1)

    if not filings:
        return None

    latest = filings[0]
    return {
        'filing_date': latest.filing_date,
        'url': latest.filing_url,
        'accession_number': latest.accession_number,
    }


def get_latest_10q_summary(ticker: str) -> Optional[dict]:
    """Get summary info from latest 10-Q filing."""
    filings = get_recent_filings(ticker, filing_types=["10-Q"], limit=1)

    if not filings:
        return None

    latest = filings[0]
    return {
        'filing_date': latest.filing_date,
        'url': latest.filing_url,
        'accession_number': latest.accession_number,
    }
