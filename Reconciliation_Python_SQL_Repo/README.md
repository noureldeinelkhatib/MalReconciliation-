# Financial Reconciliation Engine
## Sample Code Repository (Pandas / SQL Edition)

This repository contains the core logic samples for the Q2 Reconciliation implementation using a Python/Pandas environment (ideal for AWS Glue Python Shell or AWS Fargate).

### Structure
- `/src/reconciliation_engine.py`: Heavily commented Pandas matching logic (Exact, Timing, Variance, Orphans).
- `/src/data_contracts.json`: Schema Registry definitions.
- `/sql/dq_rules.sql`: Data quality validation queries for the Silver layer.
- `/dags/ingestion_dag.py`: Airflow orchestration template for scheduling.
