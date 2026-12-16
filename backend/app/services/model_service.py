from backend.app.services.prediction_service import (
    MODEL_NAME,
    get_checkpoint_path,
    get_prediction_status
)


def get_model_status():
    """
    Report checkpoint availability and actual inference readiness.
    """

    checkpoint_path = get_checkpoint_path()

    checkpoint_available = checkpoint_path.is_file()

    prediction = get_prediction_status()

    inference_ready = prediction["prediction_available"]

    models = {
        MODEL_NAME: {
            "filename": checkpoint_path.name,
            "available": checkpoint_available,
            "status": (
                "checkpoint_available"
                if checkpoint_available
                else "awaiting_model_files"
            ),
            "inference_ready": inference_ready,
            "architecture": MODEL_NAME,
            "crop": "Wheat",
            "validation_accuracy": prediction.get(
                "validation_accuracy"
            ),
            "device": prediction.get("device"),
            "classes": prediction.get("classes", []),
        }
    }

    return {
        "status": (
            "checkpoints_available"
            if checkpoint_available
            else "pending"
        ),
        "model_directory": str(checkpoint_path.parent),
        "models": models,
        "prediction_available": inference_ready,
        "inference_status": prediction["status"],
        "device": prediction.get("device"),
        "input_specification": prediction.get(
            "input_specification"
        ),
        "message": prediction["message"],
    }


if __name__ == "__main__":
    import json

    print(
        json.dumps(
            get_model_status(),
            indent=4,
            allow_nan=False
        )
    )
