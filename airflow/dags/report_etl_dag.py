from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime
from clickhouse_connect import get_client
import logging
import time


default_args = {
    'owner': 'bionicpro',
    'start_date': datetime(2024, 1, 1),
}

CLICKHOUSE_CONFIG = {
    'host': 'clickhouse-server',
    'port': 8123,
    'username': 'report_user',
    'password': 'report_password',
    'database': 'reports'
}

def create_database():
    client = get_client(
        host='clickhouse-server',
        port=8123,
        username='report_user',
        password='report_password'
    )
    client.command("CREATE DATABASE IF NOT EXISTS reports")
    print("Database 'reports' ensured.")
    time.sleep(1)

def create_table():
    client = get_client(**CLICKHOUSE_CONFIG)
    client.command("""
    CREATE TABLE IF NOT EXISTS user_reports (
        user_id Int32,
        user_name String,
        email String,
        total_usage Int32,
        avg_usage Float64,
        last_activity DateTime
    ) ENGINE = MergeTree()
    ORDER BY user_id;
    """)
    print("Table 'user_reports' ensured.")
    time.sleep(1)

def truncate_table():
    client = get_client(**CLICKHOUSE_CONFIG)
    client.command("TRUNCATE TABLE user_reports")
    print("Table 'user_reports' truncated.")
    time.sleep(1)


def insert_data():
    client = get_client(**CLICKHOUSE_CONFIG)

    telemetry_data = [
        (1, 120, 30.5, '2024-01-01 10:00:00'),
        (2, 200, 50.2, '2024-01-01 11:00:00')
    ]

    crm_data = {
        1: ("User One", "user1@example.com"),
        2: ("User Two", "user2@example.com")
    }

    rows_to_insert = []

    for row in telemetry_data:
        user_id = row[0]
        if user_id in crm_data:
            user_name, email = crm_data[user_id]
            # Преобразуем last_activity в datetime объект
            last_activity_dt = datetime.strptime(row[3], '%Y-%m-%d %H:%M:%S')
            rows_to_insert.append((
                user_id,
                user_name,
                email,
                row[1],
                row[2],
                last_activity_dt
            ))

    if rows_to_insert:
        try:
            client.insert(table='reports.user_reports', data=rows_to_insert)
            logging.info(f"Inserted {len(rows_to_insert)} rows into user_reports successfully.")
        except Exception as e:
            logging.error("!!! ERROR during bulk insert !!!")
            logging.error(str(e))
            raise

with DAG(
    dag_id='report_etl_ch',
    default_args=default_args,
    schedule_interval='@hourly',
    catchup=False
) as dag:

    step0_create_database = PythonOperator(
        task_id='create_database',
        python_callable=create_database
    )

    step1_create_table = PythonOperator(
        task_id='create_table',
        python_callable=create_table
    )

    step2_truncate_table = PythonOperator(
        task_id='truncate_table',
        python_callable=truncate_table
    )

    step3_insert_data = PythonOperator(
        task_id='insert_data',
        python_callable=insert_data
    )

    step0_create_database >> step1_create_table >> step2_truncate_table >> step3_insert_data