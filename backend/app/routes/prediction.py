import os
from pathlib import Path

import httpx
import rasterio
from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app.services.upload_service import (
    prepare_uploaded_image,
    UploadValidationError,
)


router = APIRouter(tags=["Prediction"])

ML_API_URL = os.getenv(
    "TERRASPECTRA_ML_API_URL",
    "http://127.0.0.1:8001",
).rstrip("/")


@router.post("/api/v1/upload/validate")
def validate_hyperspectral_upload(
    file: UploadFile = File(...),
):
    """Validate an uploaded hyperspectral TIFF without running inference."""

    try:
        with prepare_uploaded_image(file) as image_path:
            with rasterio.open(image_path) as dataset:
                image_information = {
                    "width": dataset.width,
                    "height": dataset.height,
                    "spectral_bands": dataset.count,
                    "pixel_type": dataset.dtypes[0],
                    "format": dataset.driver,
                }

        return {
            "status": "success",
            "valid": True,
            "filename": Path(file.filename or "upload.tif").name,
            "image": image_information,
            "prediction_status": "not_run",
            "message": (
                "Hyperspectral image passed upload validation. "
                "Disease prediction is available through the prediction endpoint."
            ),
        }

    except UploadValidationError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail={
                "code": error.code,
                "message": error.message,
            },
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail={
                "code": "UPLOAD_PROCESSING_FAILED",
                "message": "Unable to process the uploaded image.",
            },
        ) from error

    finally:
        file.file.close()


@router.post("/api/v1/predict")
def predict_hyperspectral_image(
    file: UploadFile = File(...),
):
    """Validate a Wheat hyperspectral TIFF and forward it to the ML API."""

    try:
        with prepare_uploaded_image(file) as image_path:
            original_filename = Path(
                file.filename or "upload.tif"
            ).name

            try:
                with httpx.Client(timeout=120.0) as client:
                    with image_path.open("rb") as image_file:
                        response = client.post(
                            f"{ML_API_URL}/api/v1/predict",
                            files={
                                "file": (
                                    original_filename,
                                    image_file,
                                    "image/tiff",
                                )
                            },
                        )

                response.raise_for_status()

                try:
                    return response.json()
                except ValueError as error:
                    raise HTTPException(
                        status_code=502,
                        detail={
                            "code": "INVALID_ML_RESPONSE",
                            "message": "The ML inference service returned an invalid response.",
                      },
                    ) from error

            except httpx.RequestError as error:
                raise HTTPException(
                    status_code=503,
                    detail={
                        "code": "ML_SERVICE_UNAVAILABLE",
                        "message": (
                            "The ML inference service is unavailable. "
                            "Please try again later."
                        ),
                    },
                ) from error

            except httpx.HTTPStatusError as error:
                raise HTTPException(
                    status_code=502,
                    detail={
                        "code": "ML_SERVICE_ERROR",
                        "message": (
                            "The ML inference service returned an unsuccessful response."
                        ),
                    },
                ) from error

    except UploadValidationError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail={
                "code": error.code,
                "message": error.message,
            },
        ) from error

    finally:
        file.file.close()
