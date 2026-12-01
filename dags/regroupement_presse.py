
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.sensors.external_task import ExternalTaskSensor


def resolve_collection_date(logical_date, **context):
    dag_run = context.get("dag_run")

    if dag_run and dag_run.conf:
        collection_date = dag_run.conf.get(
            "collection_logical_date"
        )

        if collection_date:
            return pendulum.parse(collection_date)

    return context["data_interval_end"] - timedelta(minutes=30)


def execute_mlops():
    from gazette.mlops import run_mlops

    return run_mlops()


with DAG(
    dag_id="regroupement_presse",
    description="Regroupement quotidien des articles de presse",
    start_date=pendulum.datetime(
        2026,
        12,
        1,
        tz="Europe/Paris",
    ),
    schedule="0 6 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "m2ops-cpd",
        "retries": 0,
    },
    tags=["presse", "mlops", "td5"],
) as dag:
    attendre_collecte = ExternalTaskSensor(
        task_id="attendre_collecte",
        external_dag_id="collecte_presse",
        external_task_id="controler_qualite",
        execution_date_fn=resolve_collection_date,
        allowed_states=["success"],
        failed_states=["failed", "upstream_failed", "skipped"],
        mode="reschedule",
        poke_interval=60,
        timeout=1800,
    )

    executer_mlops = PythonOperator(
        task_id="executer_mlops",
        python_callable=execute_mlops,
        execution_timeout=timedelta(minutes=30),
        do_xcom_push=True,
    )

    attendre_collecte >> executer_mlops
