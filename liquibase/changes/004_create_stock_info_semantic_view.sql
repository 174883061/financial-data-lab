--liquibase formatted sql

--changeset lili:004-create-stock-info-semantic-view splitStatements:false runOnChange:true
--comment: Semantic layer that describes STOCK_INFO to the AI agent
CREATE OR REPLACE SEMANTIC VIEW STOCK_INFO_SV
  TABLES (
    stocks AS STOCK_INFO
      PRIMARY KEY (SYMBOL, MARKET_TIME)
      WITH SYNONYMS = ('companies', 'equities')
      COMMENT = 'Stock/company snapshots, one row per symbol and market time'
  )
  FACTS (
    stocks.f_current_price AS CURRENT_PRICE COMMENT = 'Current price in the currency given by currency; closing price for backfilled dates',
    stocks.f_previous_close AS PREVIOUS_CLOSE COMMENT = 'Previous close',
    stocks.f_fifty_two_week_low AS FIFTY_TWO_WEEK_LOW COMMENT = '52-week low',
    stocks.f_fifty_two_week_high AS FIFTY_TWO_WEEK_HIGH COMMENT = '52-week high',
    stocks.f_volume AS VOLUME COMMENT = 'Volume in shares',
    stocks.f_market_cap AS MARKET_CAP COMMENT = 'Market capitalization',
    stocks.f_trailing_pe AS TRAILING_PE COMMENT = 'Trailing 12-month P/E ratio',
    stocks.f_forward_pe AS FORWARD_PE COMMENT = 'Forward P/E ratio',
    stocks.f_price_to_book AS PRICE_TO_BOOK COMMENT = 'Price-to-book ratio',
    stocks.f_trailing_eps AS TRAILING_EPS COMMENT = 'Trailing 12-month earnings per share',
    stocks.f_beta AS BETA COMMENT = 'Beta',
    stocks.f_dividend_yield_pct AS DIVIDEND_YIELD_PCT COMMENT = 'Dividend yield, already a percentage: 0.31 means 0.31%, do not multiply by 100',
    stocks.f_total_revenue AS TOTAL_REVENUE COMMENT = 'Revenue in the currency given by financial_currency',
    stocks.f_net_income AS NET_INCOME COMMENT = 'Net income',
    stocks.f_ebitda AS EBITDA COMMENT = 'EBITDA',
    stocks.f_free_cashflow AS FREE_CASHFLOW COMMENT = 'Free cash flow',
    stocks.f_total_cash AS TOTAL_CASH COMMENT = 'Total cash',
    stocks.f_total_debt AS TOTAL_DEBT COMMENT = 'Total debt',
    stocks.f_profit_margin AS PROFIT_MARGIN COMMENT = 'Net profit margin as a fraction: 0.276 means 27.6%',
    stocks.f_return_on_equity AS RETURN_ON_EQUITY COMMENT = 'Return on equity as a fraction: 1.42 means 142%',
    stocks.f_revenue_growth AS REVENUE_GROWTH COMMENT = 'Revenue growth as a fraction: 0.117 means 11.7%',
    stocks.f_target_mean_price AS TARGET_MEAN_PRICE COMMENT = 'Mean analyst target price',
    stocks.f_employees AS FULL_TIME_EMPLOYEES COMMENT = 'Full-time employees'
  )
  DIMENSIONS (
    stocks.d_symbol AS SYMBOL WITH SYNONYMS = ('ticker') COMMENT = 'Ticker symbol, e.g. AAPL, MSFT',
    stocks.d_market_time AS MARKET_TIME COMMENT = 'Market time in UTC',
    stocks.d_company_name AS LONG_NAME WITH SYNONYMS = ('company name') COMMENT = 'Full company name',
    stocks.d_sector AS SECTOR COMMENT = 'Sector',
    stocks.d_industry AS INDUSTRY COMMENT = 'Industry',
    stocks.d_country AS COUNTRY COMMENT = 'Country',
    stocks.d_currency AS CURRENCY COMMENT = 'Currency of the share price',
    stocks.d_financial_currency AS FINANCIAL_CURRENCY COMMENT = 'Currency of the financial statements',
    stocks.d_ex_dividend_date AS EX_DIVIDEND_DATE COMMENT = 'Ex-dividend date',
    stocks.d_recommendation AS RECOMMENDATION_KEY COMMENT = 'Analyst rating, e.g. buy, strong_buy'
  )
  METRICS (
    stocks.stock_count AS COUNT(DISTINCT SYMBOL) COMMENT = 'Number of stocks'
  )
  COMMENT = 'Semantic view of stock information'
  AI_SQL_GENERATION 'A stock can have snapshots for several market times. Unless the user asks about history, use only the row with the latest market_time for each stock. Never sum values across snapshots.'
--rollback DROP SEMANTIC VIEW IF EXISTS STOCK_INFO_SV;
