
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.routes.api import router
from backend.app.routes.prediction import router as prediction_router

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

    ## ML Prediction
    - Trained Hybrid CNN-ViT model
    - Real wheat hyperspectral image classification
    - TIFF image upload and validation
    - Disease prediction with class probabilities
    - Structured prediction and error responses

    ## Important Notes
    Dataset analytics currently use synthetic data.

    Actual ML inference uses a trained wheat classification model
    supporting Healthy, Rust and Other classes.

    The model accepts 32 x 32 hyperspectral TIFF images with
    125 usable spectral bands.

    Model validation accuracy is 66.09%.
    Prediction confidence is not calibrated.
    Temporal disease forecasting is not yet implemented.
    """,
    version="1.2.0",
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

app.include_router(prediction_router)


from backend.app.routes.spatial_prediction import (
    router as spatial_prediction_router
)

app.include_router(spatial_prediction_router)
