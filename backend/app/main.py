
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.routes.api import router

app = FastAPI(
    title="TerraSpectra API",
    description="""
    # TerraSpectra – Hyperspectral Crop Disease Forecasting

    Backend API for the TerraSpectra agricultural intelligence platform.

    ## Main Features
    - Dataset information and validation
    - Hyperspectral image statistics
    - Crop disease class distribution analysis
    - Dataset numerical quality reports
    - ML model checkpoint status
    - Backend system readiness

    ## Important Note
    The current dataset is synthetic. Actual ML model inference
    is pending integration with the trained models.
    """,
    version="1.1.0",
    contact={
        "name": "TerraSpectra Development Team",
    },
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
