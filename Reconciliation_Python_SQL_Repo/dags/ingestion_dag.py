from airflow import DAG
from airflow.providers.amazon.aws.operators.glue import GlueJobOperator
from datetime import datetime, timedelta

# Default arguments for the DAG tasks
default_args = {
    'owner': 'data_engineering_team',
    'depends_on_past': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=10),
}

# The DAG definition for the daily reconciliation pipeline
with DAG('finance_reconciliation_pipeline_pandas', 
         default_args=default_args, 
         schedule_interval='@daily', 
         catchup=False,
         start_date=datetime(2026, 4, 20)) as dag:
    
    # Executes the Pandas script running on AWS Glue Python Shell
    run_pandas_rec = GlueJobOperator(
        task_id='run_pandas_reconciliation_engine',
        job_name='gold_rec_engine_pandas_job',
        script_location='s3://aws-glue-scripts/reconciliation_engine.py',
        s3_bucket='my-glue-bucket',
        iam_role_name='AWSGlueServiceRoleDefault',
        # WorkerType 'G.1X' allocates sufficient memory for in-memory Pandas dataframes
        create_job_kwargs={'GlueVersion': '3.0', 'NumberOfWorkers': 2, 'WorkerType': 'G.1X'}
    )
