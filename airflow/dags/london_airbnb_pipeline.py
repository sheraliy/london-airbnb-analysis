"""London Airbnb pipeline: Parquet -> Postgres (raw) -> station distance -> dbt -> BigQuery.

Airflow only orchestrates; the work runs in the project's own venv
(/opt/airflow/pipeline-venv) with the repo mounted at /opt/project.
The Inside Airbnb CSV (data/raw/listings.csv.gz) must already exist:
there is no download task, the source terms were not verified.
"""
from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator

VENV = "/opt/airflow/pipeline-venv/bin"
PROJECT = "/opt/project"

with DAG(
    dag_id="london_airbnb_pipeline",
    start_date=datetime(2026, 12, 1),
    schedule=None,  # manual trigger; the source data is a static snapshot
    catchup=False,
    max_active_runs=1,  # runs rewrite the same tables: never overlap
    default_args={"retries": 0},
    tags=["airbnb", "dbt"],
) as dag:
    extract = BashOperator(
        task_id="extract_to_parquet",
        bash_command=f"cd {PROJECT} && {VENV}/python ingestion/extract_to_parquet.py",
    )
    load_raw = BashOperator(
        task_id="load_raw_to_postgres",
        bash_command=f"cd {PROJECT} && {VENV}/python ingestion/load_raw_to_postgres.py",
    )
    distance = BashOperator(
        task_id="compute_station_distance",
        bash_command=f"cd {PROJECT} && {VENV}/python ingestion/compute_station_distance.py",
    )
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"cd {PROJECT}/dbt_project && {VENV}/dbt build --profiles-dir .",
    )
    to_bigquery = BashOperator(
        task_id="load_to_bigquery",
        bash_command=f"cd {PROJECT} && {VENV}/python gcp/load_to_bigquery.py",
    )

    extract >> load_raw >> distance >> dbt_build >> to_bigquery
