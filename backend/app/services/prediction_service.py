
def get_prediction_status():
    """
    Report whether crop disease prediction is configured.

    Actual model inference will be implemented after
    receiving the trained models and preprocessing details.
    """

    return {
        "status": "not_configured",
        "prediction_available": False,
        "supported_models": [
            "3d_cnn",
            "vision_transformer",
        ],
        "message": (
            "Prediction service is prepared. "
            "Actual ML model integration is pending."
        ),
    }
