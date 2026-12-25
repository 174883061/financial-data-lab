--liquibase formatted sql

--changeset lili:005-create-stock-agent splitStatements:false
--comment: 用自然语言查询 STOCK_INFO 的 Cortex Agent
CREATE OR REPLACE AGENT STOCK_AGENT
  COMMENT = '用自然语言查询股票信息'
  PROFILE = '{"display_name": "股票助手", "color": "blue"}'
  FROM SPECIFICATION
  $$
  models:
    orchestration: auto
  instructions:
    response: "用用户提问的语言简洁回答。说明数据的行情时间和币种。只依据查询到的数据回答，没有的数据就直说，不提供投资建议。"
    orchestration: "所有关于股票价格、估值、财务或公司信息的问题，都使用 StockAnalyst 工具查询。"
    sample_questions:
      - question: "苹果和微软谁的市值更高？"
      - question: "比较两家公司的市盈率和净利率"
      - question: "现价离分析师平均目标价还有多少空间？"
  tools:
    - tool_spec:
        type: "cortex_analyst_text_to_sql"
        name: "StockAnalyst"
        description: "查询股票的价格、市值、估值、股息、财务指标和分析师评级"
  tool_resources:
    StockAnalyst:
      semantic_view: "FINANCIAL_DATA_LAB.RAW.STOCK_INFO_SV"
      execution_environment:
        type: "warehouse"
        warehouse: "COMPUTE_WH"
  $$
--rollback DROP AGENT IF EXISTS STOCK_AGENT;
