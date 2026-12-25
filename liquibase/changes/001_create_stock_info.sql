--liquibase formatted sql

--changeset lili:001-create-stock-info
--comment: 股票/公司信息快照表（yfinance Ticker.info），每只股票每个行情时间一行
CREATE TABLE IF NOT EXISTS STOCK_INFO (
    -- 标识
    SYMBOL                   VARCHAR(20)    NOT NULL COMMENT 'symbol',
    MARKET_TIME              TIMESTAMP_NTZ  NOT NULL COMMENT 'regularMarketTime，由 epoch 秒转换，UTC',

    -- 公司信息
    LONG_NAME                VARCHAR        COMMENT 'longName',
    QUOTE_TYPE               VARCHAR        COMMENT 'quoteType，如 EQUITY',
    EXCHANGE                 VARCHAR        COMMENT 'fullExchangeName',
    CURRENCY                 VARCHAR(3)     COMMENT 'currency，股价币种',
    FINANCIAL_CURRENCY       VARCHAR(3)     COMMENT 'financialCurrency，财报币种',
    SECTOR                   VARCHAR        COMMENT 'sector',
    INDUSTRY                 VARCHAR        COMMENT 'industry',
    CITY                     VARCHAR        COMMENT 'city',
    STATE                    VARCHAR        COMMENT 'state',
    COUNTRY                  VARCHAR        COMMENT 'country',
    WEBSITE                  VARCHAR        COMMENT 'website',
    FULL_TIME_EMPLOYEES      NUMBER(38, 0)  COMMENT 'fullTimeEmployees',
    BUSINESS_SUMMARY         VARCHAR        COMMENT 'longBusinessSummary',

    -- 行情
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

    -- 估值
    ENTERPRISE_VALUE         NUMBER(38, 0)  COMMENT 'enterpriseValue',
    TRAILING_PE              FLOAT          COMMENT 'trailingPE',
    FORWARD_PE               FLOAT          COMMENT 'forwardPE',
    PRICE_TO_BOOK            FLOAT          COMMENT 'priceToBook',
    TRAILING_EPS             NUMBER(18, 6)  COMMENT 'trailingEps',
    FORWARD_EPS              NUMBER(18, 6)  COMMENT 'forwardEps',
    BETA                     FLOAT          COMMENT 'beta',

    -- 股息
    DIVIDEND_RATE            NUMBER(18, 6)  COMMENT 'dividendRate，每股年股息',
    DIVIDEND_YIELD_PCT       FLOAT          COMMENT 'dividendYield，百分数：0.31 = 0.31%',
    EX_DIVIDEND_DATE         DATE           COMMENT 'exDividendDate，由 epoch 秒转换',

    -- 财务
    TOTAL_REVENUE            NUMBER(38, 0)  COMMENT 'totalRevenue',
    NET_INCOME               NUMBER(38, 0)  COMMENT 'netIncomeToCommon',
    EBITDA                   NUMBER(38, 0)  COMMENT 'ebitda',
    FREE_CASHFLOW            NUMBER(38, 0)  COMMENT 'freeCashflow',
    TOTAL_CASH               NUMBER(38, 0)  COMMENT 'totalCash',
    TOTAL_DEBT               NUMBER(38, 0)  COMMENT 'totalDebt',
    PROFIT_MARGIN            FLOAT          COMMENT 'profitMargins，小数：0.276 = 27.6%',
    RETURN_ON_EQUITY         FLOAT          COMMENT 'returnOnEquity，小数：1.42 = 142%',
    REVENUE_GROWTH           FLOAT          COMMENT 'revenueGrowth，小数：0.117 = 11.7%',
    MOST_RECENT_QUARTER      DATE           COMMENT 'mostRecentQuarter，由 epoch 秒转换',

    -- 分析师
    RECOMMENDATION_KEY       VARCHAR        COMMENT 'recommendationKey，如 buy',
    TARGET_MEAN_PRICE        NUMBER(18, 6)  COMMENT 'targetMeanPrice',
    ANALYST_COUNT            NUMBER(38, 0)  COMMENT 'numberOfAnalystOpinions',

    -- 完整原始数据（含 companyOfficers 等未单独建列的字段）
    RAW_INFO                 VARIANT        COMMENT '完整的 info JSON',
    LOADED_AT                TIMESTAMP_LTZ  DEFAULT CURRENT_TIMESTAMP() COMMENT '入库时间',

    -- 标准表中主键仅为声明，不会阻止重复数据
    CONSTRAINT PK_STOCK_INFO PRIMARY KEY (SYMBOL, MARKET_TIME)
)
COMMENT = '股票/公司信息快照（yfinance Ticker.info）';
--rollback DROP TABLE IF EXISTS STOCK_INFO;
