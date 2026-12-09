import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.lots import router as lots_router
from backend.api.recommendations import router as recommendations_router
from backend.api.forecast import router as forecast_router


app = FastAPI(
    title="WASLA API",
    description="AI-powered Agricultural Supply Chain Intelligence Platform",
    version="1.0.0"
)

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

frontend_url = os.getenv("FRONTEND_URL", "")

if frontend_url:
    allowed_origins.extend(
        origin.strip().rstrip("/")
        for origin in frontend_url.split(",")
        if origin.strip()
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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