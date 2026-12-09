from alembic import op

revision = "005_episodes"
down_revision = "004_reporting"


def upgrade():
    op.execute("""CREATE TABLE investigation_episodes (
        id uuid PRIMARY KEY, trace jsonb NOT NULL DEFAULT '[]',
        seed bigint NOT NULL, created_at timestamptz NOT NULL DEFAULT now())""")


def downgrade():
    op.drop_table("investigation_episodes")
