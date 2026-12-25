# Financial Data Lab

从 Yahoo Finance 获取股票数据，存入 Snowflake，并用 Cortex Agent 以自然语言查询。

```mermaid
flowchart LR
    A[Yahoo Finance] -->|yfinance| B[load_stock_info.py]
    B -->|MERGE| C[(STOCK_INFO)]
    C --> D[语义视图 STOCK_INFO_SV]
    D --> E[Cortex Agent STOCK_AGENT]
    L[Liquibase] -.部署.-> C
    L -.部署.-> D
    L -.部署.-> E
```

- **采集**：Python 读取多家公司的行情、估值、财务和分析师数据
- **存储**：每只股票每个行情时间一行，重复运行不会产生重复数据
- **部署**：表、语义视图和 agent 都由 Liquibase 管理版本
- **查询**：可以写 SQL，也可以用中文或英文向 agent 提问

## 项目结构

| 路径 | 作用 |
|---|---|
| `load_stock_info.py` | 取数据并写入 Snowflake |
| `run_daily.cmd` | 供 Windows 任务计划程序调用，带日志 |
| `liquibase/changelog.yaml` | 数据库变更的执行顺序 |
| `liquibase/changes/` | 各个数据库变更 |
| `liquibase/*.properties.example` | 连接配置模板 |
| `AAPL_info.txt` | 最初的样例数据（AAPL、MSFT） |

## 环境要求

- Python 3.11+
- JDK 17 和 Maven（Liquibase 通过 Maven 插件运行，无需单独安装）
- Snowflake 账号，且支持 Cortex Agents
- OpenSSL（Git Bash 自带）

## 首次设置

**1. 安装 Python 依赖**

```powershell
pip install -r requirements.txt
```

**2. 生成密钥**（在 Git Bash 中运行）

```bash
mkdir -p ~/.snowflake
openssl genrsa 2048 | openssl pkcs8 -topk8 -v1 PBE-SHA1-3DES -out ~/.snowflake/rsa_key.p8
openssl rsa -in ~/.snowflake/rsa_key.p8 -pubout | grep -v "PUBLIC KEY" | tr -d '\r\n'
```

使用 3DES 是因为测试时 snowflake-jdbc 4.4.2 无法读取 AES 加密的私钥。3DES 较弱，请使用强密码并妥善保管私钥。

**3. 在 Snowflake 中登记公钥，并创建数据库和 schema**

```sql
ALTER USER "<用户名>" SET RSA_PUBLIC_KEY = '<上一步输出的公钥>';
CREATE DATABASE IF NOT EXISTS FINANCIAL_DATA_LAB;
CREATE SCHEMA IF NOT EXISTS FINANCIAL_DATA_LAB.RAW;
```

**4. 填写连接配置**

```powershell
copy liquibase\liquibase.properties.example liquibase\liquibase.properties
copy liquibase\snowflake-driver.properties.example liquibase\snowflake-driver.properties
```

只在复制出来的两个文件里填写真实信息，它们已被 git 忽略。**不要修改 `.example` 文件。** `username` 填 `SHOW USERS` 结果中的 `login_name`。

agent 的定义里写死了 `FINANCIAL_DATA_LAB.RAW` 和 `COMPUTE_WH`。使用其他名称时，请在首次部署前修改 `005_create_stock_agent.sql`。

**5. 部署数据库对象**

```powershell
mvn liquibase:status    # 查看待部署的变更
mvn liquibase:update    # 部署
```

## 使用

### 写入数据

```powershell
python load_stock_info.py               # 当前快照，全部字段
python load_stock_info.py 2026-12-23    # 补录某个交易日
```

要读取哪些公司，修改 `load_stock_info.py` 开头的 `TICKERS`。

### 每天自动运行

在项目文件夹的 PowerShell 中注册任务，周一到周五 18:00（电脑本地时间）运行：

```powershell
$action = New-ScheduledTaskAction -Execute "$PWD\run_daily.cmd"
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 6:00PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "LoadStockInfo" -Action $action -Trigger $trigger -Settings $settings
```

日志在 `logs/load_stock_info.log`。

### 用 SQL 查询

每只股票的最新数据：

```sql
SELECT SYMBOL, LONG_NAME, MARKET_TIME, CURRENT_PRICE, MARKET_CAP, TRAILING_PE
FROM FINANCIAL_DATA_LAB.RAW.STOCK_INFO
QUALIFY ROW_NUMBER() OVER (PARTITION BY SYMBOL ORDER BY MARKET_TIME DESC) = 1
ORDER BY MARKET_CAP DESC;
```

### 用自然语言查询

在 Snowsight 打开 **AI & ML → Agents → 股票助手**，例如：

- 苹果和微软谁的市值更高？
- 比较两家公司的市盈率和净利率

## 修改数据库结构

在 `liquibase/changes/` 新建文件，加到 `changelog.yaml` 末尾，再运行 `mvn liquibase:update`。不要修改已部署的变更，否则 Liquibase 校验会失败。

## 已知限制

- 补录的历史数据只有价格、成交量和公司基本信息，市值、估值和财务指标为空。
- 补录的行情时间统一记为交易所当地 16:00，不考虑提前收盘。
- 语义视图不包含开盘价、当日最高和最低价、公司简介。
- 行情来自 Yahoo Finance，可能有延迟，不构成投资建议。
