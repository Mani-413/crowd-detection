from fastapi import FastAPI
import uvicorn
from ai.crowd_analyzer import CrowdAnalyzer

app = FastAPI()

@app.get("/")
def read_root():
    return {"status": "ok", "message": "FastAPI is working!"}

if __name__ == "__main__":
    print("Starting test server on port 9000...")
    uvicorn.run(app, host="0.0.0.0", port=9000)
