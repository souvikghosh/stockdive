"""Main CLI interface for StockDive."""

import sys
import typer
from typing import Optional
from rich.console import Console

from . import __version__
from .financials import (
    get_stock_overview,
    get_financial_metrics,
    get_analyst_recommendations,
    get_major_holders,
)
from .sec_filings import get_recent_filings, get_latest_10k_summary, get_latest_10q_summary
from .news import aggregate_news
from .sentiment import get_sentiment_summary
from .display import (
    console,
    display_overview,
    display_financials,
    display_filings,
    display_news,
    display_sentiment,
    display_holders,
    display_recommendations,
    create_progress,
    print_error,
    print_header,
)

# Commands that should not be treated as tickers
SUBCOMMANDS = {'compare', 'watch', 'filings', 'version', 'help', '--help', '-h'}

app = typer.Typer(
    name="stockdive",
    help="Deep research CLI tool for stock analysis",
    add_completion=False,
    no_args_is_help=False,
)


def run_research(
    ticker: str,
    full: bool = False,
    financials_only: bool = False,
    filings_only: bool = False,
    news_only: bool = False,
    sentiment_only: bool = False,
    holders_only: bool = False,
):
    """Run research on a stock ticker."""
    ticker = ticker.upper()
    print_header(ticker)

    # Determine what to show
    show_all = not any([financials_only, filings_only, news_only, sentiment_only, holders_only])

    overview = None
    with create_progress() as progress:
        # Always fetch overview first
        if show_all or financials_only:
            task = progress.add_task("Fetching stock data...", total=None)
            overview = get_stock_overview(ticker)
            progress.remove_task(task)

            if not overview:
                print_error(f"Could not find stock data for '{ticker}'. Check the ticker symbol.")
                raise typer.Exit(1)

            display_overview(overview)

        # Financials
        if show_all or financials_only:
            task = progress.add_task("Fetching financials...", total=None)
            metrics = get_financial_metrics(ticker)
            progress.remove_task(task)

            if metrics:
                display_financials(metrics)

        # Analyst recommendations (if full)
        if full or financials_only:
            task = progress.add_task("Fetching analyst data...", total=None)
            recs = get_analyst_recommendations(ticker)
            holders_data = get_major_holders(ticker)
            progress.remove_task(task)

            display_recommendations(recs)
            display_holders(holders_data)

        # SEC Filings
        if show_all or filings_only or full:
            task = progress.add_task("Fetching SEC filings...", total=None)
            sec_filings = get_recent_filings(ticker, limit=10)
            progress.remove_task(task)

            display_filings(sec_filings)

        # News
        if show_all or news_only or full:
            task = progress.add_task("Aggregating news...", total=None)
            company_name = overview.name if overview else ""
            articles = aggregate_news(ticker, company_name)
            progress.remove_task(task)

            display_news(articles)

        # Sentiment (only if explicitly requested or full)
        if sentiment_only or full:
            task = progress.add_task("Analyzing sentiment...", total=None)
            sentiment_data = get_sentiment_summary(ticker)
            progress.remove_task(task)

            display_sentiment(sentiment_data)

    console.print()
    console.print("[dim]━━━ End of Report ━━━[/]")
    console.print()


@app.command("research", hidden=True)
def research_cmd(
    ticker: str = typer.Argument(..., help="Stock ticker symbol"),
    full: bool = typer.Option(False, "--full", "-f", help="Full research including sentiment"),
    financials: bool = typer.Option(False, "--financials", help="Financials only"),
    filings_flag: bool = typer.Option(False, "--filings", help="SEC filings only"),
    news: bool = typer.Option(False, "--news", "-n", help="News only"),
    sentiment: bool = typer.Option(False, "--sentiment", "-s", help="Sentiment only"),
    holders: bool = typer.Option(False, "--holders", help="Ownership only"),
):
    """Research a stock ticker."""
    run_research(
        ticker=ticker,
        full=full,
        financials_only=financials,
        filings_only=filings_flag,
        news_only=news,
        sentiment_only=sentiment,
        holders_only=holders,
    )


@app.command()
def compare(
    tickers: str = typer.Argument(..., help="Comma-separated ticker symbols (e.g., AAPL,MSFT,GOOGL)"),
):
    """
    Compare multiple stocks side by side.

    Example:
        stockdive compare AAPL,MSFT,GOOGL
    """
    from rich.table import Table
    from rich import box

    ticker_list = [t.strip().upper() for t in tickers.split(",")]

    if len(ticker_list) < 2:
        print_error("Please provide at least 2 tickers to compare.")
        raise typer.Exit(1)

    if len(ticker_list) > 5:
        print_error("Maximum 5 tickers for comparison.")
        raise typer.Exit(1)

    console.print()
    console.print("[bold cyan]━━━ Stock Comparison ━━━[/]")

    stocks = []
    with create_progress() as progress:
        for ticker in ticker_list:
            task = progress.add_task(f"Fetching {ticker}...", total=None)
            overview = get_stock_overview(ticker)
            metrics = get_financial_metrics(ticker)
            progress.remove_task(task)

            if overview:
                stocks.append({
                    'ticker': ticker,
                    'overview': overview,
                    'metrics': metrics
                })
            else:
                console.print(f"[yellow]Warning: Could not fetch {ticker}[/]")

    if not stocks:
        print_error("No valid stocks found.")
        raise typer.Exit(1)

    # Create comparison table
    table = Table(box=box.SIMPLE_HEAD)
    table.add_column("Metric", style="dim")

    for stock in stocks:
        table.add_column(stock['ticker'], justify="right", style="bold")

    # Helper function
    def fmt(val, prefix="", pct=False):
        if val is None:
            return "N/A"
        if pct:
            return f"{val * 100:.1f}%" if abs(val) < 1 else f"{val:.1f}%"
        if isinstance(val, (int, float)):
            if abs(val) >= 1e9:
                return f"{prefix}{val/1e9:.1f}B"
            if abs(val) >= 1e6:
                return f"{prefix}{val/1e6:.1f}M"
            return f"{prefix}{val:.2f}"
        return str(val)

    # Add rows
    rows = [
        ("Company", [s['overview'].name[:15] for s in stocks]),
        ("Price", [f"${s['overview'].price:.2f}" for s in stocks]),
        ("Market Cap", [fmt(s['overview'].market_cap, "$") for s in stocks]),
        ("P/E Ratio", [fmt(s['overview'].pe_ratio) for s in stocks]),
        ("Forward P/E", [fmt(s['overview'].forward_pe) for s in stocks]),
        ("PEG Ratio", [fmt(s['overview'].peg_ratio) for s in stocks]),
        ("Beta", [fmt(s['overview'].beta) for s in stocks]),
        ("Div Yield", [fmt(s['overview'].dividend_yield, pct=True) for s in stocks]),
        ("Revenue", [fmt(s['metrics'].revenue, "$") if s['metrics'] else "N/A" for s in stocks]),
        ("Profit Margin", [fmt(s['metrics'].profit_margin, pct=True) if s['metrics'] else "N/A" for s in stocks]),
        ("ROE", [fmt(s['metrics'].return_on_equity, pct=True) if s['metrics'] else "N/A" for s in stocks]),
        ("D/E Ratio", [fmt(s['metrics'].debt_to_equity) if s['metrics'] else "N/A" for s in stocks]),
    ]

    for label, values in rows:
        table.add_row(label, *values)

    console.print()
    console.print(table)
    console.print()


@app.command()
def watch(
    tickers: str = typer.Argument(..., help="Comma-separated ticker symbols"),
):
    """
    Quick price check for multiple stocks.

    Example:
        stockdive watch AAPL,MSFT,TSLA
    """
    from rich.table import Table
    from rich import box

    ticker_list = [t.strip().upper() for t in tickers.split(",")]

    console.print()

    table = Table(box=box.SIMPLE_HEAD, title="Watchlist")
    table.add_column("Ticker", style="yellow")
    table.add_column("Price", justify="right")
    table.add_column("Market Cap", justify="right")
    table.add_column("P/E", justify="right")
    table.add_column("52W Range", justify="right")

    with create_progress() as progress:
        for ticker in ticker_list:
            task = progress.add_task(f"Fetching {ticker}...", total=None)
            overview = get_stock_overview(ticker)
            progress.remove_task(task)

            if overview:
                range_52w = f"${overview.fifty_two_week_low:.0f}-${overview.fifty_two_week_high:.0f}"
                pe = f"{overview.pe_ratio:.1f}" if overview.pe_ratio else "N/A"

                mcap = overview.market_cap
                if mcap >= 1e12:
                    mcap_str = f"${mcap/1e12:.1f}T"
                elif mcap >= 1e9:
                    mcap_str = f"${mcap/1e9:.1f}B"
                else:
                    mcap_str = f"${mcap/1e6:.1f}M"

                table.add_row(
                    ticker,
                    f"${overview.price:.2f}",
                    mcap_str,
                    pe,
                    range_52w
                )
            else:
                table.add_row(ticker, "[red]Error[/]", "-", "-", "-")

    console.print(table)
    console.print()


@app.command()
def filings(
    ticker: str = typer.Argument(..., help="Stock ticker symbol"),
    form_type: Optional[str] = typer.Option(None, "--type", "-t", help="Filter by form type (10-K, 10-Q, 8-K, 4)"),
    limit: int = typer.Option(15, "--limit", "-l", help="Number of filings to show"),
):
    """
    Show SEC filings for a stock.

    Examples:
        stockdive filings AAPL
        stockdive filings MSFT --type 10-K
        stockdive filings TSLA -t 4 -l 20
    """
    ticker = ticker.upper()
    print_header(f"{ticker} SEC Filings")

    form_types = [form_type] if form_type else None

    with create_progress() as progress:
        task = progress.add_task("Fetching SEC filings...", total=None)
        sec_filings = get_recent_filings(ticker, filing_types=form_types, limit=limit)
        progress.remove_task(task)

    display_filings(sec_filings)
    console.print()


@app.command()
def version():
    """Show version information."""
    console.print(f"StockDive v{__version__}")


def show_help():
    """Show help message."""
    console.print()
    console.print("[bold cyan]StockDive[/] - Deep Research CLI for Stocks")
    console.print()
    console.print("Usage:")
    console.print("  stockdive [bold]TICKER[/]           Quick research on a stock")
    console.print("  stockdive [bold]TICKER --full[/]    Full research with sentiment")
    console.print("  stockdive [bold]compare[/] A,B,C    Compare multiple stocks")
    console.print("  stockdive [bold]watch[/] A,B,C      Quick price watchlist")
    console.print("  stockdive [bold]filings[/] TICKER   SEC filings only")
    console.print()
    console.print("Options for single stock research:")
    console.print("  --full, -f       Include sentiment analysis")
    console.print("  --financials     Show financials only")
    console.print("  --news, -n       Show news only")
    console.print("  --sentiment, -s  Show sentiment only")
    console.print("  --holders        Show ownership only")
    console.print()
    console.print("Run 'stockdive --help' for more options.")
    console.print()


def main():
    """Main entry point with custom argument handling."""
    args = sys.argv[1:]

    if not args:
        show_help()
        return

    # Check if first arg is a subcommand
    first_arg = args[0].lower()

    if first_arg in SUBCOMMANDS or first_arg.startswith('-'):
        # Let typer handle it
        app()
    else:
        # Treat first arg as ticker, inject 'research' command
        sys.argv = [sys.argv[0], 'research'] + args
        app()


if __name__ == "__main__":
    main()
