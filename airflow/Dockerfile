FROM apache/airflow:2.10.5-python3.12

# Airflow pins SQLAlchemy<2, but the pipeline needs pandas 3 / SQLAlchemy 2 / dbt.
# So the pipeline lives in its own venv and Airflow only orchestrates it.
COPY requirements-pipeline.txt /tmp/requirements-pipeline.txt
RUN python -m venv /opt/airflow/pipeline-venv \
 && /opt/airflow/pipeline-venv/bin/pip install --no-cache-dir -r /tmp/requirements-pipeline.txt
