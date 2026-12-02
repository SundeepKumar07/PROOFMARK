from fastapi import FastAPI

app = FastAPI(title="ProofMark")

@app.get("/api/health")
def health():
    return {"status": "ok"}
