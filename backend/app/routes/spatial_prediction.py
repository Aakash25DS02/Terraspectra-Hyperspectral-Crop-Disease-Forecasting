import io
import json
import logging
import zipfile

from pathlib import Path
from threading import Lock

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import Response

from backend.app.routes.prediction import error_response

from backend.app.services.prediction_service import (
    get_inference_service,
    predict_spatial_image
)

from backend.app.services.spatial_upload_service import (
    prepare_spatial_upload
)

from backend.app.services.upload_service import (
    UploadValidationError
)

from rasterio.errors import RasterioIOError


logger = logging.getLogger(__name__)

router = APIRouter()

_spatial_request_lock = Lock()


@router.post(
    "/api/v1/predict/spatial",
    tags=["Spatial ML Prediction"]
)
def predict_spatial(
    file: UploadFile | None = File(default=None),
    overlap: int = Form(default=16)
):

    if file is None:

        return error_response(
            "MISSING_FILE",
            "Please upload a hyperspectral TIFF.",
            422
        )

    acquired = False

    try:

        if not 0 <= overlap <= 16:

            return error_response(
                "INVALID_OVERLAP",
                "Overlap must be between 0 and 16.",
                422
            )

        acquired = _spatial_request_lock.acquire(
            blocking=False
        )

        if not acquired:

            return error_response(
                "SPATIAL_BUSY",
                "Another spatial prediction is running.",
                503
            )

        with prepare_spatial_upload(file) as paths:

            image_path, output_dir = paths

            try:

                get_inference_service()

            except Exception:

                logger.exception("Model initialization failed")

                return error_response(
                    "MODEL_UNAVAILABLE",
                    "Trained model is unavailable.",
                    503
                )

            result = predict_spatial_image(
                image_path,
                output_dir,
                overlap=overlap
            )

            outputs = result.pop("outputs")

            result.update({
                "success": True,
                "schema_version": "1.0",
                "crop": "Wheat",
                "model": "hybrid_cnn_vit",
                "classes": ["Healthy", "Rust", "Other"],
                "confidence_calibrated": False,
                "prediction_type": "patch_level_classification",
                "overlap": overlap,
                "outputs": {
                    name: Path(path).name
                    for name, path in outputs.items()
                }
            })

            buffer = io.BytesIO()

            with zipfile.ZipFile(
                buffer,
                mode="w",
                compression=zipfile.ZIP_DEFLATED
            ) as archive:

                for path in outputs.values():

                    archive.write(
                        path,
                        arcname=Path(path).name
                    )

                archive.writestr(
                    "metadata.json",
                    json.dumps(result, indent=2)
                )

            return Response(
                content=buffer.getvalue(),
                media_type="application/zip",
                headers={
                    "Content-Disposition":
                    'attachment; filename="terraspectra_prediction.zip"'
                }
            )

    except UploadValidationError as exc:

        return error_response(
            exc.code,
            exc.message,
            exc.status_code
        )

    except (ValueError, RasterioIOError):

        return error_response(
            "INVALID_INPUT",
            "Raster data is incompatible with the model.",
            422
        )

    except Exception:

        logger.exception("Spatial prediction failed")

        return error_response(
            "SPATIAL_PREDICTION_FAILED",
            "Unable to complete spatial prediction.",
            500
        )

    finally:

        if acquired:
            _spatial_request_lock.release()

        file.file.close()
