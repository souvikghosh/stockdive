"""News aggregation from free sources."""

import httpx
import yfinance as yf
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional
from bs4 import BeautifulSoup
import re


@dataclass
class NewsArticle:
    """News article data."""
    title: str
    source: str
    url: str
    published: str
    summary: Optional[str] = None


def get_yahoo_finance_news(ticker: str, limit: int = 10) -> list[NewsArticle]:
    """Fetch news from Yahoo Finance."""
    articles = []

    try:
        url = f"https://finance.yahoo.com/quote/{ticker}/news"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        with httpx.Client(headers=headers, timeout=30, follow_redirects=True) as client:
            response = client.get(url)
            soup = BeautifulSoup(response.text, 'html.parser')

            # Find news items
            news_items = soup.find_all('h3', class_=re.compile(r'.*title.*', re.I))[:limit]

            for item in news_items:
                link = item.find('a')
                if link:
                    title = link.get_text(strip=True)
                    href = link.get('href', '')
                    if href and not href.startswith('http'):
                        href = f"https://finance.yahoo.com{href}"

                    if title:
                        articles.append(NewsArticle(
                            title=title,
                            source="Yahoo Finance",
                            url=href,
                            published="Recent"
                        ))
    except Exception as e:
        pass  # Silently fail, news is supplementary

    return articles[:limit]


def get_finviz_news(ticker: str, limit: int = 10) -> list[NewsArticle]:
    """Fetch news from Finviz."""
    articles = []

    try:
        url = f"https://finviz.com/quote.ashx?t={ticker}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        with httpx.Client(headers=headers, timeout=30) as client:
            response = client.get(url)
            soup = BeautifulSoup(response.text, 'html.parser')

            # Find news table
            news_table = soup.find('table', {'id': 'news-table'})
            if news_table:
                rows = news_table.find_all('tr')[:limit]

                for row in rows:
                    link = row.find('a', class_='tab-link-news')
                    if link:
                        title = link.get_text(strip=True)
                        href = link.get('href', '')

                        # Get date/time
                        td = row.find('td')
                        date_text = td.get_text(strip=True) if td else "Recent"

                        if title:
                            articles.append(NewsArticle(
                                title=title,
                                source="Finviz",
                                url=href,
                                published=date_text.split()[0] if date_text else "Recent"
                            ))
    except Exception as e:
        pass  # Silently fail

    return articles[:limit]


def get_google_news(ticker: str, company_name: str = "", limit: int = 10) -> list[NewsArticle]:
    """Fetch news from Google News RSS."""
    articles = []

    try:
        # Use company name if available, otherwise just ticker
        query = f"{company_name} stock" if company_name else f"{ticker} stock"
        query = query.replace(' ', '+')

        url = f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        with httpx.Client(headers=headers, timeout=30) as client:
            response = client.get(url)
            soup = BeautifulSoup(response.text, 'xml')

            items = soup.find_all('item')[:limit]

            for item in items:
                title = item.find('title')
                link = item.find('link')
                pub_date = item.find('pubDate')
                source = item.find('source')

                if title and link:
                    articles.append(NewsArticle(
                        title=title.get_text(strip=True),
                        source=source.get_text(strip=True) if source else "Google News",
                        url=link.get_text(strip=True),
                        published=pub_date.get_text(strip=True)[:16] if pub_date else "Recent"
                    ))
    except Exception as e:
        pass  # Silently fail

    return articles[:limit]


def get_yfinance_news(ticker: str, limit: int = 10) -> list[NewsArticle]:
    """Fetch news using yfinance library."""
    articles = []

    try:
        stock = yf.Ticker(ticker)
        news = stock.news

        if news:
            for item in news[:limit]:
                # Handle nested content structure in newer yfinance versions
                content = item.get('content', item)

                title = content.get('title', '')
                if not title:
                    continue

                # Get publication date
                pub_date_str = content.get('pubDate', '')
                if pub_date_str:
                    try:
                        pub_date = pub_date_str[:16].replace('T', ' ')
                    except:
                        pub_date = "Recent"
                else:
                    pub_date = "Recent"

                # Get provider/source
                provider = content.get('provider', {})
                source = provider.get('displayName', 'Unknown') if isinstance(provider, dict) else 'Unknown'

                # Get URL
                canonical = content.get('canonicalUrl', {})
                url = canonical.get('url', '') if isinstance(canonical, dict) else ''

                articles.append(NewsArticle(
                    title=title,
                    source=source,
                    url=url,
                    published=pub_date
                ))
    except Exception:
        pass

    return articles[:limit]


def aggregate_news(ticker: str, company_name: str = "", limit: int = 15) -> list[NewsArticle]:
    """Aggregate news from multiple sources."""
    all_articles = []

    # Primary source: yfinance (most reliable)
    all_articles.extend(get_yfinance_news(ticker, limit=limit))

    # Fallback sources if yfinance returns nothing
    if len(all_articles) < 5:
        all_articles.extend(get_finviz_news(ticker, limit=limit))
        all_articles.extend(get_google_news(ticker, company_name, limit=limit))

    # Deduplicate by title similarity
    seen_titles = set()
    unique_articles = []

    for article in all_articles:
        # Simple dedup by checking if title words overlap significantly
        title_words = set(article.title.lower().split()[:5])

        is_duplicate = False
        for seen in seen_titles:
            seen_words = set(seen.lower().split()[:5])
            if len(title_words & seen_words) >= 3:
                is_duplicate = True
                break

        if not is_duplicate:
            seen_titles.add(article.title)
            unique_articles.append(article)

    return unique_articles[:limit]
