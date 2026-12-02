from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import documents, history, verify

app = FastAPI(title="ProofMark")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(verify.router)
app.include_router(history.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
