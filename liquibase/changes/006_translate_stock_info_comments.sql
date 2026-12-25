--liquibase formatted sql

--changeset lili:006-translate-stock-info-comments
--comment: Set English comments on tables created before 001 was translated
ALTER TABLE STOCK_INFO ALTER (
    MARKET_TIME COMMENT 'regularMarketTime, converted from epoch seconds, UTC',
    QUOTE_TYPE COMMENT 'quoteType, e.g. EQUITY',
    CURRENCY COMMENT 'currency of the share price',
    FINANCIAL_CURRENCY COMMENT 'financialCurrency, currency of the financial statements',
    DIVIDEND_RATE COMMENT 'dividendRate, annual dividend per share',
    DIVIDEND_YIELD_PCT COMMENT 'dividendYield, already a percentage: 0.31 = 0.31%',
    EX_DIVIDEND_DATE COMMENT 'exDividendDate, converted from epoch seconds',
    PROFIT_MARGIN COMMENT 'profitMargins, fraction: 0.276 = 27.6%',
    RETURN_ON_EQUITY COMMENT 'returnOnEquity, fraction: 1.42 = 142%',
    REVENUE_GROWTH COMMENT 'revenueGrowth, fraction: 0.117 = 11.7%',
    MOST_RECENT_QUARTER COMMENT 'mostRecentQuarter, converted from epoch seconds',
    RECOMMENDATION_KEY COMMENT 'recommendationKey, e.g. buy',
    RAW_INFO COMMENT 'Full info JSON',
    LOADED_AT COMMENT 'Load time'
);
COMMENT ON TABLE STOCK_INFO IS 'Stock/company snapshots (yfinance Ticker.info)';
--rollback SELECT 1;
