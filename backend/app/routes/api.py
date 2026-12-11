
from fastapi import APIRouter, HTTPException

from ml.preprocessing.dataset_loader import get_dataset_info

from backend.app.services.model_service import get_model_status
from backend.app.services.dataset_validation_service import validate_dataset
from backend.app.services.prediction_service import (
    get_prediction_status,
    validate_model_name,
    validate_dataset_reference,
)
from backend.app.schemas.prediction_schema import PredictionRequest

router = APIRouter()


def get_dataset_info_safely():
    """Retrieve dataset information with controlled error handling."""

    try:
        return get_dataset_info()

    except (OSError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Dataset is unavailable or could not be read.",
        ) from exc


@router.get("/")
def home():
    return {
        "message": "Welcome to TerraSpectra API",
        "project": "Hyperspectral Crop Disease Forecasting",
        "status": "running",
    }


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "TerraSpectra Backend",
    }


@router.get("/api/v1/dashboard/summary")
def dashboard_summary():
    dataset = get_dataset_info_safely()

    return {
        "project": "TerraSpectra",
        "dataset_status": "available",
        "model_status": "integration_pending",
        "total_samples": dataset["total_samples"],
        "spectral_bands": dataset["spectral_bands"],
        "number_of_classes": len(dataset["classes"]),
        "diseases_detected": 0,
        "message": (
            "Dataset loaded successfully. "
            "ML model integration is pending."
        ),
    }


@router.get("/api/v1/dataset/info")
def dataset_information():
    return {
        "status": "success",
        "dataset": get_dataset_info_safely(),
    }


@router.get("/api/v1/dataset/validate")
def dataset_validation():
    return validate_dataset()


@router.get("/api/v1/model/status")
def model_status():
    model_information = get_model_status()

    return {
        **model_information,
        "framework": "PyTorch",
        "framework_version": "2.15.0",
        "device": "cpu",
        "input_specification": "awaiting_final_confirmation",
        "message": (
            "Model checkpoint availability checked successfully. "
            "Trained model loading and inference are not yet configured."
        ),
    }


@router.get("/api/v1/system/readiness")
def system_readiness():
    dataset = validate_dataset()
    models = get_model_status()

    return {
        "api_ready": True,
        "dataset_ready": dataset.get("valid", False),
        "model_checkpoints_available": (
            models.get("status") == "checkpoints_available"
        ),
        "ml_inference_configured": False,
        "message": (
            "Backend is running. ML model integration is pending."
        ),
    }


@router.get("/api/v1/dataset/statistics")
def dataset_statistics():
    dataset = get_dataset_info_safely()

    total_samples = dataset["total_samples"]

    class_statistics = {
        class_name: {
            "samples": count,
            "percentage": round(
                (count / total_samples) * 100, 2
            ) if total_samples else 0,
        }
        for class_name, count in dataset["class_distribution"].items()
    }

    return {
        "status": "success",
        "total_samples": total_samples,
        "image_dimensions": {
            "height": dataset["image_height"],
            "width": dataset["image_width"],
        },
        "spectral_bands": dataset["spectral_bands"],
        "number_of_classes": len(dataset["classes"]),
        "class_statistics": class_statistics,
    }


@router.get("/api/v1/dataset/class-analysis")
def dataset_class_analysis():
    dataset = get_dataset_info_safely()

    distribution = dataset["class_distribution"]

    if not distribution:
        raise HTTPException(
            status_code=503,
            detail="Dataset class distribution is unavailable.",
        )

    largest_class = max(distribution, key=distribution.get)
    smallest_class = min(distribution, key=distribution.get)

    largest_count = distribution[largest_class]
    smallest_count = distribution[smallest_class]

    is_imbalanced = (
        smallest_count == 0
        or largest_count > 2 * smallest_count
    )

    return {
        "status": "success",
        "total_samples": dataset["total_samples"],
        "number_of_classes": len(distribution),
        "largest_class": {
            "name": largest_class,
            "samples": largest_count,
        },
        "smallest_class": {
            "name": smallest_class,
            "samples": smallest_count,
        },
        "class_imbalance": {
            "is_imbalanced": is_imbalanced,
            "ratio": round(
                largest_count / smallest_count, 2
            ) if smallest_count else None,
            "message": (
                "Dataset appears imbalanced."
                if is_imbalanced
                else "No severe class imbalance detected."
            ),
        },
        "class_distribution": distribution,
    }


@router.get("/api/v1/dataset/quality-report")
def dataset_quality_report():
    """Return a summary of dataset numerical quality."""

    validation = validate_dataset()
    checks = validation.get("checks", {})

    passed_checks = sum(
        1 for result in checks.values() if result
    )

    failed_checks = sum(
        1 for result in checks.values() if not result
    )

    return {
        "status": validation["status"],
        "dataset_valid": validation["valid"],
        "total_checks": len(checks),
        "passed_checks": passed_checks,
        "failed_checks": failed_checks,
        "image_quality": validation["details"].get(
            "image_quality", {}
        ),
        "wavelength_quality": validation["details"].get(
            "wavelength_quality", {}
        ),
        "errors": validation["errors"],
    }


@router.get("/api/v1/prediction/status")
def prediction_status():
    """Check whether ML prediction is configured."""

    return get_prediction_status()


@router.post("/api/v1/prediction/validate")
def validate_prediction_request(request: PredictionRequest):
    """
    Validate prediction request details.

    This endpoint validates request structure only.
    It does not perform ML inference.
    """

    return {
        "status": "valid",
        "request_valid": True,
        "model_name": request.model_name,
        "sample_id": request.sample_id,
        "dataset_reference": request.dataset_reference,
        "message": (
            "Prediction request structure validated successfully. "
            "Actual ML inference is pending."
        ),
    }

@router.post("/api/v1/prediction/check")
def check_prediction_request(request: PredictionRequest):
    """
    Check model name and dataset reference before prediction.
    This endpoint does not perform ML inference.
    """

    model_result = validate_model_name(request.model_name)

    if not model_result["valid"]:
        raise HTTPException(
            status_code=400,
            detail=model_result["message"],
        )

    dataset_result = validate_dataset_reference(
        request.dataset_reference
    )

    if not dataset_result["valid"]:
        raise HTTPException(
            status_code=400,
            detail=dataset_result["message"],
        )

    return {
        "status": "valid",
        "request_valid": True,
        "model_name": request.model_name,
        "sample_id": request.sample_id,
        "dataset_reference": request.dataset_reference,
        "message": (
            "Prediction request checks passed. "
            "Actual ML inference is still pending."
        ),
    }
