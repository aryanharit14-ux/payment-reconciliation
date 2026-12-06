from alembic import op

revision = "003_runs"
down_revision = "002_imports"

def upgrade():
    op.execute("""
        CREATE TABLE reconciliation_runs (
            run_id uuid PRIMARY KEY,
            batch_id text NOT NULL,
            completed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            expected_net_paise numeric NOT NULL,
            actual_net_paise numeric NOT NULL,
            difference_paise numeric NOT NULL CHECK (difference_paise = actual_net_paise - expected_net_paise),
            row_count integer NOT NULL,
            exception_count integer NOT NULL
        )
    """)
    op.execute("CREATE INDEX runs_by_batch ON reconciliation_runs (batch_id, completed_at DESC)")
    op.execute("""
        CREATE TABLE reconciliation_results (
            run_id uuid NOT NULL REFERENCES reconciliation_runs,
            transaction_ref text NOT NULL,
            reason text NOT NULL,
            evidence jsonb NOT NULL,
            PRIMARY KEY (run_id, transaction_ref)
        )
    """)

def downgrade():
    op.drop_table("reconciliation_results")
    op.drop_table("reconciliation_runs")
