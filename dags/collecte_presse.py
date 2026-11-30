from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator

from gazette.collector import collect_all

with DAG(
    dag_id="collecte_presse",
    description="Collecte RSS et Atom de M2OPS-CPD",
    start_date=pendulum.datetime(
        2026, 11, 30, tz="Europe/Paris"
    ),
    schedule="*/30 * * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "m2ops-cpd",
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["presse", "rss", "td3"],
) as dag:
    collecte = PythonOperator(
        task_id="collecter_sources",
        python_callable=collect_all,
        do_xcom_push=False,
    )