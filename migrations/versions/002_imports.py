from alembic import op

revision = "002_imports"
down_revision = "001_sources"

def upgrade():
    op.execute("CREATE TABLE provider_events (event_id text PRIMARY KEY, payload jsonb NOT NULL, received_at timestamptz NOT NULL DEFAULT now())")
    op.execute("CREATE TABLE settlement_imports (batch_id text PRIMARY KEY, checksum text NOT NULL UNIQUE, imported_at timestamptz NOT NULL DEFAULT now())")

def downgrade():
    op.drop_table("settlement_imports")
    op.drop_table("provider_events")
