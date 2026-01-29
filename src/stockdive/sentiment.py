"""Social sentiment analysis from free sources."""

import httpx
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional
import re
import json


@dataclass
class RedditPost:
    """Reddit post/comment data."""
    title: str
    subreddit: str
    score: int
    num_comments: int
    url: str
    created: str
    sentiment_hint: str  # bullish, bearish, neutral based on keywords


@dataclass
class SentimentSummary:
    """Overall sentiment summary."""
    bullish_count: int
    bearish_count: int
    neutral_count: int
    total_mentions: int
    trending_score: float  # 0-100
    top_posts: list[RedditPost]


# Keywords for simple sentiment analysis
BULLISH_KEYWORDS = [
    'buy', 'calls', 'moon', 'rocket', 'bullish', 'long', 'undervalued',
    'breakout', 'squeeze', 'diamond hands', 'hold', 'buying', 'accumulate',
    'upgrade', 'beat', 'growth', 'strong', 'positive'
]

BEARISH_KEYWORDS = [
    'sell', 'puts', 'short', 'bearish', 'overvalued', 'dump', 'crash',
    'downgrade', 'miss', 'weak', 'negative', 'avoid', 'red flag',
    'paper hands', 'exit', 'falling', 'decline'
]


def analyze_sentiment(text: str) -> str:
    """Simple keyword-based sentiment analysis."""
    text_lower = text.lower()

    bullish_score = sum(1 for kw in BULLISH_KEYWORDS if kw in text_lower)
    bearish_score = sum(1 for kw in BEARISH_KEYWORDS if kw in text_lower)

    if bullish_score > bearish_score:
        return "bullish"
    elif bearish_score > bullish_score:
        return "bearish"
    return "neutral"


def search_reddit_posts(ticker: str, limit: int = 25) -> list[RedditPost]:
    """Search Reddit for stock mentions using public JSON endpoints."""
    posts = []
    subreddits = ['wallstreetbets', 'stocks', 'investing', 'stockmarket']

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StockDive/1.0"
    }

    for subreddit in subreddits:
        try:
            # Use Reddit's public JSON API
            url = f"https://www.reddit.com/r/{subreddit}/search.json"
            params = {
                'q': ticker,
                'restrict_sr': 'true',
                'sort': 'new',
                'limit': 10,
                't': 'week'
            }

            with httpx.Client(headers=headers, timeout=15) as client:
                response = client.get(url, params=params)

                if response.status_code == 200:
                    data = response.json()
                    children = data.get('data', {}).get('children', [])

                    for child in children:
                        post_data = child.get('data', {})
                        title = post_data.get('title', '')

                        # Check if ticker is actually mentioned
                        if ticker.upper() not in title.upper() and f"${ticker.upper()}" not in title.upper():
                            continue

                        created_utc = post_data.get('created_utc', 0)
                        created_date = datetime.fromtimestamp(created_utc).strftime('%Y-%m-%d') if created_utc else 'Unknown'

                        posts.append(RedditPost(
                            title=title[:100] + ('...' if len(title) > 100 else ''),
                            subreddit=subreddit,
                            score=post_data.get('score', 0),
                            num_comments=post_data.get('num_comments', 0),
                            url=f"https://reddit.com{post_data.get('permalink', '')}",
                            created=created_date,
                            sentiment_hint=analyze_sentiment(title)
                        ))

        except Exception as e:
            continue  # Skip failed subreddits

    # Sort by score and return
    posts.sort(key=lambda x: x.score, reverse=True)
    return posts[:limit]


def get_stocktwits_sentiment(ticker: str) -> Optional[dict]:
    """Get sentiment from StockTwits."""
    try:
        url = f"https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json"
        headers = {
            "User-Agent": "Mozilla/5.0 StockDive/1.0"
        }

        with httpx.Client(headers=headers, timeout=15) as client:
            response = client.get(url)

            if response.status_code == 200:
                data = response.json()
                symbol = data.get('symbol', {})

                return {
                    'watchlist_count': symbol.get('watchlist_count', 0),
                    'sentiment': symbol.get('sentiment', {})
                }
    except Exception:
        pass

    return None


def get_sentiment_summary(ticker: str) -> SentimentSummary:
    """Get overall sentiment summary."""
    posts = search_reddit_posts(ticker)

    bullish = sum(1 for p in posts if p.sentiment_hint == 'bullish')
    bearish = sum(1 for p in posts if p.sentiment_hint == 'bearish')
    neutral = sum(1 for p in posts if p.sentiment_hint == 'neutral')
    total = len(posts)

    # Calculate trending score based on total engagement
    total_score = sum(p.score for p in posts)
    total_comments = sum(p.num_comments for p in posts)

    # Normalize to 0-100 (rough heuristic)
    trending_score = min(100, (total_score + total_comments) / 10)

    return SentimentSummary(
        bullish_count=bullish,
        bearish_count=bearish,
        neutral_count=neutral,
        total_mentions=total,
        trending_score=trending_score,
        top_posts=posts[:10]
    )
