
from pathlib import Path

import rasterio
from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app.services.upload_service import (
    prepare_uploaded_image,
    UploadValidationError,
)


router = APIRouter(tags=["Prediction"])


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
                "Disease prediction is not yet configured."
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
