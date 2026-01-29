"""Rich display formatting for terminal output."""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.columns import Columns
from rich.text import Text
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import box
import pandas as pd
from typing import Optional

from .financials import StockOverview, FinancialMetrics
from .sec_filings import Filing
from .news import NewsArticle
from .sentiment import SentimentSummary, RedditPost


console = Console()


def format_number(num: Optional[float], prefix: str = "", suffix: str = "", decimals: int = 2) -> str:
    """Format large numbers with K, M, B suffixes."""
    if num is None:
        return "N/A"

    abs_num = abs(num)
    sign = "-" if num < 0 else ""

    if abs_num >= 1_000_000_000_000:
        formatted = f"{sign}{abs_num / 1_000_000_000_000:.{decimals}f}T"
    elif abs_num >= 1_000_000_000:
        formatted = f"{sign}{abs_num / 1_000_000_000:.{decimals}f}B"
    elif abs_num >= 1_000_000:
        formatted = f"{sign}{abs_num / 1_000_000:.{decimals}f}M"
    elif abs_num >= 1_000:
        formatted = f"{sign}{abs_num / 1_000:.{decimals}f}K"
    else:
        formatted = f"{sign}{abs_num:.{decimals}f}"

    return f"{prefix}{formatted}{suffix}"


def format_percent(num: Optional[float]) -> str:
    """Format number as percentage."""
    if num is None:
        return "N/A"
    return f"{num * 100:.2f}%" if abs(num) < 1 else f"{num:.2f}%"


def color_percent(num: Optional[float]) -> Text:
    """Color a percentage green/red based on value."""
    if num is None:
        return Text("N/A", style="dim")

    pct = num * 100 if abs(num) < 1 else num
    color = "green" if pct >= 0 else "red"
    return Text(f"{pct:+.2f}%", style=color)


def display_overview(overview: StockOverview):
    """Display stock overview panel."""
    console.print()
    console.print(Panel(
        f"[bold cyan]{overview.name}[/] ([yellow]{overview.symbol}[/])\n"
        f"[dim]{overview.sector} • {overview.industry}[/]",
        title="Stock Overview",
        box=box.ROUNDED
    ))

    # Price info
    price_table = Table(show_header=False, box=None, padding=(0, 2))
    price_table.add_column("Label", style="dim")
    price_table.add_column("Value", style="bold")

    price_table.add_row("Current Price", f"${overview.price:.2f}")
    price_table.add_row("Market Cap", format_number(overview.market_cap, prefix="$"))
    price_table.add_row("52W High", f"${overview.fifty_two_week_high:.2f}")
    price_table.add_row("52W Low", f"${overview.fifty_two_week_low:.2f}")
    price_table.add_row("Avg Volume", format_number(overview.avg_volume))

    # Valuation info
    val_table = Table(show_header=False, box=None, padding=(0, 2))
    val_table.add_column("Label", style="dim")
    val_table.add_column("Value", style="bold")

    val_table.add_row("P/E Ratio", f"{overview.pe_ratio:.2f}" if overview.pe_ratio else "N/A")
    val_table.add_row("Forward P/E", f"{overview.forward_pe:.2f}" if overview.forward_pe else "N/A")
    val_table.add_row("PEG Ratio", f"{overview.peg_ratio:.2f}" if overview.peg_ratio else "N/A")
    val_table.add_row("P/B Ratio", f"{overview.price_to_book:.2f}" if overview.price_to_book else "N/A")
    val_table.add_row("Beta", f"{overview.beta:.2f}" if overview.beta else "N/A")

    if overview.dividend_yield:
        # Dividend yield from yfinance is already a decimal (e.g., 0.0041 for 0.41%)
        div_yield = overview.dividend_yield
        if div_yield > 0.2:  # Likely already in percent form
            div_yield = div_yield / 100
        val_table.add_row("Div Yield", f"{div_yield * 100:.2f}%")

    console.print(Columns([
        Panel(price_table, title="Price", box=box.SIMPLE),
        Panel(val_table, title="Valuation", box=box.SIMPLE)
    ]))

    # Description
    if overview.description and overview.description != "No description available.":
        desc = overview.description[:500] + "..." if len(overview.description) > 500 else overview.description
        console.print(Panel(desc, title="About", box=box.SIMPLE))


def display_financials(metrics: FinancialMetrics):
    """Display financial metrics."""
    console.print()
    console.print("[bold]Financial Metrics[/]", style="cyan")

    table = Table(box=box.SIMPLE_HEAD)
    table.add_column("Metric", style="dim")
    table.add_column("Value", justify="right")
    table.add_column("Metric", style="dim")
    table.add_column("Value", justify="right")

    rows = [
        ("Revenue", format_number(metrics.revenue, prefix="$"), "Net Income", format_number(metrics.net_income, prefix="$")),
        ("Revenue Growth", format_percent(metrics.revenue_growth), "Profit Margin", format_percent(metrics.profit_margin)),
        ("Gross Profit", format_number(metrics.gross_profit, prefix="$"), "Operating Margin", format_percent(metrics.operating_margin)),
        ("Free Cash Flow", format_number(metrics.free_cash_flow, prefix="$"), "Gross Margin", format_percent(metrics.gross_margin)),
        ("Total Cash", format_number(metrics.total_cash, prefix="$"), "Total Debt", format_number(metrics.total_debt, prefix="$")),
        ("Current Ratio", f"{metrics.current_ratio:.2f}" if metrics.current_ratio else "N/A", "D/E Ratio", f"{metrics.debt_to_equity:.2f}" if metrics.debt_to_equity else "N/A"),
        ("ROE", format_percent(metrics.return_on_equity), "ROA", format_percent(metrics.return_on_assets)),
    ]

    for row in rows:
        table.add_row(*row)

    console.print(table)


def display_filings(filings: list[Filing]):
    """Display SEC filings."""
    if not filings:
        console.print("[dim]No SEC filings found.[/]")
        return

    console.print()
    console.print("[bold]Recent SEC Filings[/]", style="cyan")

    table = Table(box=box.SIMPLE_HEAD)
    table.add_column("Form", style="yellow")
    table.add_column("Date")
    table.add_column("Description")
    table.add_column("Link", style="dim")

    for filing in filings[:10]:
        desc = filing.description[:40] + "..." if len(filing.description) > 40 else filing.description
        table.add_row(
            filing.form_type,
            filing.filing_date,
            desc or "-",
            f"[link={filing.filing_url}]View[/link]"
        )

    console.print(table)


def display_news(articles: list[NewsArticle]):
    """Display news articles."""
    if not articles:
        console.print("[dim]No news found.[/]")
        return

    console.print()
    console.print("[bold]Recent News[/]", style="cyan")

    for i, article in enumerate(articles[:10], 1):
        title = article.title[:80] + "..." if len(article.title) > 80 else article.title
        console.print(f"  {i}. {title}")
        console.print(f"     [dim]{article.source} • {article.published}[/]")
        if article.url:
            console.print(f"     [dim blue][link={article.url}]{article.url[:60]}...[/link][/]")
        console.print()


def display_sentiment(sentiment: SentimentSummary):
    """Display sentiment analysis."""
    console.print()
    console.print("[bold]Social Sentiment[/]", style="cyan")

    # Summary stats
    total = sentiment.total_mentions or 1
    bullish_pct = (sentiment.bullish_count / total) * 100
    bearish_pct = (sentiment.bearish_count / total) * 100

    summary = Table(show_header=False, box=None)
    summary.add_column("Metric", style="dim")
    summary.add_column("Value")

    summary.add_row("Total Mentions", str(sentiment.total_mentions))
    summary.add_row("Bullish", f"[green]{sentiment.bullish_count} ({bullish_pct:.0f}%)[/]")
    summary.add_row("Bearish", f"[red]{sentiment.bearish_count} ({bearish_pct:.0f}%)[/]")
    summary.add_row("Neutral", str(sentiment.neutral_count))
    summary.add_row("Trending Score", f"{sentiment.trending_score:.0f}/100")

    console.print(summary)

    # Top posts
    if sentiment.top_posts:
        console.print()
        console.print("[dim]Top Reddit Mentions:[/]")

        for i, post in enumerate(sentiment.top_posts[:5], 1):
            sentiment_color = {"bullish": "green", "bearish": "red", "neutral": "white"}.get(post.sentiment_hint, "white")
            console.print(f"  {i}. [{sentiment_color}]{post.title}[/]")
            console.print(f"     [dim]r/{post.subreddit} • {post.score} pts • {post.num_comments} comments[/]")


def display_holders(holders_data: dict):
    """Display major holders information."""
    console.print()
    console.print("[bold]Ownership[/]", style="cyan")

    major = holders_data.get('major_holders')
    if major is not None and not major.empty:
        console.print("[dim]Major Holders:[/]")

        # Map index names to readable descriptions
        label_map = {
            'insidersPercentHeld': 'Insiders',
            'institutionsPercentHeld': 'Institutions',
            'institutionsFloatPercentHeld': 'Institutions (Float)',
            'institutionsCount': 'Number of Institutions'
        }

        for idx in major.index:
            value = major.loc[idx, 'Value'] if 'Value' in major.columns else major.loc[idx].iloc[0]
            desc = label_map.get(idx, idx)

            # Format percentage values vs counts
            if 'Percent' in str(idx) or 'percent' in str(idx).lower():
                value = f"{value * 100:.2f}%"
            elif isinstance(value, (int, float)):
                value = f"{value:,.0f}"

            console.print(f"  • {desc}: {value}")
        console.print()

    institutional = holders_data.get('institutional')
    if institutional is not None and not institutional.empty:
        console.print("[dim]Top Institutional Holders:[/]")
        table = Table(box=box.SIMPLE)
        table.add_column("Holder")
        table.add_column("Shares", justify="right")
        table.add_column("Value", justify="right")

        for _, row in institutional.head(5).iterrows():
            holder = str(row.get('Holder', 'Unknown'))[:30]
            shares = format_number(row.get('Shares', 0))
            value = format_number(row.get('Value', 0), prefix="$")
            table.add_row(holder, shares, value)

        console.print(table)


def display_recommendations(recs_data: dict):
    """Display analyst recommendations."""
    if not recs_data:
        return

    summary = recs_data.get('summary', pd.DataFrame())
    upgrades = recs_data.get('upgrades', pd.DataFrame())

    # Display summary if available
    if not summary.empty:
        console.print()
        console.print("[bold]Analyst Consensus[/]", style="cyan")

        row = summary.iloc[0]
        strong_buy = int(row.get('strongBuy', 0))
        buy = int(row.get('buy', 0))
        hold = int(row.get('hold', 0))
        sell = int(row.get('sell', 0))
        strong_sell = int(row.get('strongSell', 0))
        total = strong_buy + buy + hold + sell + strong_sell

        if total > 0:
            console.print(f"  [green]Strong Buy: {strong_buy}[/] | [green]Buy: {buy}[/] | Hold: {hold} | [red]Sell: {sell}[/] | [red]Strong Sell: {strong_sell}[/]")
            console.print(f"  [dim]Total analysts: {total}[/]")

    # Display recent upgrades/downgrades
    if not upgrades.empty:
        console.print()
        console.print("[bold]Recent Analyst Actions[/]", style="cyan")

        table = Table(box=box.SIMPLE)
        table.add_column("Date")
        table.add_column("Firm")
        table.add_column("Rating")
        table.add_column("Action")

        for idx, row in upgrades.tail(5).iterrows():
            date = str(idx)[:10] if idx else "N/A"
            firm = str(row.get('Firm', 'Unknown'))[:25]
            to_grade = str(row.get('ToGrade', 'N/A'))
            from_grade = str(row.get('FromGrade', ''))
            action = str(row.get('Action', ''))

            # Format rating change
            if from_grade and from_grade != 'nan':
                rating = f"{from_grade} -> {to_grade}"
            else:
                rating = to_grade

            # Color code
            action_lower = action.lower()
            if 'upgrade' in action_lower:
                action = f"[green]{action}[/]"
            elif 'downgrade' in action_lower:
                action = f"[red]{action}[/]"

            table.add_row(date, firm, rating, action)

        console.print(table)


def create_progress() -> Progress:
    """Create a progress indicator."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True
    )


def print_error(message: str):
    """Print error message."""
    console.print(f"[red]Error:[/] {message}")


def print_success(message: str):
    """Print success message."""
    console.print(f"[green]✓[/] {message}")


def print_header(ticker: str):
    """Print research header."""
    console.print()
    console.print(f"[bold cyan]━━━ StockDive Research: {ticker.upper()} ━━━[/]")
