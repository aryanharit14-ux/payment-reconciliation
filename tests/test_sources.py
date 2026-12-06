from sqlalchemy import text
from app.seed import seed

def test_demo_sources():
    seed()
    seed()
    from app.db import engine
    with engine.connect() as connection:
        for table, expected in [("expected_transactions", 271000), ("settlement_lines", 268000)]:
            row = connection.execute(text(f"""
                SELECT count(*), sum(amount_paise - fee_paise),
                       count(*) FILTER (WHERE booking_id = 'B-102')
                FROM {table} WHERE batch_id = 'batch_001'
            """)).one()
            assert tuple(row) == (4, expected, 2)
