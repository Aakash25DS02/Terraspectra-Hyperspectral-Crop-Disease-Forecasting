
import logging
import os
from pathlib import Path
from threading import Lock

from ml.inference.inference_service import InferenceService
from ml.inference.model_loader import DEFAULT_CHECKPOINT


logger = logging.getLogger(__name__)

MODEL_NAME = "hybrid_cnn_vit"

SUPPORTED_MODELS = [
    "3d_cnn",
    "vision_transformer",
]

_service = None
_service_lock = Lock()
_prediction_lock = Lock()


def get_checkpoint_path():
    return Path(
        os.environ.get(
            "TERRASPECTRA_CHECKPOINT",
            str(DEFAULT_CHECKPOINT)
        )
    ).expanduser().resolve()


def get_inference_service():
    global _service

    with _service_lock:
        if _service is None:
            checkpoint_path = get_checkpoint_path()

            if not checkpoint_path.is_file():
                raise FileNotFoundError(
                    "Trained model checkpoint is unavailable"
                )

            _service = InferenceService(
                checkpoint_path=checkpoint_path
            )

            logger.info(
                "TerraSpectra inference model loaded"
            )

        return _service


def get_prediction_status():
    """
    Check whether the trained hybrid prediction model is ready.
    """

    try:
        service = get_inference_service()

    except FileNotFoundError:
        return {
            "status": "checkpoint_missing",
            "prediction_available": False,
            "supported_models": [MODEL_NAME],
            "message": "Trained checkpoint is unavailable."
        }

    except Exception:
        logger.exception("Model initialization failed")

        return {
            "status": "model_load_failed",
            "prediction_available": False,
            "supported_models": [MODEL_NAME],
            "message": "Unable to initialize trained model."
        }

    predictor = service.predictor
    checkpoint = predictor.checkpoint

    return {
        "status": "ready",
        "prediction_available": True,
        "supported_models": [MODEL_NAME],
        "model": MODEL_NAME,
        "crop": "Wheat",
        "checkpoint": predictor.checkpoint_path.name,
        "device": str(predictor.device),
        "classes": list(predictor.class_names),
        "validation_accuracy": float(
            checkpoint["val_accuracy"]
        ),
        "input_specification": {
            "format": "TIFF",
            "height": int(checkpoint["patch_size"]),
            "width": int(checkpoint["patch_size"]),
            "spectral_bands": int(
                checkpoint["num_bands"]
            ),
            "normalization": checkpoint["normalization"]
        },
        "confidence_calibrated": False,
        "message": "Trained prediction model is ready."
    }


def validate_model_name(model_name: str):
    """
    Check whether the requested model name is supported
    by the legacy prediction validation endpoint.
    """

    if model_name not in SUPPORTED_MODELS:
        return {
            "valid": False,
            "error": "unsupported_model",
            "message": (
                f"Unsupported model '{model_name}'. "
                f"Supported models are: {', '.join(SUPPORTED_MODELS)}."
            ),
        }

    return {
        "valid": True,
        "message": "Model name is supported.",
    }


def validate_dataset_reference(dataset_reference: str):
    """
    Check whether a dataset reference has been provided.

    This checks the reference format only.
    It does not confirm that a real dataset sample exists.
    """

    if not dataset_reference or not dataset_reference.strip():
        return {
            "valid": False,
            "error": "missing_dataset_reference",
            "message": "A valid dataset reference is required.",
        }

    return {
        "valid": True,
        "message": "Dataset reference format is valid.",
    }


def predict_image(image_path):
    """
    Run hybrid CNN-ViT prediction on one hyperspectral image.
    """

    service = get_inference_service()

    with _prediction_lock:
        return service.predict(image_path)


def predict_spatial_image(image_path, output_dir, overlap=16):
    """
    Run tiled spatial prediction on a hyperspectral raster.
    """

    from ml.inference.tiled_inference import TiledInferenceEngine
    from ml.inference.spatial_inference import predict_raster

    service = get_inference_service()

    with _prediction_lock:
        engine = TiledInferenceEngine(service=service)

        return predict_raster(
            image_path,
            output_dir,
            overlap=overlap,
            engine=engine
        )
