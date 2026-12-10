import logging

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import JSONResponse

from backend.app.services.prediction_service import (
    get_inference_service,
    predict_image
)

from backend.app.services.upload_service import (
    prepare_uploaded_image,
    UploadValidationError
)

from ml.inference.inference_service import (
    InferenceService
)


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

            try:
                get_inference_service()

            except Exception:

                logger.exception(
                    "Model initialization failed"
                )

                return error_response(
                    "MODEL_UNAVAILABLE",
                    "Trained prediction model is unavailable.",
                    503
                )

            result = predict_image(image_path)

        if not result["success"]:

            return JSONResponse(
                status_code=422,
                content=result
            )

        return result

    except UploadValidationError as exc:

        return error_response(
            exc.code,
            exc.message,
            exc.status_code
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
