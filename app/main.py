from fastapi import FastAPI

app = FastAPI(title="Marketplace Payment Reconciliation")

@app.get("/health")
def health():
    return {"status": "ok"}
