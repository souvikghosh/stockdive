# StockDive

Deep research CLI tool for stock analysis. Get comprehensive stock data including financials, SEC filings, news, analyst recommendations, and social sentiment - all from the command line.

## Installation

```bash
cd ~/stockdive
python3 -m venv venv
source venv/bin/activate
pip install -e .
```

## Usage

### Quick Research
```bash
stockdive AAPL           # Basic overview, financials, SEC filings, news
stockdive AAPL --full    # Full research including sentiment analysis
```

### Specific Data
```bash
stockdive AAPL --financials   # Financials only
stockdive AAPL --news         # News only
stockdive AAPL --sentiment    # Social sentiment only
stockdive AAPL --holders      # Ownership info only
```

### Compare Stocks
```bash
stockdive compare AAPL,MSFT,GOOGL    # Side-by-side comparison
```

### Watchlist
```bash
stockdive watch TSLA,NVDA,AMD        # Quick price check
```

### SEC Filings
```bash
stockdive filings AAPL               # All recent filings
stockdive filings AAPL --type 10-K   # Filter by form type
stockdive filings AAPL -t 4 -l 20    # Insider transactions
```

## Data Sources (All Free)

- **Stock Data**: Yahoo Finance (via yfinance)
- **SEC Filings**: SEC EDGAR API
- **News**: Yahoo Finance, Google News RSS, Finviz
- **Sentiment**: Reddit (rate-limited without API key)

## Features

- Stock overview (price, market cap, P/E, beta, etc.)
- Financial metrics (revenue, margins, cash flow, debt ratios)
- Analyst consensus and recent upgrades/downgrades
- Institutional ownership breakdown
- SEC filings (10-K, 10-Q, 8-K, Form 4, etc.)
- News aggregation from multiple sources
- Social sentiment analysis (Reddit)
- Side-by-side stock comparison
- Beautiful terminal output with rich formatting

## Alias (Optional)

Add to your `.bashrc` or `.zshrc`:
```bash
alias sd='~/stockdive/venv/bin/stockdive'
```

Then use: `sd AAPL --full`

## License

MIT
