"""Exercise the live API from inside its container."""
import json
import httpx
from app.seed import FIXTURES, seed

def main():
    seed()
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=15) as client:
        for line in (FIXTURES / "provider_events.jsonl").read_text().splitlines():
            client.post("/events", json=json.loads(line)).raise_for_status()
        client.post("/settlements/import", content=(FIXTURES / "settlement_batch_001.csv").read_bytes(),
                    headers={"Content-Type": "text/csv"}).raise_for_status()
        summary = client.post("/batches/batch_001/reconcile").raise_for_status().json()
        path = "/runs/" + summary["run_id"]
        details = client.get(path + "/exceptions").raise_for_status().json()
        assert summary["difference_paise"] == -3000 and len(details) == 1
        assert details[0]["transaction_ref"] == "P-102"
        print(json.dumps({"summary": summary, "exceptions": details}, indent=2))
        print("Open http://localhost:8000" + path + "/exceptions")

if __name__ == "__main__":
    main()
