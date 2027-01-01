"""Load stock data from Yahoo Finance into Snowflake.

Usage:
  python main.py                    load the companies in TICKERS
  python main.py AAPL NVDA          load only these companies
  python main.py --dry-run          print the data without writing to Snowflake
"""
import argparse
import sys

from warehouse import read_config, save
from yahoo import fetch

# Companies to load, as Yahoo Finance ticker symbols
TICKERS = [
    "AAPL", "MSFT", "NVDA", "TSM",  # Technology (TSM reports its financials in TWD)
    "GOOGL", "META",  # Communication services
    "AMZN", "TSLA",  # Consumer cyclical
    "JPM", "V",  # Financial services (no EBITDA or free cash flow for JPM)
    "LLY", "JNJ",  # Healthcare
    "XOM",  # Energy
    "WMT", "KO",  # Consumer defensive
    "CAT",  # Industrials
    "NEE",  # Utilities
]


def main():
    parser = argparse.ArgumentParser(description="Load stock data from Yahoo Finance into Snowflake")
    parser.add_argument("tickers", nargs="*", help="ticker symbols (default: TICKERS in main.py)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the data without writing to Snowflake")
    args = parser.parse_args()

    config = None if args.dry_run else read_config()
    rows, failed = fetch(args.tickers or TICKERS)
    if args.dry_run:
        for row in rows:
            print()
            for name, value in row.items():
                print(f"{name:20} {value}")
    elif rows:
        inserted, updated = save(rows, config)
        print(f"Done: {inserted} rows inserted, {updated} rows updated in {config['table']}")
    if failed:
        sys.exit(f"Not loaded: {', '.join(failed)}")


if __name__ == "__main__":
    main()
