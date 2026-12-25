"""从 yfinance 读取多家公司的信息，写入 Snowflake 的 STOCK_INFO 表。

运行（在项目文件夹）：
  python load_stock_info.py              写入当前快照（全部字段）
  python load_stock_info.py 2026-12-23   补录某个交易日（只有价格、成交量和公司基本信息）
连接信息读取自 liquibase/ 下的两个 .properties 文件，与 Liquibase 共用。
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

# 想读取哪些公司，改这里（Yahoo Finance 的股票代码）
TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"]

CONFIG_DIR = Path(__file__).resolve().parent / "liquibase"

# 表的列名 -> (yfinance 字段名, 类型)。DATE / TIMESTAMP_NTZ 字段在源数据中是 epoch 秒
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

# 补录历史时可以沿用当前值的字段（不随交易日变化的公司基本信息）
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
    """连接器不支持 JDBC 所需的 3DES 加密私钥，因此在内存中解密后再传入。"""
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
    """把 NaN / Infinity 换成 None，它们不是合法的 JSON 数值。"""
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
        raise ValueError("没有行情数据，请检查股票代码")
    return info


def read_history(ticker, day):
    """用日线数据拼出某个交易日的记录。历史上没有的字段（市值、市盈率等）不填。"""
    stock = yf.Ticker(ticker)
    current = read_snapshot(ticker)
    prices = stock.history(
        start=day - timedelta(days=14), end=day + timedelta(days=1), auto_adjust=False
    )
    prices = prices[prices["Close"].notna()]
    if prices.empty or prices.index[-1].date() != day:
        raise ValueError(f"{day} 没有日线数据（可能不是交易日）")
    row = prices.iloc[-1]
    # 日线不含收盘时刻，统一记为交易所当地 16:00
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
    """返回 (成功读取的数据, 失败的代码)。"""
    infos, failed = [], []
    for ticker in tickers:
        try:
            info = read_history(ticker, day) if day else read_snapshot(ticker)
        except Exception as error:
            print(f"[失败] {ticker}: {error}")
            failed.append(ticker)
        else:
            print(f"[读取] {ticker}: {info.get('longName')}")
            infos.append(info)
    return infos, failed


def main():
    day = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None
    if day and day >= date.today():
        sys.exit("补录日期必须早于今天")
    infos, failed = fetch(TICKERS, day)
    if infos:
        merge_sql = build_merge_sql()
        # 全部成功才提交；中途出错则一条都不写入
        with connect() as connection, connection.cursor() as cursor:
            inserted = updated = 0
            for info in infos:
                # 当天已有记录时不补录，避免覆盖或重复
                if day and has_row_for_day(cursor, info, day):
                    print(f"[跳过] {info['symbol']}: {day} 已有数据")
                    continue
                row = cursor.execute(merge_sql, (json.dumps(info, ensure_ascii=False),)).fetchone()
                inserted += row[0]
                updated += row[1]
            connection.commit()
        print(f"写入完成：新增 {inserted} 行，更新 {updated} 行")
    if failed:
        sys.exit(f"以下代码没有写入：{', '.join(failed)}")


if __name__ == "__main__":
    main()
