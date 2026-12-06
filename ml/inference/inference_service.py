import argparse
import csv
import json
import sys
import time
from pathlib import Path

from rasterio.errors import RasterioIOError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.inference.predict import HyperspectralPredictor
from ml.inference.model_loader import DEFAULT_CHECKPOINT


class InferenceService:

    def __init__(self, checkpoint_path=DEFAULT_CHECKPOINT):

        self.predictor = HyperspectralPredictor(
            checkpoint_path=checkpoint_path
        )

    def predict(self, image_path):

        start = time.perf_counter()

        try:

            result = self.predictor.predict(image_path)

        except FileNotFoundError:

            return self.error_response(
                "FILE_NOT_FOUND",
                "Input image was not found"
            )

        except RasterioIOError:

            return self.error_response(
                "INVALID_IMAGE",
                "Unable to read the hyperspectral image"
            )

        except ValueError:

            return self.error_response(
                "INVALID_INPUT",
                "Image or preprocessing metadata is invalid"
            )

        elapsed_ms = (
            time.perf_counter() - start
        ) * 1000

        response = {
            "success": True,
            "schema_version": "1.0",
            "data": {
                "image_name": result["image_name"],
                "crop": "Wheat",
                "predicted_class": result["predicted_class"],
                "class_id": result["class_id"],
                "confidence": result["confidence"],
                "confidence_percentage": (
                    result["confidence_percentage"]
                ),
                "class_probabilities": (
                    result["class_probabilities"]
                ),
                "confidence_calibrated": (
                    result["confidence_calibrated"]
                )
            },
            "model": {
                "architecture": "hybrid_cnn_vit",
                "checkpoint": (
                    self.predictor.checkpoint_path.name
                ),
                "validation_accuracy": float(
                    self.predictor.checkpoint["val_accuracy"]
                ),
                "spectral_bands": int(
                    self.predictor.checkpoint["num_bands"]
                ),
                "device": str(self.predictor.device)
            },
            "processing_time_ms": round(elapsed_ms, 3),
            "error": None
        }

        return response

    @staticmethod
    def error_response(code, message):

        return {
            "success": False,
            "schema_version": "1.0",
            "data": None,
            "model": None,
            "processing_time_ms": None,
            "error": {
                "code": code,
                "message": message
            }
        }


def main():

    parser = argparse.ArgumentParser(
        description="TerraSpectra inference service"
    )

    parser.add_argument(
        "--image",
        type=Path,
        default=None
    )

    parser.add_argument(
        "--checkpoint",
        type=Path,
        default=DEFAULT_CHECKPOINT
    )

    args = parser.parse_args()

    service = InferenceService(
        checkpoint_path=args.checkpoint
    )

    if args.image is not None:

        response = service.predict(args.image)

        print(json.dumps(
            response,
            indent=4,
            allow_nan=False
        ))

        return

    manifest = (
        ROOT / "data" / "real" / "kaggle_2026"
        / "val_manifest.csv"
    )

    with manifest.open(newline="") as file:
        sample = next(csv.DictReader(file))

    image_path = ROOT / sample["filepath"]

    print("=" * 65)
    print("TERRASPECTRA - BACKEND INFERENCE SERVICE")
    print("=" * 65)

    response = service.predict(image_path)

    print(json.dumps(
        response,
        indent=4,
        allow_nan=False
    ))

    assert response["success"] is True
    assert response["error"] is None
    assert response["data"]["crop"] == "Wheat"

    assert response["data"]["confidence_calibrated"] is False

    assert abs(
        sum(
            response["data"]["class_probabilities"].values()
        ) - 1.0
    ) < 1e-6

    serialized = json.dumps(
        response,
        allow_nan=False
    )

    assert json.loads(serialized) == response

    missing_path = (
        ROOT / "data" / "nonexistent_test_image.tif"
    )

    error = service.predict(missing_path)

    print()
    print("ERROR RESPONSE TEST")
    print(json.dumps(error, indent=4))

    assert error["success"] is False
    assert error["data"] is None
    assert error["error"]["code"] == "FILE_NOT_FOUND"

    print()
    print("Successful prediction response: PASSED")
    print("JSON serialization: PASSED")
    print("Probability validation: PASSED")
    print("Error response handling: PASSED")
    print("=" * 65)
    print("BACKEND INFERENCE SERVICE TESTS PASSED")
    print("=" * 65)


if __name__ == "__main__":
    main()
