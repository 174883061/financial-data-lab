#!/usr/bin/env bash
# Start Airflow for local learning. Run in Ubuntu (WSL); press Ctrl+C to stop.
set -euo pipefail

export AIRFLOW_HOME="$HOME/airflow"
export AIRFLOW__CORE__DAGS_FOLDER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__DEFAULT_TIMEZONE=America/New_York
# At most 4 tasks at once, to save memory (the default is 32)
export AIRFLOW__CORE__PARALLELISM=4
# Only reachable from this computer
export AIRFLOW__API__HOST=127.0.0.1
export PATH="$HOME/airflow-venv/bin:$PATH"

# With arguments, run that Airflow command instead, e.g. start_airflow.sh dags list
if [ $# -gt 0 ]; then
    exec airflow "$@"
fi
exec airflow standalone
