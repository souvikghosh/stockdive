"""Financial data fetching using yfinance."""

import yfinance as yf
from dataclasses import dataclass
from typing import Optional
import pandas as pd


@dataclass
class StockOverview:
    """Basic stock information."""
    symbol: str
    name: str
    sector: str
    industry: str
    market_cap: float
    price: float
    pe_ratio: Optional[float]
    forward_pe: Optional[float]
    peg_ratio: Optional[float]
    price_to_book: Optional[float]
    dividend_yield: Optional[float]
    beta: Optional[float]
    fifty_two_week_high: float
    fifty_two_week_low: float
    avg_volume: int
    description: str


@dataclass
class FinancialMetrics:
    """Key financial metrics."""
    revenue: Optional[float]
    revenue_growth: Optional[float]
    gross_profit: Optional[float]
    gross_margin: Optional[float]
    operating_income: Optional[float]
    operating_margin: Optional[float]
    net_income: Optional[float]
    profit_margin: Optional[float]
    free_cash_flow: Optional[float]
    total_debt: Optional[float]
    total_cash: Optional[float]
    debt_to_equity: Optional[float]
    current_ratio: Optional[float]
    return_on_equity: Optional[float]
    return_on_assets: Optional[float]


def get_stock_overview(symbol: str) -> Optional[StockOverview]:
    """Fetch basic stock overview."""
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info

        if not info or 'symbol' not in info:
            return None

        return StockOverview(
            symbol=info.get('symbol', symbol),
            name=info.get('longName', info.get('shortName', 'N/A')),
            sector=info.get('sector', 'N/A'),
            industry=info.get('industry', 'N/A'),
            market_cap=info.get('marketCap', 0),
            price=info.get('currentPrice', info.get('regularMarketPrice', 0)),
            pe_ratio=info.get('trailingPE'),
            forward_pe=info.get('forwardPE'),
            peg_ratio=info.get('pegRatio'),
            price_to_book=info.get('priceToBook'),
            dividend_yield=info.get('dividendYield'),
            beta=info.get('beta'),
            fifty_two_week_high=info.get('fiftyTwoWeekHigh', 0),
            fifty_two_week_low=info.get('fiftyTwoWeekLow', 0),
            avg_volume=info.get('averageVolume', 0),
            description=info.get('longBusinessSummary', 'No description available.')
        )
    except Exception as e:
        print(f"Error fetching overview: {e}")
        return None


def get_financial_metrics(symbol: str) -> Optional[FinancialMetrics]:
    """Fetch key financial metrics."""
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info

        # Get financial statements for more detailed data
        try:
            income_stmt = ticker.income_stmt
            balance_sheet = ticker.balance_sheet
            cash_flow = ticker.cash_flow
        except:
            income_stmt = pd.DataFrame()
            balance_sheet = pd.DataFrame()
            cash_flow = pd.DataFrame()

        # Calculate revenue growth if possible
        revenue_growth = None
        if not income_stmt.empty and 'Total Revenue' in income_stmt.index:
            revenues = income_stmt.loc['Total Revenue']
            if len(revenues) >= 2:
                current = revenues.iloc[0]
                previous = revenues.iloc[1]
                if previous and previous != 0:
                    revenue_growth = (current - previous) / previous

        return FinancialMetrics(
            revenue=info.get('totalRevenue'),
            revenue_growth=revenue_growth,
            gross_profit=info.get('grossProfits'),
            gross_margin=info.get('grossMargins'),
            operating_income=info.get('operatingIncome'),
            operating_margin=info.get('operatingMargins'),
            net_income=info.get('netIncomeToCommon'),
            profit_margin=info.get('profitMargins'),
            free_cash_flow=info.get('freeCashflow'),
            total_debt=info.get('totalDebt'),
            total_cash=info.get('totalCash'),
            debt_to_equity=info.get('debtToEquity'),
            current_ratio=info.get('currentRatio'),
            return_on_equity=info.get('returnOnEquity'),
            return_on_assets=info.get('returnOnAssets'),
        )
    except Exception as e:
        print(f"Error fetching financials: {e}")
        return None


def get_price_history(symbol: str, period: str = "1y") -> pd.DataFrame:
    """Get historical price data."""
    try:
        ticker = yf.Ticker(symbol)
        return ticker.history(period=period)
    except Exception as e:
        print(f"Error fetching price history: {e}")
        return pd.DataFrame()


def get_analyst_recommendations(symbol: str) -> dict:
    """Get analyst recommendations and upgrades/downgrades."""
    try:
        ticker = yf.Ticker(symbol)

        result = {
            'summary': pd.DataFrame(),
            'upgrades': pd.DataFrame()
        }

        # Get recommendation summary (strongBuy, buy, hold, sell, strongSell)
        recs = ticker.recommendations
        if recs is not None and not recs.empty:
            result['summary'] = recs.head(1)  # Current month

        # Get recent upgrades/downgrades
        upgrades = ticker.upgrades_downgrades
        if upgrades is not None and not upgrades.empty:
            result['upgrades'] = upgrades.tail(10)

        return result
    except Exception as e:
        return {'summary': pd.DataFrame(), 'upgrades': pd.DataFrame()}


def get_earnings_history(symbol: str) -> pd.DataFrame:
    """Get earnings history with surprises."""
    try:
        ticker = yf.Ticker(symbol)
        earnings = ticker.earnings_history
        if earnings is not None and not earnings.empty:
            return earnings
        return pd.DataFrame()
    except Exception as e:
        print(f"Error fetching earnings: {e}")
        return pd.DataFrame()


def get_major_holders(symbol: str) -> dict:
    """Get major holders information."""
    try:
        ticker = yf.Ticker(symbol)
        major = ticker.major_holders
        institutional = ticker.institutional_holders

        return {
            'major_holders': major if major is not None else pd.DataFrame(),
            'institutional': institutional.head(10) if institutional is not None and not institutional.empty else pd.DataFrame()
        }
    except Exception as e:
        print(f"Error fetching holders: {e}")
        return {'major_holders': pd.DataFrame(), 'institutional': pd.DataFrame()}
