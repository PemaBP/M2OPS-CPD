FROM apache/airflow:2.11.0-python3.12

WORKDIR /opt/airflow

RUN pip install --no-cache-dir \
    torch \
    --index-url https://download.pytorch.org/whl/cpu

COPY --chown=airflow:root pyproject.toml /tmp/project/
COPY --chown=airflow:root src/ /tmp/project/src/

RUN pip install --no-cache-dir \
    "apache-airflow==2.11.0" \
    /tmp/project

RUN pip check