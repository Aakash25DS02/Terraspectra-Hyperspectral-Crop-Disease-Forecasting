# TerraSpectra - Prediction API Integration Guide

## 1. Backend Configuration

- Backend URL: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- Frontend origin: http://localhost:5173
- API version: 1.2.0
- Prediction response schema: 1.0

Start from the project root:

    python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

Frontend environment variable:

    VITE_API_BASE_URL=http://localhost:8000

## 2. Trained Model

- Architecture: Hybrid CNN-ViT
- Crop: Wheat
- Classes: Healthy, Rust, Other
- Validation accuracy: 66.09%
- Macro F1-score: 0.6461
- Correct validation predictions: 76/115
- Parameters: 1,236,483
- Best checkpoint epoch: 8
- Normalization: Per-band
- Confidence: Uncalibrated softmax probabilities

## 3. Checkpoint

Default path:

    checkpoints/real/hybrid_wheat_regularized_20epochs_best.pth

Optional environment variable:

    TERRASPECTRA_CHECKPOINT=/absolute/path/to/checkpoint.pth

SHA-256:

    8a844bed5df6fd49be9f4ae1fca595a9c0eb8be116d58c4d73d90154dc13c3ca

The checkpoint must be delivered separately from Git.

## 4. Prediction Endpoint

- Method: POST
- Endpoint: /api/v1/predict
- Content type: multipart/form-data
- Upload field: file
- Maximum upload size: 5 MiB
- Supported extensions: .tif and .tiff
- Image dimensions: 32 x 32
- Spectral bands: 125 or 126
- Pixel type: uint16

For 126-band images, the final band must contain only
65535 and is discarded during preprocessing.

Compatible spectral band ordering and sensor characteristics
are required. Ordinary RGB images are unsupported.

Example request:

    curl -X POST http://localhost:8000/api/v1/predict -F "file=@sample.tif"

## 5. Successful Response

HTTP 200. Illustrative example:

    {
        "success": true,
        "schema_version": "1.0",
        "data": {
            "image_name": "sample.tif",
            "crop": "Wheat",
            "predicted_class": "Healthy",
            "class_id": 0,
            "confidence": 0.50,
            "confidence_percentage": 50.0,
            "class_probabilities": {
                "Healthy": 0.50,
                "Rust": 0.30,
                "Other": 0.20
            },
            "confidence_calibrated": false
        },
        "model": {
            "architecture": "hybrid_cnn_vit",
            "checkpoint": "hybrid_wheat_regularized_20epochs_best.pth",
            "validation_accuracy": 0.6608695652173913,
            "spectral_bands": 125,
            "device": "mps"
        },
        "processing_time_ms": 20.0,
        "error": null
    }

Example probabilities and latency are hypothetical.
Actual results depend on the input and runtime environment.

## 6. Error Response

HTTP 422 example:

    {
        "success": false,
        "schema_version": "1.0",
        "data": null,
        "model": null,
        "processing_time_ms": null,
        "error": {
            "code": "MISSING_FILE",
            "message": "Please upload a hyperspectral TIFF image."
        }
    }

| HTTP Status | Error Code |
|---|---|
| 400 | EMPTY_FILE |
| 413 | FILE_TOO_LARGE |
| 415 | UNSUPPORTED_FORMAT |
| 415 | INVALID_FORMAT |
| 422 | MISSING_FILE |
| 422 | INVALID_IMAGE |
| 422 | INVALID_DIMENSIONS |
| 422 | INVALID_SPECTRAL_BANDS |
| 422 | INVALID_PIXEL_TYPE |
| 422 | INVALID_INPUT |
| 422 | FILE_NOT_FOUND |
| 503 | MODEL_UNAVAILABLE |
| 500 | PREDICTION_FAILED |

Framework-level malformed requests may return a different
FastAPI validation error structure.

## 7. React Integration

Suggested function for the existing frontend API service:

    export async function predictCropDisease(file) {
      const formData = new FormData()
      formData.append('file', file)

      const response = await fetch(
        `${API_BASE_URL}/api/v1/predict`,
        {
          method: 'POST',
          body: formData
        }
      )

      const result = await response.json()

      if (!response.ok || !result.success) {
        throw new Error(
          result.error?.message ||
          `Prediction failed (HTTP ${response.status})`
        )
      }

      return result
    }

Reuse the existing API_BASE_URL declaration.
Do not manually set the multipart Content-Type header.

Frontend display fields:

- Predicted class: result.data.predicted_class
- Confidence: result.data.confidence_percentage
- Probabilities: result.data.class_probabilities
- Crop: result.data.crop
- Architecture: result.model.architecture
- Accuracy: result.model.validation_accuracy * 100
- Processing time: result.processing_time_ms

Class mapping: 0 Healthy, 1 Rust, 2 Other.

## 8. Status Endpoints

- GET /health
- GET /api/v1/dashboard/summary
- GET /api/v1/model/status
- GET /api/v1/system/readiness
- GET /api/v1/prediction/status

Use prediction_available or ml_inference_configured
to determine whether inference is ready.

The model status key is models.hybrid_cnn_vit.
The frontend must not assume separate CNN and ViT models.

Checkpoint existence alone does not guarantee readiness.

## 9. Dataset Distinction

Synthetic analytics dataset:

- 500 samples
- 64 x 64 images
- 100 spectral bands
- 5 classes

Real wheat inference dataset:

- 575 usable labeled samples
- 460 training samples
- 115 validation samples
- 32 x 32 images
- 125 usable spectral bands
- 3 classes

The dashboard diseases_detected field is a legacy
placeholder, not a measured disease count.

## 10. Limitations and Pending Integration

- Wheat classification only.
- No independent labeled test-set evaluation.
- Validation data was used for model selection.
- Plant-level and acquisition-level leakage are not ruled out.
- Confidence probabilities are not calibrated.
- Temporal forecasting is not implemented.
- Prediction persistence is not implemented.
- GIS mapping requires valid georeferencing.
- Production security and concurrency remain unverified.
- Upload limits are enforced after multipart parsing.
- React browser integration remains pending.
- Checkpoint delivery and team deployment remain pending.
