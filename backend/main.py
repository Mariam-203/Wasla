from backend.api.lots import router as lots_router
from fastapi import FastAPI
from backend.api.recommendations import router as recommendations_router
from backend.api.forecast import router as forecast_router

app = FastAPI(
    title="WASLA API",
    description="AI-powered Agricultural Supply Chain Intelligence Platform",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to WASLA API",
        "project": "Agricultural Supply Chain Intelligence",
        "status": "Running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(recommendations_router, tags=["Recommendations"])
app.include_router(lots_router, tags=["Lot Management"])
app.include_router(forecast_router)
