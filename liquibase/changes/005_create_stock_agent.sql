--liquibase formatted sql

--changeset lili:005-create-stock-agent splitStatements:false runOnChange:true
--comment: Cortex Agent that answers natural language questions about STOCK_INFO
CREATE OR REPLACE AGENT STOCK_AGENT
  COMMENT = 'Answers natural language questions about stocks'
  PROFILE = '{"display_name": "Stock Assistant", "color": "blue"}'
  FROM SPECIFICATION
  $$
  models:
    orchestration: auto
  instructions:
    response: "Answer concisely in the language of the user's question. State the market time and currency of the data. Use only the queried data, say so when data is missing, and do not give investment advice."
    orchestration: "Use the StockAnalyst tool for every question about stock prices, valuation, financials or company information."
    sample_questions:
      - question: "Which has the higher market cap, Apple or Microsoft?"
      - question: "Compare the P/E ratio and profit margin of Apple and Microsoft"
      - question: "How far is each stock from its mean analyst target price?"
  tools:
    - tool_spec:
        type: "cortex_analyst_text_to_sql"
        name: "StockAnalyst"
        description: "Queries stock prices, market cap, valuation, dividends, financials and analyst ratings"
  tool_resources:
    StockAnalyst:
      semantic_view: "FINANCIAL_DATA_LAB.RAW.STOCK_INFO_SV"
      execution_environment:
        type: "warehouse"
        warehouse: "COMPUTE_WH"
  $$
--rollback DROP AGENT IF EXISTS STOCK_AGENT;
