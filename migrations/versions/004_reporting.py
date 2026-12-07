from pathlib import Path
from alembic import op

revision = "004_reporting"
down_revision = "003_runs"

def upgrade():
    sql = Path(__file__).resolve().parents[2] / "app/sql/reporting_views.sql"
    for statement in sql.read_text().split(";"):
        if statement.strip():
            op.execute(statement)

def downgrade():
    op.execute("DROP VIEW reporting.open_exceptions")
    op.execute("DROP VIEW reporting.latest_payouts")
    op.execute("DROP SCHEMA reporting")
