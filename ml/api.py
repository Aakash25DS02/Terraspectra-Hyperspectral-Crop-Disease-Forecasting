import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile

from ml.inference.inference_service import InferenceService

app = FastAPI(
    title="TerraSpectra ML API",
    description="Wheat hyperspectral image inference service",
    version="1.0.0",
)

inference_service = None
MAX_UPLOAD_SIZE = 5 * 1024 * 1024


@app.on_event("startup")
def load_inference_model():
    global inference_service
    inference_service = InferenceService()


@app.get("/health")
def health_check():
    if inference_service is None:
        raise HTTPException(status_code=503, detail="ML model is not loaded")

    return {
        "status": "healthy",
        "model_available": True,
        "crop": "Wheat",
        "architecture": "hybrid_cnn_vit",
        "classes": ["Healthy", "Rust", "Other"],
    }


@app.post("/api/v1/predict")
async def predict_hyperspectral_image(file: UploadFile = File(...)):
    if inference_service is None:
        raise HTTPException(status_code=503, detail="ML model is not loaded")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".tif", ".tiff"}:
        raise HTTPException(
            status_code=400,
            detail="Only .tif and .tiff files are supported",
        )

    temporary_path = None

    try:
        file_descriptor, temporary_path = tempfile.mkstemp(suffix=suffix)

        total_size = 0
        with os.fdopen(file_descriptor, "wb") as temporary_file:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break

                total_size += len(chunk)
                if total_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="Uploaded file exceeds the 5 MB limit",
                    )

                temporary_file.write(chunk)

        if total_size == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        result = inference_service.predict(temporary_path)
        return result

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An internal error occurred during hyperspectral inference.",
        )
    finally:
        await file.close()
        if temporary_path and os.path.exists(temporary_path):
            os.remove(temporary_path)
