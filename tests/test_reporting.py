from sqlalchemy import text
from app.services.runs import create_run

def test_latest_views_exclude_superseded_exceptions(conn):
    conn.execute(text("INSERT INTO expected_transactions VALUES ('view-test','P','B',100,0)"))
    first = create_run(conn, "view-test")
    lookup = text("SELECT run_id, difference_paise FROM reporting.open_exceptions WHERE batch_id='view-test'")
    row = conn.execute(lookup).one()
    assert str(row.run_id) == first["run_id"] and row.difference_paise == -100
    conn.execute(text("INSERT INTO settlement_lines VALUES ('view-test','P','B',100,0)"))
    latest = create_run(conn, "view-test")
    assert conn.execute(lookup).all() == []
    rows = conn.execute(text("SELECT run_id FROM reporting.latest_payouts WHERE batch_id='view-test'")).scalars().all()
    assert [str(id_) for id_ in rows] == [latest["run_id"]]
