# Yahoo Finance to Snowflake

A standalone program that reads prices, valuation and financial data from Yahoo Finance and writes them to a Snowflake table. It does not use any code or settings from the rest of the repository.

| File | Purpose |
|---|---|
| `main.py` | Entry point and list of companies |
| `yahoo.py` | Reads and converts the data |
| `warehouse.py` | Connects to Snowflake, creates the table and writes the rows |
| `columns.py` | Table columns and the Yahoo Finance fields they come from |
| `config.example.toml` | Connection settings template |

## Setup

Requires Python 3.11+, an existing Snowflake database and schema, and a user with [key pair authentication](https://docs.snowflake.com/en/user-guide/key-pair-auth). Run in this folder:

```powershell
pip install -r requirements.txt
copy config.example.toml config.toml
```

Fill in `config.toml`, which git ignores. Do not put real values in the example file.

## Usage

```powershell
python main.py --dry-run     # print the data, no Snowflake connection needed
python main.py               # load all companies in TICKERS
python main.py AAPL NVDA     # load only these companies
```

The first load creates the table (`YAHOO_STOCK_SNAPSHOT` by default). It holds one row per stock and trading day (`TRADE_DATE`, in the time zone of the exchange), so loading again on the same day updates the row instead of adding a duplicate. If a ticker fails, the others are still loaded and the program exits with an error.

## Adding a column

Add it to `columns.py`. If the table already exists, also add it in Snowflake with `ALTER TABLE ... ADD COLUMN`.
