from datetime import datetime

from airflow import DAG
from airflow.models import Variable
from airflow.providers.docker.operators.docker import DockerOperator


def var(name: str, default: str = "") -> str:
    return Variable.get(name, default_var=default)


with DAG(
    dag_id="dark_eye_daily_pipeline",
    description="Ejecuta el pipeline de dark_eye_core una vez al día",
    schedule_interval="0 3 * * *",  # 03:00 UTC
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["dark-eye"],
) as dag:
    run_pipeline = DockerOperator(
        task_id="run_pipeline",
        image=var("dark_eye_pipeline_image", "dark_eye_core-pipeline:latest"),
        command="python -m pipelines.full_pipeline",
        auto_remove=True,
        mount_tmp_dir=False,
        docker_url="unix://var/run/docker.sock",
        network_mode="dark_eye_core_default",
        environment={
            "DATABASE_URL": var(
                "dark_eye_database_url",
                "postgresql://postgres:12345@dark_eye_postgres:5432/postgres",
            ),
            "ABUSEIPDB_API_KEY": var("abuseipdb_api_key"),
            "ABUSEIPDB_API_URL": var("abuseipdb_api_url", "https://api.abuseipdb.com/api/v2/blacklist"),
            "ABUSEIPDB_LIMIT": var("abuseipdb_limit", "1000"),
            "ABUSEIPDB_CONFIDENCE_MIN": var("abuseipdb_confidence_min", "75"),
            "URLHAUS_API_KEY": var("urlhaus_api_key"),
            "URLHAUS_API_URL": var("urlhaus_api_url", "https://urlhaus-api.abuse.ch/v1/urls/recent/"),
            "URLHAUS_LIMIT": var("urlhaus_limit", "1000"),
            "OTX_API_KEY": var("otx_api_key"),
            "OTX_API_URL": var("otx_api_url", "https://otx.alienvault.com/api/v1/indicators/export"),
            "OTX_LIMIT": var("otx_limit", "1000"),
            "OTX_MODIFIED_SINCE_HOURS": var("otx_modified_since_hours", "6"),
        },
    )
