"""Load company data from yfinance into the Snowflake STOCK_INFO table.

Usage (from the project folder):
  python load_stock_info.py              load the current snapshot (all fields)
  python load_stock_info.py 2026-12-23   backfill one trading day (prices, volume and basic company data only)

Connection settings come from the two .properties files in liquibase/, shared with Liquibase.
"""
import json
import math
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import ZoneInfo

import snowflake.connector
import yfinance as yf
from cryptography.hazmat.primitives import serialization

# Companies to load, as Yahoo Finance ticker symbols
TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"]

CONFIG_DIR = Path(__file__).resolve().parent / "liquibase"

# Table column -> (yfinance field, type). DATE and TIMESTAMP_NTZ fields are epoch seconds in the source
COLUMNS = {
    "SYMBOL": ("symbol", "VARCHAR"),
    "MARKET_TIME": ("regularMarketTime", "TIMESTAMP_NTZ"),
    "LONG_NAME": ("longName", "VARCHAR"),
    "QUOTE_TYPE": ("quoteType", "VARCHAR"),
    "EXCHANGE": ("fullExchangeName", "VARCHAR"),
    "CURRENCY": ("currency", "VARCHAR"),
    "FINANCIAL_CURRENCY": ("financialCurrency", "VARCHAR"),
    "SECTOR": ("sector", "VARCHAR"),
    "INDUSTRY": ("industry", "VARCHAR"),
    "CITY": ("city", "VARCHAR"),
    "STATE": ("state", "VARCHAR"),
    "COUNTRY": ("country", "VARCHAR"),
    "WEBSITE": ("website", "VARCHAR"),
    "FULL_TIME_EMPLOYEES": ("fullTimeEmployees", "NUMBER(38, 0)"),
    "BUSINESS_SUMMARY": ("longBusinessSummary", "VARCHAR"),
    "CURRENT_PRICE": ("currentPrice", "NUMBER(18, 6)"),
    "PREVIOUS_CLOSE": ("previousClose", "NUMBER(18, 6)"),
    "OPEN_PRICE": ("open", "NUMBER(18, 6)"),
    "DAY_LOW": ("dayLow", "NUMBER(18, 6)"),
    "DAY_HIGH": ("dayHigh", "NUMBER(18, 6)"),
    "VOLUME": ("volume", "NUMBER(38, 0)"),
    "AVERAGE_VOLUME": ("averageVolume", "NUMBER(38, 0)"),
    "FIFTY_TWO_WEEK_LOW": ("fiftyTwoWeekLow", "NUMBER(18, 6)"),
    "FIFTY_TWO_WEEK_HIGH": ("fiftyTwoWeekHigh", "NUMBER(18, 6)"),
    "MARKET_CAP": ("marketCap", "NUMBER(38, 0)"),
    "SHARES_OUTSTANDING": ("sharesOutstanding", "NUMBER(38, 0)"),
    "ENTERPRISE_VALUE": ("enterpriseValue", "NUMBER(38, 0)"),
    "TRAILING_PE": ("trailingPE", "FLOAT"),
    "FORWARD_PE": ("forwardPE", "FLOAT"),
    "PRICE_TO_BOOK": ("priceToBook", "FLOAT"),
    "TRAILING_EPS": ("trailingEps", "NUMBER(18, 6)"),
    "FORWARD_EPS": ("forwardEps", "NUMBER(18, 6)"),
    "BETA": ("beta", "FLOAT"),
    "DIVIDEND_RATE": ("dividendRate", "NUMBER(18, 6)"),
    "DIVIDEND_YIELD_PCT": ("dividendYield", "FLOAT"),
    "EX_DIVIDEND_DATE": ("exDividendDate", "DATE"),
    "TOTAL_REVENUE": ("totalRevenue", "NUMBER(38, 0)"),
    "NET_INCOME": ("netIncomeToCommon", "NUMBER(38, 0)"),
    "EBITDA": ("ebitda", "NUMBER(38, 0)"),
    "FREE_CASHFLOW": ("freeCashflow", "NUMBER(38, 0)"),
    "TOTAL_CASH": ("totalCash", "NUMBER(38, 0)"),
    "TOTAL_DEBT": ("totalDebt", "NUMBER(38, 0)"),
    "PROFIT_MARGIN": ("profitMargins", "FLOAT"),
    "RETURN_ON_EQUITY": ("returnOnEquity", "FLOAT"),
    "REVENUE_GROWTH": ("revenueGrowth", "FLOAT"),
    "MOST_RECENT_QUARTER": ("mostRecentQuarter", "DATE"),
    "RECOMMENDATION_KEY": ("recommendationKey", "VARCHAR"),
    "TARGET_MEAN_PRICE": ("targetMeanPrice", "NUMBER(18, 6)"),
    "ANALYST_COUNT": ("numberOfAnalystOpinions", "NUMBER(38, 0)"),
}
KEY_COLUMNS = ("SYMBOL", "MARKET_TIME")

# Basic company fields whose current values can be reused when backfilling
STATIC_FIELDS = (
    "symbol", "longName", "quoteType", "fullExchangeName", "currency", "financialCurrency",
    "sector", "industry", "city", "state", "country", "website", "exchangeTimezoneName",
)


def read_properties(path):
    props = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            key, _, value = line.partition("=")
            props[key.strip()] = value.strip()
    return props


def load_private_key(path, password):
    """Decrypt the key in memory: the connector cannot read the 3DES encryption that JDBC needs."""
    key = serialization.load_pem_private_key(Path(path).read_bytes(), password.encode())
    return key.private_bytes(
        serialization.Encoding.DER,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def connect():
    main = read_properties(CONFIG_DIR / "liquibase.properties")
    driver = read_properties(CONFIG_DIR / "snowflake-driver.properties")
    url = urlsplit(main["url"].removeprefix("jdbc:"))
    params = dict(parse_qsl(url.query))
    return snowflake.connector.connect(
        account=url.netloc.split(".snowflakecomputing.com")[0],
        user=main["username"],
        authenticator="SNOWFLAKE_JWT",
        private_key=load_private_key(
            driver["private_key_file"], driver["private_key_file_pwd"]
        ),
        database=params["db"],
        schema=params["schema"],
        warehouse=params["warehouse"],
        role=params["role"],
        autocommit=False,
        enable_server_session_keep_alive_auto_detection=False,
    )


def clean(value):
    """Replace NaN and Infinity with None, since they are not valid JSON numbers."""
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value in ("Infinity", "-Infinity", "NaN"):
        return None
    return value


def build_merge_sql():
    def expression(key, sql_type):
        if sql_type == "TIMESTAMP_NTZ":
            return f'TO_TIMESTAMP_NTZ(v:"{key}"::NUMBER)'
        if sql_type == "DATE":
            return f'TO_TIMESTAMP_NTZ(v:"{key}"::NUMBER)::DATE'
        return f'v:"{key}"::{sql_type}'

    selects = [f"{expression(*spec)} AS {col}" for col, spec in COLUMNS.items()]
    names = [*COLUMNS, "RAW_INFO"]
    updates = [f"{c} = s.{c}" for c in names if c not in KEY_COLUMNS]
    return f"""
        MERGE INTO STOCK_INFO t
        USING (SELECT {", ".join(selects)}, v AS RAW_INFO
               FROM (SELECT PARSE_JSON(%s) AS v)) s
        ON t.SYMBOL = s.SYMBOL AND t.MARKET_TIME = s.MARKET_TIME
        WHEN MATCHED THEN UPDATE SET {", ".join(updates)}, LOADED_AT = CURRENT_TIMESTAMP()
        WHEN NOT MATCHED THEN INSERT ({", ".join(names)})
        VALUES ({", ".join("s." + c for c in names)})
    """


def read_snapshot(ticker):
    info = clean(yf.Ticker(ticker).info)
    if not info.get("symbol") or not info.get("regularMarketTime"):
        raise ValueError("no market data, check the ticker symbol")
    return info


def read_history(ticker, day):
    """Build a record for one trading day from daily prices.

    Fields without history (market cap, P/E and so on) are left out.
    """
    stock = yf.Ticker(ticker)
    current = read_snapshot(ticker)
    prices = stock.history(
        start=day - timedelta(days=14), end=day + timedelta(days=1), auto_adjust=False
    )
    prices = prices[prices["Close"].notna()]
    if prices.empty or prices.index[-1].date() != day:
        raise ValueError(f"no daily prices for {day} (possibly not a trading day)")
    row = prices.iloc[-1]
    # Daily prices carry no closing time, so use 16:00 exchange time
    closed_at = datetime.combine(day, time(16), ZoneInfo(current["exchangeTimezoneName"]))
    info = {key: current.get(key) for key in STATIC_FIELDS}
    info.update(
        source="yfinance history",
        regularMarketTime=int(closed_at.timestamp()),
        open=round(float(row["Open"]), 6),
        dayHigh=round(float(row["High"]), 6),
        dayLow=round(float(row["Low"]), 6),
        currentPrice=round(float(row["Close"]), 6),
        volume=int(row["Volume"]),
    )
    if len(prices) > 1:
        info["previousClose"] = round(float(prices["Close"].iloc[-2]), 6)
    return info


def has_row_for_day(cursor, info, day):
    return cursor.execute(
        """SELECT COUNT(*) FROM STOCK_INFO
           WHERE SYMBOL = %s AND CONVERT_TIMEZONE('UTC', %s, MARKET_TIME)::DATE = %s""",
        (info["symbol"], info["exchangeTimezoneName"], day.isoformat()),
    ).fetchone()[0] > 0


def fetch(tickers, day=None):
    """Return (fetched records, failed tickers)."""
    infos, failed = [], []
    for ticker in tickers:
        try:
            info = read_history(ticker, day) if day else read_snapshot(ticker)
        except Exception as error:
            print(f"[failed] {ticker}: {error}")
            failed.append(ticker)
        else:
            print(f"[fetched] {ticker}: {info.get('longName')}")
            infos.append(info)
    return infos, failed


def main():
    day = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None
    if day and day >= date.today():
        sys.exit("The backfill date must be before today")
    infos, failed = fetch(TICKERS, day)
    if infos:
        merge_sql = build_merge_sql()
        # Commit only if every row succeeds; on error nothing is written
        with connect() as connection, connection.cursor() as cursor:
            inserted = updated = 0
            for info in infos:
                # Skip days that already have a row, to avoid duplicates
                if day and has_row_for_day(cursor, info, day):
                    print(f"[skipped] {info['symbol']}: already has data for {day}")
                    continue
                row = cursor.execute(merge_sql, (json.dumps(info, ensure_ascii=False),)).fetchone()
                inserted += row[0]
                updated += row[1]
            connection.commit()
        print(f"Done: {inserted} rows inserted, {updated} rows updated")
    if failed:
        sys.exit(f"Not loaded: {', '.join(failed)}")


if __name__ == "__main__":
    main()
