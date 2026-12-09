# Marketplace Payment Reconciliation

Compare a marketplace's expected payments, refunds, and fees with a provider's settlement CSV. Follow each discrepancy from the payout total to a transaction. The local demo uses synthetic INR amounts in integer paise.

## Run the demo

Requirements: Git, GNU Make, and Docker with Compose v2 or later. Start Docker, then run:

    git clone https://github.com/aryanharit14-ux/payment-reconciliation.git
    cd payment-reconciliation
    make demo

The command starts PostgreSQL and FastAPI, applies migrations, loads the sample batch and calls the live API. Open [interactive API documentation](http://localhost:8000/docs). Run `make stop` to stop the demo and retain its PostgreSQL volume.

## Investigate a short payout

| Batch | Expected | Reported | Difference |
|---|---:|---:|---:|
| batch_001 | ₹2,710 | ₹2,680 | −₹30 |

Read the run ID printed by `make demo`. Open `GET /runs/{run_id}/exceptions` in the API docs. The result identifies booking **B-102**, payment **P-102**, expected fee **4000 paise**, and reported fee **7000 paise**. Its separate ₹500 refund matches correctly.

## API

| Method and path | Input or result |
|---|---|
| POST /events | JSON payment or refund event; replay returns duplicate, conflicting reuse of an event ID returns 409. |
| POST /settlements/import | Raw UTF-8 CSV with Content-Type text/csv; each file contains one batch. Malformed files roll back. |
| POST /batches/{batch_id}/reconcile | Creates an immutable run from the currently available sources. |
| GET /runs/{run_id} | Returns totals, number of transactions and exception count. |
| GET /runs/{run_id}/exceptions | Lists discrepancies and the expected and reported amounts, fees, and booking references. |

For example:

    curl -H 'Content-Type: text/csv' --data-binary @fixtures/settlement_batch_001.csv http://localhost:8000/settlements/import
    curl -X POST http://localhost:8000/batches/batch_001/reconcile

## Matching and recovery

The SQL comparison joins both sources on batch and transaction reference. Missing rows are visible in either direction. Amount, booking and fee differences are checked independently of the net. A positive difference means the provider reports more than expected. Repeating a reconciliation creates another audit snapshot; it does not duplicate source transactions.

A corrected file can be imported after a failed transaction. Replacing an already accepted batch with different contents returns a conflict. Payment events are an audit feed; the independent marketplace records and provider settlement lines determine the financial result.

## Verify

Run `make test` to execute the acceptance suite against a separate PostgreSQL Compose project. GitHub Actions runs the tests and the live demo on pushes and pull requests. All services run locally with synthetic data; the API binds to loopback and is intended for local use.

## Daily scheduling and historical backfill

Use the local scheduler extension with Compose. These commands prepare 30 synthetic daily settlement files. Each date has its own independent four-row marketplace batch. The DAG reads the settlement for the scheduled UTC date, imports it, and calls the same reconciliation endpoint as the demo.

    export COMPOSE_FILE=compose.yaml:compose.airflow.yaml
    make demo
    docker compose exec -T api python -m simulator.generate --start 2026-01-01 --days 30
    docker compose up -d airflow
    docker compose exec -T airflow airflow dags backfill daily_reconciliation -s 2026-01-01 -e 2026-01-30
    docker compose exec -T api python -m scripts.verify_backfill 2026-01-01 30 1

For an intentional replay of this demo range, repeat the backfill with `--reset-dagruns --yes`, then change the final verification argument to 2. Airflow resets its own task history for that date range; reconciliation snapshots remain available. Missing daily input fails the task and appears in the scheduler logs. The scheduler uses local SQLite metadata and sequential execution for this single-machine demo.

## Payout dashboard

From a fresh checkout with Docker running, use:

    make dashboard
    make dashboard-login

Open the localhost dashboard URL printed by the first command and sign in with the local reviewer credentials printed by the second. The setup creates a local Metabase instance, one read-only database connection and two saved questions. Credentials are generated on the first setup and kept in a Docker volume. No hosted account or payment credentials are required.

**Latest payout by batch** shows each batch’s latest expected payout, reported payout, difference (all in rupees), and exception count. **Transactions requiring investigation** identifies the booking, transaction, reason, fees, and difference. For batch_001, look for B-102 / P-102, with ₹40 expected fees, ₹70 reported fees and −₹30 difference. Each batch contributes its latest run only, even after a backfill or replay.

Setup reruns both saved questions and checks their actual output against the FastAPI summary and exceptions for the demo batch. To stop the local dashboard stack, run `make dashboard-stop`. The database and dashboard metadata persist in Docker volumes.

## Browser reconciliation workspace

Settlement Desk compares a marketplace CSV and a provider settlement CSV in the visitor's browser. Open the included sample to review 100 transactions with six discrepancies and a ₹217.50 payout shortfall, or select two files to review your own payouts. Each transaction expands to show its expected and reported booking, amount, fee and net. Amounts are in INR. The public interface works independently of the warehouse and never uploads the selected files.

Sign in with Google to open the workspace. First-time users can use the same Google button. Select a case type in Transaction review to show fee mismatches, missing settlements, amount mismatches, or clean (matched) transactions. Totals always cover the whole batch.

Deploy the Vercel project with root directory `web` and framework preset Other. The checked-in build copies public assets to `dist`; the server verifies a signed one-hour session before serving the workspace or either sample CSV. Uploaded files are compared in the browser.

Create a Google OAuth **Web application** client. Set `SITE_ORIGIN` to the exact HTTPS deployment origin, and register `<SITE_ORIGIN>/api/desk?action=callback` as an authorized redirect URI in Google Cloud. Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` and `SESSION_SECRET` in Vercel, then redeploy. Generate the session secret with `openssl rand -hex 32`. A Google consent screen in Testing mode requires listing test users. Configure each preview domain separately.

From the repository root run `node --test tests/web.test.mjs tests/web-auth.test.mjs`. For a local OAuth walkthrough use Vercel Dev from the web directory with a registered localhost origin and callback.

## Payment investigation environment

Run `make investigation-demo` to follow the ₹30 short-payout investigation from raw records to the final diagnosis. Each episode allows up to 20 actions. Agents list references, inspect expected and reported records, and submit a transaction reference, cause and signed difference in paise. A completely correct submission earns one point. Submitting a wrong diagnosis or running out of steps earns zero.

Run `make investigation-api` with Docker and open http://127.0.0.1:8001/docs. Create an episode with `POST /episodes`, then post an action and its zero-based index to `/episodes/{episode_id}/steps`. The first request body is `{"index":0,"action":{"type":"list"}}`. Retry the same index and action to receive its original result. PostgreSQL stores the trace, available at `GET /episodes/{episode_id}/trace`. The random episode ID grants access to its evidence and actions. Use this service on localhost.

### Benchmark and replay

Run `make benchmark` with Python 3.11 or later. The rules baseline and a local tabular reinforcement-learning agent investigate the same 20 held-out cases, five each for incorrect fees, missing settlements, incorrect amounts and clean settlements. The learned policy trains on 6,000 separate episode seeds. It observes field comparisons and whether it has inspected the last record, then learns from the terminal reward whether to continue or submit a particular cause. Both agents use integer arithmetic to compute the payout difference.

The report breaks out exact success, correct transaction and cause counts, mean absolute amount error and average steps. Clean cases require a null transaction, a matched diagnosis and a zero difference. These cases exercise at most one fault per batch, with the same generator used for training and evaluation.

Save a report and replay one held-out episode with:

    python3 -m simulator.benchmark --report /tmp/payment-investigations.json
    python3 -m simulator.benchmark --report /tmp/payment-investigations.json --replay 10000 --agent learned

Replay regenerates the case and checks every recorded observation, reward and termination flag. Run `make test` for the PostgreSQL and API integration tests and `python3 -m unittest discover -s simulator/tests` for the local environment and benchmark tests.
