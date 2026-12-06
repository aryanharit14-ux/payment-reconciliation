# Marketplace Payment Reconciliation

Compare a marketplace’s expected payments, refunds, and fees with a provider settlement file. All fixture data is synthetic. Amounts are integer paise.

## Start locally

With Docker Compose running, execute:

    docker compose up --build

Open http://localhost:8000/docs to try the health endpoint. PostgreSQL data persists in a named volume. Run `docker compose down` to stop the services.

## First milestone

Compare the two CSV files in `fixtures/` by batch ID and transaction reference. A refund has its own reference and a negative amount. Calculate net as amount minus fee. For batch_001 the expected payout is ₹2,710 and the provider reports ₹2,680. Trace the ₹30 shortfall to transaction P-102. The hand-calculated answer is in `fixtures/expected_results.json`.

## Build order

1. Define the PostgreSQL schema and first Alembic migration.
2. Implement transaction matching in `app/sql/reconcile_batch.sql`.
3. Add atomic settlement imports and duplicate-safe payment event ingestion.
4. Expose reconciliation results and test duplicate deliveries, missing rows, and recovery after a failed import.
5. Add a local reporting dashboard and schedule daily reconciliation in `dags/`.

The health endpoint and demo fixtures are provided. The reconciliation modules, SQL, tests, and DAG are starter files.
