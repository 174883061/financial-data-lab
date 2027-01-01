"""Table columns: name -> (Yahoo Finance field, Snowflake type).

The table definition, the data conversion and the MERGE statement are all built from this list.
"""

COLUMNS = {
    # Identity
    "SYMBOL": ("symbol", "VARCHAR"),
    "TRADE_DATE": (None, "DATE"),  # not a Yahoo field: yahoo.py takes it from the market time
    "MARKET_TIME": ("regularMarketTime", "TIMESTAMP_NTZ"),  # UTC
    # Company
    "COMPANY_NAME": ("longName", "VARCHAR"),
    "EXCHANGE": ("fullExchangeName", "VARCHAR"),
    "SECTOR": ("sector", "VARCHAR"),
    "INDUSTRY": ("industry", "VARCHAR"),
    "COUNTRY": ("country", "VARCHAR"),
    "PRICE_CURRENCY": ("currency", "VARCHAR"),
    "FINANCIAL_CURRENCY": ("financialCurrency", "VARCHAR"),
    # Market data
    "PRICE": ("regularMarketPrice", "NUMBER(18, 6)"),
    "PREVIOUS_CLOSE": ("regularMarketPreviousClose", "NUMBER(18, 6)"),
    "OPEN_PRICE": ("regularMarketOpen", "NUMBER(18, 6)"),
    "DAY_LOW": ("regularMarketDayLow", "NUMBER(18, 6)"),
    "DAY_HIGH": ("regularMarketDayHigh", "NUMBER(18, 6)"),
    "VOLUME": ("regularMarketVolume", "NUMBER(38, 0)"),
    "MARKET_CAP": ("marketCap", "NUMBER(38, 0)"),
    # Valuation
    "TRAILING_PE": ("trailingPE", "FLOAT"),
    "FORWARD_PE": ("forwardPE", "FLOAT"),
    "PRICE_TO_BOOK": ("priceToBook", "FLOAT"),
    "TRAILING_EPS": ("trailingEps", "NUMBER(18, 6)"),
    "DIVIDEND_YIELD_PCT": ("dividendYield", "FLOAT"),  # already a percentage: 0.31 = 0.31%
    # Financials
    "TOTAL_REVENUE": ("totalRevenue", "NUMBER(38, 0)"),
    "NET_INCOME": ("netIncomeToCommon", "NUMBER(38, 0)"),
    "EBITDA": ("ebitda", "NUMBER(38, 0)"),
    "FREE_CASHFLOW": ("freeCashflow", "NUMBER(38, 0)"),
    "TOTAL_CASH": ("totalCash", "NUMBER(38, 0)"),
    "TOTAL_DEBT": ("totalDebt", "NUMBER(38, 0)"),
    # Fractions: 0.276 = 27.6%
    "PROFIT_MARGIN": ("profitMargins", "FLOAT"),
    "RETURN_ON_EQUITY": ("returnOnEquity", "FLOAT"),
    "REVENUE_GROWTH": ("revenueGrowth", "FLOAT"),
    "MOST_RECENT_QUARTER": ("mostRecentQuarter", "DATE"),
}

# One row per stock and trading day. MARKET_TIME is not part of the key because Yahoo can
# still change it after the market closes, which would add a second row for the same day
KEY_COLUMNS = ("SYMBOL", "TRADE_DATE")
