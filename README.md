# Financial Data Lab

Loads stock data from Yahoo Finance into Snowflake and answers natural language questions about it with a Cortex Agent.

```mermaid
flowchart LR
    A[Yahoo Finance] -->|yfinance| B[load_stock_info.py]
    B -->|MERGE| C[(STOCK_INFO)]
    C --> D[Semantic view STOCK_INFO_SV]
    D --> E[Cortex Agent LILIS_AGENT]
    L[Liquibase] -.deploys.-> C
    L -.deploys.-> D
    L -.deploys.-> E
```

- **Ingest**: Python reads prices, valuation, financials and analyst data for a list of companies
- **Store**: one row per stock and market time; repeated runs do not create duplicates
- **Deploy**: Liquibase versions the table, semantic view and agent
- **Query**: use SQL, or ask the agent in plain language

## Project structure

| Path | Purpose |
|---|---|
| `load_stock_info.py` | Fetches the data and writes it to Snowflake |
| `run_daily.cmd` | Launcher with logging for Windows Task Scheduler |
| `liquibase/changelog.yaml` | Order of the database changes |
| `liquibase/changes/` | The database changes |
| `liquibase/*.properties.example` | Connection settings templates |
| `AAPL_info.txt` | Original sample data (AAPL and MSFT) |

## Requirements

- Python 3.11+
- JDK 17 and Maven (Liquibase runs as a Maven plugin, so it needs no separate install)
- A Snowflake account with Cortex Agents available
- OpenSSL (included with Git Bash)

## Setup

**1. Install the Python dependencies**

```powershell
pip install -r requirements.txt
```

**2. Generate a key pair** (in Git Bash)

```bash
mkdir -p ~/.snowflake
openssl genrsa 2048 | openssl pkcs8 -topk8 -v1 PBE-SHA1-3DES -out ~/.snowflake/rsa_key.p8
openssl rsa -in ~/.snowflake/rsa_key.p8 -pubout | grep -v "PUBLIC KEY" | tr -d '\r\n'
```

The key uses 3DES because snowflake-jdbc 4.4.2 could not read AES-encrypted keys in testing. 3DES is weak, so choose a strong passphrase and protect the key file.

**3. Register the public key and create the database and schema**

```sql
ALTER USER "<USER>" SET RSA_PUBLIC_KEY = '<PUBLIC_KEY>';
CREATE DATABASE IF NOT EXISTS FINANCIAL_DATA_LAB;
CREATE SCHEMA IF NOT EXISTS FINANCIAL_DATA_LAB.RAW;
```

**4. Fill in the connection settings**

```powershell
copy liquibase\liquibase.properties.example liquibase\liquibase.properties
copy liquibase\snowflake-driver.properties.example liquibase\snowflake-driver.properties
```

Put real values only in the two copies, which git ignores. **Do not edit the `.example` files.** Set `username` to the `login_name` shown by `SHOW USERS`.

The agent definition hardcodes `FINANCIAL_DATA_LAB.RAW` and `COMPUTE_WH`. To use other names, edit `005_create_stock_agent.sql` before the first deployment.

**5. Deploy the database objects**

```powershell
mvn liquibase:status    # list pending changes
mvn liquibase:update    # deploy
```

## Usage

### Load data

```powershell
python load_stock_info.py               # current snapshot, all fields
python load_stock_info.py 2026-12-23    # backfill one trading day
```

To change the companies, edit `TICKERS` at the top of `load_stock_info.py`.

### Run daily

Register a task from PowerShell in the project folder. It runs Monday to Friday at 18:00 local time:

```powershell
$action = New-ScheduledTaskAction -Execute "$PWD\run_daily.cmd"
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 6:00PM
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -RunOnlyIfNetworkAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "LoadStockInfo" -Action $action -Trigger $trigger -Settings $settings
```

Logs are written to `logs/load_stock_info.log`.

### Query with SQL

Latest row for each stock:

```sql
SELECT SYMBOL, LONG_NAME, MARKET_TIME, CURRENT_PRICE, MARKET_CAP, TRAILING_PE
FROM FINANCIAL_DATA_LAB.RAW.STOCK_INFO
QUALIFY ROW_NUMBER() OVER (PARTITION BY SYMBOL ORDER BY MARKET_TIME DESC) = 1
ORDER BY MARKET_CAP DESC;
```

### Ask the agent

In Snowsight, open **AI & ML → Agents → LILIS_AGENT** and ask, for example:

- Which company has the highest market cap?
- Compare the P/E ratio and profit margin of Apple and Microsoft

## Changing the database

Add a new file to `liquibase/changes/`, append it to `changelog.yaml`, and run `mvn liquibase:update`. Do not edit deployed changes. The exceptions are the semantic view (004) and the agent (005), which are redeployed whenever their file changes. Edits made to them in Snowsight are then overwritten.

## Known limitations

- Backfilled days have only prices, volume and basic company data. Market cap, valuation and financials are empty.
- Backfilled rows use 16:00 exchange time, even on early-close days.
- The semantic view omits the open price, the day's high and low, and the business summary.
- Yahoo Finance data may be delayed. Nothing here is investment advice.
