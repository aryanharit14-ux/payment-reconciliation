from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.routes import events, settlements, reconciliation
from app.schemas import ImportConflict

app = FastAPI(title="Marketplace Payment Reconciliation")
app.include_router(events.router)
app.include_router(settlements.router)
app.include_router(reconciliation.router)

@app.exception_handler(ImportConflict)
async def handle_conflict(request: Request, exc: ImportConflict):
    return JSONResponse(status_code=409, content={"detail": str(exc)})

@app.get("/health")
def health():
    return {"status": "ok"}
