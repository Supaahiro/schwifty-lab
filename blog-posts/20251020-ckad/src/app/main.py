from pathlib import Path
from fastapi import FastAPI
import json
import uvicorn

app = FastAPI()
METADATA_FILE = Path(__file__).parent / "metadata.json"

def load_metadata():
    try:
        with open(METADATA_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"version": "unknown", "build": "n/a", "commit": "n/a"}

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/version")
async def version():
    return load_metadata()

if __name__ == "__main__":
    uvicorn.run("main:app", port=8000, reload=True)