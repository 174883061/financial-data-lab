--liquibase formatted sql

--changeset lili:001-create-stock-info
--validCheckSum: ANY
--comment: Stock/company snapshots (yfinance Ticker.info), one row per symbol and market time
CREATE TABLE IF NOT EXISTS STOCK_INFO (
    -- Identity
    SYMBOL                   VARCHAR(20)    NOT NULL COMMENT 'symbol',
    MARKET_TIME              TIMESTAMP_NTZ  NOT NULL COMMENT 'regularMarketTime, converted from epoch seconds, UTC',

    -- Company
    LONG_NAME                VARCHAR        COMMENT 'longName',
    QUOTE_TYPE               VARCHAR        COMMENT 'quoteType, e.g. EQUITY',
    EXCHANGE                 VARCHAR        COMMENT 'fullExchangeName',
    CURRENCY                 VARCHAR(3)     COMMENT 'currency of the share price',
    FINANCIAL_CURRENCY       VARCHAR(3)     COMMENT 'financialCurrency, currency of the financial statements',
    SECTOR                   VARCHAR        COMMENT 'sector',
    INDUSTRY                 VARCHAR        COMMENT 'industry',
    CITY                     VARCHAR        COMMENT 'city',
    STATE                    VARCHAR        COMMENT 'state',
    COUNTRY                  VARCHAR        COMMENT 'country',
    WEBSITE                  VARCHAR        COMMENT 'website',
    FULL_TIME_EMPLOYEES      NUMBER(38, 0)  COMMENT 'fullTimeEmployees',
    BUSINESS_SUMMARY         VARCHAR        COMMENT 'longBusinessSummary',

    -- Market data
    CURRENT_PRICE            NUMBER(18, 6)  COMMENT 'currentPrice',
    PREVIOUS_CLOSE           NUMBER(18, 6)  COMMENT 'previousClose',
    OPEN_PRICE               NUMBER(18, 6)  COMMENT 'open',
    DAY_LOW                  NUMBER(18, 6)  COMMENT 'dayLow',
    DAY_HIGH                 NUMBER(18, 6)  COMMENT 'dayHigh',
    VOLUME                   NUMBER(38, 0)  COMMENT 'volume',
    AVERAGE_VOLUME           NUMBER(38, 0)  COMMENT 'averageVolume',
    FIFTY_TWO_WEEK_LOW       NUMBER(18, 6)  COMMENT 'fiftyTwoWeekLow',
    FIFTY_TWO_WEEK_HIGH      NUMBER(18, 6)  COMMENT 'fiftyTwoWeekHigh',
    MARKET_CAP               NUMBER(38, 0)  COMMENT 'marketCap',
    SHARES_OUTSTANDING       NUMBER(38, 0)  COMMENT 'sharesOutstanding',

    -- Valuation
    ENTERPRISE_VALUE         NUMBER(38, 0)  COMMENT 'enterpriseValue',
    TRAILING_PE              FLOAT          COMMENT 'trailingPE',
    FORWARD_PE               FLOAT          COMMENT 'forwardPE',
    PRICE_TO_BOOK            FLOAT          COMMENT 'priceToBook',
    TRAILING_EPS             NUMBER(18, 6)  COMMENT 'trailingEps',
    FORWARD_EPS              NUMBER(18, 6)  COMMENT 'forwardEps',
    BETA                     FLOAT          COMMENT 'beta',

    -- Dividends
    DIVIDEND_RATE            NUMBER(18, 6)  COMMENT 'dividendRate, annual dividend per share',
    DIVIDEND_YIELD_PCT       FLOAT          COMMENT 'dividendYield, already a percentage: 0.31 = 0.31%',
    EX_DIVIDEND_DATE         DATE           COMMENT 'exDividendDate, converted from epoch seconds',

    -- Financials
    TOTAL_REVENUE            NUMBER(38, 0)  COMMENT 'totalRevenue',
    NET_INCOME               NUMBER(38, 0)  COMMENT 'netIncomeToCommon',
    EBITDA                   NUMBER(38, 0)  COMMENT 'ebitda',
    FREE_CASHFLOW            NUMBER(38, 0)  COMMENT 'freeCashflow',
    TOTAL_CASH               NUMBER(38, 0)  COMMENT 'totalCash',
    TOTAL_DEBT               NUMBER(38, 0)  COMMENT 'totalDebt',
    PROFIT_MARGIN            FLOAT          COMMENT 'profitMargins, fraction: 0.276 = 27.6%',
    RETURN_ON_EQUITY         FLOAT          COMMENT 'returnOnEquity, fraction: 1.42 = 142%',
    REVENUE_GROWTH           FLOAT          COMMENT 'revenueGrowth, fraction: 0.117 = 11.7%',
    MOST_RECENT_QUARTER      DATE           COMMENT 'mostRecentQuarter, converted from epoch seconds',

    -- Analysts
    RECOMMENDATION_KEY       VARCHAR        COMMENT 'recommendationKey, e.g. buy',
    TARGET_MEAN_PRICE        NUMBER(18, 6)  COMMENT 'targetMeanPrice',
    ANALYST_COUNT            NUMBER(38, 0)  COMMENT 'numberOfAnalystOpinions',

    -- Full source data, including fields without their own column such as companyOfficers
    RAW_INFO                 VARIANT        COMMENT 'Full info JSON',
    LOADED_AT                TIMESTAMP_LTZ  DEFAULT CURRENT_TIMESTAMP() COMMENT 'Load time',

    -- Primary keys are not enforced on standard tables; loads must deduplicate
    CONSTRAINT PK_STOCK_INFO PRIMARY KEY (SYMBOL, MARKET_TIME)
)
COMMENT = 'Stock/company snapshots (yfinance Ticker.info)';
--rollback DROP TABLE IF EXISTS STOCK_INFO;
