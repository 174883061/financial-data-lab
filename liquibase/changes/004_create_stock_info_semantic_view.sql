--liquibase formatted sql

--changeset lili:004-create-stock-info-semantic-view splitStatements:false
--comment: 供 AI agent 使用的语义层，说明 STOCK_INFO 各字段的含义
CREATE OR REPLACE SEMANTIC VIEW STOCK_INFO_SV
  TABLES (
    stocks AS STOCK_INFO
      PRIMARY KEY (SYMBOL, MARKET_TIME)
      WITH SYNONYMS = ('股票', '公司', 'companies')
      COMMENT = '股票/公司信息快照，每只股票每个行情时间一行'
  )
  FACTS (
    stocks.f_current_price AS CURRENT_PRICE COMMENT = '现价，币种见 currency',
    stocks.f_previous_close AS PREVIOUS_CLOSE COMMENT = '前收盘价',
    stocks.f_fifty_two_week_low AS FIFTY_TWO_WEEK_LOW COMMENT = '52 周最低价',
    stocks.f_fifty_two_week_high AS FIFTY_TWO_WEEK_HIGH COMMENT = '52 周最高价',
    stocks.f_volume AS VOLUME COMMENT = '成交量（股）',
    stocks.f_market_cap AS MARKET_CAP COMMENT = '市值',
    stocks.f_trailing_pe AS TRAILING_PE COMMENT = '市盈率（过去 12 个月）',
    stocks.f_forward_pe AS FORWARD_PE COMMENT = '预期市盈率',
    stocks.f_price_to_book AS PRICE_TO_BOOK COMMENT = '市净率',
    stocks.f_trailing_eps AS TRAILING_EPS COMMENT = '每股收益（过去 12 个月）',
    stocks.f_beta AS BETA COMMENT = 'Beta',
    stocks.f_dividend_yield_pct AS DIVIDEND_YIELD_PCT COMMENT = '股息率，已是百分数：0.31 表示 0.31%，不要再乘 100',
    stocks.f_total_revenue AS TOTAL_REVENUE COMMENT = '营收，币种见 financial_currency',
    stocks.f_net_income AS NET_INCOME COMMENT = '净利润',
    stocks.f_ebitda AS EBITDA COMMENT = 'EBITDA',
    stocks.f_free_cashflow AS FREE_CASHFLOW COMMENT = '自由现金流',
    stocks.f_total_cash AS TOTAL_CASH COMMENT = '现金总额',
    stocks.f_total_debt AS TOTAL_DEBT COMMENT = '负债总额',
    stocks.f_profit_margin AS PROFIT_MARGIN COMMENT = '净利率，小数：0.276 表示 27.6%',
    stocks.f_return_on_equity AS RETURN_ON_EQUITY COMMENT = 'ROE，小数：1.42 表示 142%',
    stocks.f_revenue_growth AS REVENUE_GROWTH COMMENT = '营收增长率，小数：0.117 表示 11.7%',
    stocks.f_target_mean_price AS TARGET_MEAN_PRICE COMMENT = '分析师平均目标价',
    stocks.f_employees AS FULL_TIME_EMPLOYEES COMMENT = '全职员工数'
  )
  DIMENSIONS (
    stocks.d_symbol AS SYMBOL WITH SYNONYMS = ('股票代码', 'ticker') COMMENT = '股票代码，如 AAPL、MSFT',
    stocks.d_market_time AS MARKET_TIME COMMENT = '行情时间，UTC',
    stocks.d_company_name AS LONG_NAME WITH SYNONYMS = ('公司名称') COMMENT = '公司英文全称',
    stocks.d_sector AS SECTOR COMMENT = '板块',
    stocks.d_industry AS INDUSTRY COMMENT = '行业',
    stocks.d_country AS COUNTRY COMMENT = '国家',
    stocks.d_currency AS CURRENCY COMMENT = '股价币种',
    stocks.d_financial_currency AS FINANCIAL_CURRENCY COMMENT = '财报币种',
    stocks.d_ex_dividend_date AS EX_DIVIDEND_DATE COMMENT = '除息日',
    stocks.d_recommendation AS RECOMMENDATION_KEY COMMENT = '分析师评级，如 buy、strong_buy'
  )
  METRICS (
    stocks.stock_count AS COUNT(DISTINCT SYMBOL) COMMENT = '股票数量'
  )
  COMMENT = '股票信息语义视图'
  AI_SQL_GENERATION '同一只股票可能有多个行情时间的快照。除非用户询问历史，否则每只股票只取 market_time 最新的一行。不要跨快照求和。'
--rollback DROP SEMANTIC VIEW IF EXISTS STOCK_INFO_SV;
