from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Strategic Sourcing & Supplier Management")

WWWROOT = Path(__file__).parent / "wwwroot"


@app.get("/health/live")
def health_live():
    return PlainTextResponse("Healthy")


@app.get("/api/v1/platform")
def get_platform():
    return {
        "product": "Strategic Sourcing & Supplier Management",
        "phase": "P00",
        "profile": "foundation",
        "version": "0.1.0",
    }


app.mount("/", StaticFiles(directory=WWWROOT, html=True), name="static")
