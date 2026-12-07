"""Provision and verify the localhost-only Metabase demo."""
import argparse
import json
import os
import secrets
import time
from decimal import Decimal
from pathlib import Path
import httpx
from psycopg import sql
from sqlalchemy import text
from app.db import engine

CONFIG = Path("/private-config/login.json")
EMAIL = "reviewer@example.test"
TITLE = "Marketplace payout reconciliation"
REPORTS = {
    "Latest payout by batch": """
        SELECT batch_id, expected_net_paise / 100 AS expected_inr,
               actual_net_paise / 100 AS reported_inr, difference_paise / 100 AS difference_inr,
               exception_count FROM reporting.latest_payouts
        ORDER BY (batch_id = 'batch_001') DESC, batch_id
    """,
    "Transactions requiring investigation": """
        SELECT batch_id, booking_id, transaction_ref, reason, expected_fee_paise / 100.0 AS expected_fee_inr,
               actual_fee_paise / 100.0 AS reported_fee_inr, difference_paise / 100 AS difference_inr
        FROM reporting.open_exceptions ORDER BY (batch_id = 'batch_001') DESC, batch_id, transaction_ref
    """,
}

def credentials():
    if not CONFIG.exists():
        values = {key: "Aa1-" + secrets.token_urlsafe(24) for key in ("admin", "reader")}
        fd = os.open(CONFIG, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as stream:
            json.dump(values, stream)
    return json.loads(CONFIG.read_text())

def setup_reader(password):
    with engine.begin() as conn:
        if not conn.execute(text("SELECT 1 FROM pg_roles WHERE rolname='payrec_report_reader'")).scalar():
            statement = sql.SQL("CREATE ROLE payrec_report_reader LOGIN PASSWORD {}").format(sql.Literal(password))
            conn.exec_driver_sql(statement.as_string())
        conn.exec_driver_sql("GRANT USAGE ON SCHEMA reporting TO payrec_report_reader")
        conn.exec_driver_sql("GRANT SELECT ON reporting.latest_payouts, reporting.open_exceptions TO payrec_report_reader")

def api(client, method, path, data=None):
    response = client.request(method, path, json=data)
    if response.is_error:
        raise RuntimeError(f"Metabase {method} {path}: {response.status_code}: {response.text[:500]}")
    return response.json() if response.content else None

def provision(client, passwords):
    for attempt in range(120):
        try:
            if client.get("/health").status_code == 200:
                break
        except httpx.TransportError:
            pass
        time.sleep(2)
    else:
        raise RuntimeError("Metabase did not become healthy")
    token = api(client, "GET", "/session/properties").get("setup-token")
    if token:
        api(client, "POST", "/setup", {"token": token, "user": {
            "first_name":"Demo", "last_name":"Reviewer", "email":EMAIL, "password":passwords["admin"]},
            "prefs":{"site_name":"Payment Reconciliation", "allow_tracking":False}})
    session = api(client, "POST", "/session", {"username":EMAIL, "password":passwords["admin"]})
    client.headers["X-Metabase-Session"] = session["id"]
    databases = api(client, "GET", "/database")["data"]
    source = next((item for item in databases if item["name"] == "Payout reporting"), None)
    if source is None:
        source = api(client, "POST", "/database", {"name":"Payout reporting", "engine":"postgres",
            "details":{"host":"postgres", "port":5432, "dbname":"reconciliation", "user":"payrec_report_reader",
                       "password":passwords["reader"], "ssl":False}})
    dashboard = find_or_create(client, "dashboard", TITLE, {"name":TITLE})
    cards = []
    for name, query in REPORTS.items():
        card = find_or_create(client, "card", name, {"name":name, "display":"table",
            "visualization_settings":{}, "dataset_query":{"type":"native", "database":source["id"],
                                                        "native":{"query":query}}})
        cards.append(card["id"])
    path = f"/dashboard/{dashboard['id']}"
    existing = api(client, "GET", path)["dashcards"]
    if [entry.get("card_id") for entry in existing] != cards:
        placements = [{"id":-i-1, "card_id":card, "row":i*6, "col":0, "size_x":18, "size_y":6,
                       "parameter_mappings":[], "visualization_settings":{}} for i,card in enumerate(cards)]
        api(client, "PUT", path, {"dashcards":placements})
    attached = api(client, "GET", path)["dashcards"]
    assert [entry["card_id"] for entry in attached] == cards
    verify(client, cards)
    print(f"Verified dashboard: http://localhost:3000/dashboard/{dashboard['id']}")

def find_or_create(client, model, name, payload):
    items = client.get("/search", params={"q":name, "models":model}).raise_for_status().json()["data"]
    for item in items:
        if item["name"] == name and item["model"] == model:
            return item
    return api(client, "POST", "/" + model, payload)

def verify(client, cards):
    with engine.connect() as conn:
        run = conn.execute(text("SELECT run_id FROM reporting.latest_payouts WHERE batch_id='batch_001'")).scalar_one()
    with httpx.Client(base_url="http://api:8000") as service:
        summary = service.get(f"/runs/{run}").raise_for_status().json()
        exception, = service.get(f"/runs/{run}/exceptions").raise_for_status().json()
    results = []
    for card in cards:
        query = api(client, "POST", f"/card/{card}/query", {"parameters":[]})
        if query.get("status") != "completed":
            raise RuntimeError(query.get("error", "Card query failed"))
        results.append([r for r in query["data"]["rows"] if r[0] == "batch_001"])
    payout, = results[0]
    detail, = results[1]
    assert [Decimal(str(x))*100 for x in payout[1:4]] == [
        summary[k] for k in ("expected_net_paise","actual_net_paise","difference_paise")]
    assert payout[4] == summary["exception_count"]
    assert detail[1:4] == [exception[k] for k in ("booking_id","transaction_ref","reason")]
    assert [Decimal(str(x))*100 for x in detail[4:]] == [
        exception[k] for k in ("expected_fee_paise","actual_fee_paise","difference_paise")]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--login", action="store_true", help="Display local reviewer credentials")
    args = parser.parse_args()
    passwords = credentials()
    if args.login:
        print(EMAIL, passwords["admin"])
    else:
        setup_reader(passwords["reader"])
        with httpx.Client(base_url="http://metabase:3000/api", timeout=60) as client:
            provision(client, passwords)
