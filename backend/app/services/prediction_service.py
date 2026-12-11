
SUPPORTED_MODELS = [
    "3d_cnn",
    "vision_transformer",
]


def get_prediction_status():
    """
    Report whether crop disease prediction is configured.
    Actual ML inference is not yet available.
    """

    return {
        "status": "not_configured",
        "prediction_available": False,
        "supported_models": SUPPORTED_MODELS,
        "message": (
            "Prediction service is prepared. "
            "Actual ML model integration is pending."
        ),
    }


def validate_model_name(model_name: str):
    """
    Check whether the requested model name is supported.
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
