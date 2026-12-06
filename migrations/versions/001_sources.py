from alembic import op
import sqlalchemy as sa

revision = "001_sources"
down_revision = None

def upgrade():
    for table in ("expected_transactions", "settlement_lines"):
        op.create_table(table,
            sa.Column("batch_id", sa.Text, primary_key=True),
            sa.Column("transaction_ref", sa.Text, primary_key=True),
            sa.Column("booking_id", sa.Text, nullable=False),
            sa.Column("amount_paise", sa.BigInteger, nullable=False),
            sa.Column("fee_paise", sa.BigInteger, nullable=False),
            sa.CheckConstraint("fee_paise >= 0"),
        )

def downgrade():
    op.drop_table("settlement_lines")
    op.drop_table("expected_transactions")
