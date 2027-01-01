"""First DAG: two tasks, where the second uses the result of the first."""
from airflow.sdk import dag, task


@dag(schedule=None, tags=["learning"])  # schedule=None: runs only when triggered by hand
def hello_airflow():
    @task
    def pick_companies():
        return ["AAPL", "MSFT", "NVDA"]

    @task
    def print_companies(tickers):
        for ticker in tickers:
            print(f"Hello, {ticker}!")

    # Passing the result makes print_companies wait for pick_companies
    print_companies(pick_companies())


hello_airflow()
