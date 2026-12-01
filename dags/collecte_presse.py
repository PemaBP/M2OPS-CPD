
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.exceptions import AirflowException
from airflow.operators.python import PythonOperator

from gazette.alerts import send_alert
from gazette.cleaner import clean_all
from gazette.collector import collect_all
from gazette.quality import check_quality


def run_quality_control(ti):
    """Contrôle la qualité après le nettoyage."""
    stats = ti.xcom_pull(task_ids="nettoyer_articles")

    if stats is None:
        raise AirflowException(
            "Les statistiques du nettoyage sont absentes"
        )

    result = check_quality(stats)

    if result["statut"] == "ECHEC":
        send_alert(result)

        raise AirflowException(
            f"Contrôle qualité en échec : "
            f"{result['nombre_violations']} violation(s)"
        )

    return result


with DAG(
    dag_id="collecte_presse",
    description="Collecte, nettoyage et contrôle qualité de la presse",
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
    tags=["presse", "rss", "td3", "td4", "qualite"],
) as dag:

    collecter_sources = PythonOperator(
        task_id="collecter_sources",
        python_callable=collect_all,
        do_xcom_push=False,
    )

    nettoyer_articles = PythonOperator(
        task_id="nettoyer_articles",
        python_callable=clean_all,
        do_xcom_push=True,
        retries=0,
    )

    controler_qualite = PythonOperator(
        task_id="controler_qualite",
        python_callable=run_quality_control,
        do_xcom_push=True,
        retries=0,
    )

    collecter_sources >> nettoyer_articles >> controler_qualite
