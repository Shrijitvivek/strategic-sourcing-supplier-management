from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

from app.reference_api import router as reference_router

app = FastAPI(title="Strategic Sourcing & Supplier Management")

app.include_router(reference_router)
from app.supplier_api import router as supplier_router
app.include_router(supplier_router)
from app.category_api import router as category_router
app.include_router(category_router)
from app.item_api import router as item_router
app.include_router(item_router)
from app.demand_api import router as demand_router
app.include_router(demand_router)

from app.organization_api import router as organization_router
app.include_router(organization_router)
from app.access_api import router as access_router
app.include_router(access_router)
from app.audit_api import router as audit_router
app.include_router(audit_router)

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


from app.documents_api import router as documents_router
app.include_router(documents_router)

app.mount("/", StaticFiles(directory=WWWROOT, html=True), name="static")
