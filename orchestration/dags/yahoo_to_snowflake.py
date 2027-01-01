"""Load stock data from Yahoo Finance into Snowflake after the market closes, then check it.

The work is done by the program in yahoo_to_snowflake/; this file only decides when and in what order.
"""
import re
import sys
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.sdk import dag, task

# Lets the tasks import the modules of the standalone program
sys.path.append(str(Path(__file__).resolve().parents[2] / "yahoo_to_snowflake"))


def load_config():
    """Read config.toml, changing a Windows key path such as C:/ to its WSL form /mnt/c/."""
    from warehouse import read_config

    config = read_config()
    config["private_key_file"] = re.sub(
        r"^([A-Za-z]):[\\/]",
        lambda match: f"/mnt/{match[1].lower()}/",
        config["private_key_file"],
    )
    return config


@dag(
    schedule="0 18 * * 1-5",  # Monday to Friday at 18:00 New York time
    start_date=pendulum.datetime(2026, 12, 31, tz="America/New_York"),
    catchup=False,  # Yahoo only returns current data, so past days cannot be loaded later
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(minutes=5)},
    tags=["stocks"],
)
def yahoo_to_snowflake():
    # Imports are inside the tasks because Airflow reads this file again and again
    @task
    def load():
        from main import TICKERS
        from warehouse import save
        from yahoo import fetch

        rows, failed = fetch(TICKERS)
        if rows:
            inserted, updated = save(rows, load_config())
            print(f"{inserted} rows inserted, {updated} rows updated")
        if failed:
            # Fails the task so that Airflow retries it; rows already saved are only updated
            raise RuntimeError(f"Not loaded: {', '.join(failed)}")

    @task
    def check():
        from main import TICKERS
        from warehouse import connect

        config = load_config()
        with connect(config) as connection, connection.cursor() as cursor:
            rows = cursor.execute(
                f"""SELECT SYMBOL, PRICE FROM {config["table"]}
                    WHERE LOADED_AT >= DATEADD(hour, -12, CURRENT_TIMESTAMP())
                    QUALIFY ROW_NUMBER() OVER (PARTITION BY SYMBOL ORDER BY MARKET_TIME DESC) = 1"""
            ).fetchall()
        prices = dict(rows)
        missing = [ticker for ticker in TICKERS if ticker not in prices]
        bad = [ticker for ticker, price in prices.items() if price is None or price <= 0]
        if missing or bad:
            raise ValueError(f"No recent row: {missing}; missing or invalid price: {bad}")
        print(f"All {len(TICKERS)} companies have a recent row with a valid price")

    load() >> check()


yahoo_to_snowflake()
