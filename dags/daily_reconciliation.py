"""One scheduled interval imports one provider file and snapshots that day's results."""
import json
import os
from datetime import timedelta
from pathlib import Path
from urllib.request import Request, urlopen
import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator

def process_day(ds):
    api = os.environ.get("PAYREC_API", "http://api:8000")
    content = (Path("/data/inbox") / f"{ds}.csv").read_bytes()
    request = Request(api + "/settlements/import", data=content, headers={"Content-Type": "text/csv"})
    with urlopen(request, timeout=60) as response:
        imported = json.load(response)
    if imported["batch_id"] != ds:
        raise ValueError(f"File batch must equal scheduled interval {ds}")
    with urlopen(Request(f"{api}/batches/{ds}/reconcile", method="POST"), timeout=60) as response:
        summary = json.load(response)
    print(f"Reconciled {ds}: {summary}")
    return summary["run_id"]

with DAG(
    "daily_reconciliation", start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule="@daily", catchup=False, max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(seconds=10)},
) as dag:
    PythonOperator(task_id="import_and_reconcile", python_callable=process_day,
                   op_kwargs={"ds": "{{ ds }}"})
