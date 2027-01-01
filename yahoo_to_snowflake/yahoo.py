"""Read stock data from Yahoo Finance."""
import math
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import yfinance as yf

from columns import COLUMNS


def convert(value, sql_type):
    """Convert a Yahoo Finance value to one that Snowflake accepts."""
    if value is None or value == "":
        return None
    if sql_type == "VARCHAR":
        return str(value)
    if sql_type in ("TIMESTAMP_NTZ", "DATE"):  # epoch seconds in the source
        moment = datetime.fromtimestamp(int(value), timezone.utc)
        return moment.strftime("%Y-%m-%d" if sql_type == "DATE" else "%Y-%m-%d %H:%M:%S")
    # Yahoo sometimes returns NaN or the text "Infinity", for example for a P/E ratio
    if not math.isfinite(float(value)):
        return None
    return value


def trade_date(info):
    """Return the date of the market time where the exchange is, for example New York."""
    exchange_zone = ZoneInfo(info["exchangeTimezoneName"])
    return datetime.fromtimestamp(info["regularMarketTime"], exchange_zone).date().isoformat()


def to_row(info):
    """Turn a Yahoo Finance record into a table row."""
    if not info.get("symbol") or not info.get("regularMarketTime"):
        raise ValueError("no market data, check the ticker symbol")
    row = {column: convert(info.get(field), sql_type)
           for column, (field, sql_type) in COLUMNS.items()}
    row["TRADE_DATE"] = trade_date(info)
    return row


def fetch(tickers):
    """Return (rows, failed tickers). One bad ticker does not stop the others."""
    rows, failed = [], []
    for ticker in tickers:
        try:
            row = to_row(yf.Ticker(ticker).info)
        except Exception as error:
            print(f"[failed] {ticker}: {error}")
            failed.append(ticker)
        else:
            print(f"[fetched] {ticker}: {row['COMPANY_NAME']}")
            rows.append(row)
    return rows, failed
