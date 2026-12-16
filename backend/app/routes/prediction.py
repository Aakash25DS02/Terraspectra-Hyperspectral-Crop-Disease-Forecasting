
import logging

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse

from backend.app.services.prediction_service import predict_image

from backend.app.services.upload_service import (
    prepare_uploaded_image,
    UploadValidationError
)

from ml.inference.inference_service import InferenceService


logger = logging.getLogger(__name__)

router = APIRouter()


def error_response(code, message, status_code):

    return JSONResponse(
        status_code=status_code,
        content=InferenceService.error_response(
            code,
            message
        )
    )


@router.post(
    "/api/v1/predict",
    tags=["ML Prediction"]
)
def predict_crop_disease(
    file: UploadFile | None = File(default=None)
):

    if file is None:

        return error_response(
            "MISSING_FILE",
            "Please upload a hyperspectral TIFF image.",
            422
        )

    try:

        with prepare_uploaded_image(file) as image_path:

            # Model loading and prediction are handled
            # by the prediction service.
            result = predict_image(image_path)

        if not result["success"]:

            error_code = result["error"]["code"]

            status_code = (
                503
                if error_code in {
                    "MODEL_UNAVAILABLE",
                    "MODEL_LOAD_FAILED"
                }
                else 500
            )

            return JSONResponse(
                status_code=status_code,
                content=result
            )

        return result

    except UploadValidationError as exc:

        return error_response(
            exc.code,
            exc.message,
            exc.status_code
        )

    except FileNotFoundError:

        logger.exception("Trained model checkpoint is missing")

        return error_response(
            "MODEL_UNAVAILABLE",
            "Trained prediction model is unavailable.",
            503
        )

    except Exception:

        logger.exception("Prediction request failed")

        return error_response(
            "PREDICTION_FAILED",
            "Unable to complete prediction.",
            500
        )

    finally:

        file.file.close()
