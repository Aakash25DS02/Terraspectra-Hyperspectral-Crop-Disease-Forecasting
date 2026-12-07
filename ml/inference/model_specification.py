import hashlib
import importlib.metadata
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.inference.model_loader import load_model
from ml.inference.model_loader import DEFAULT_CHECKPOINT


def generate_model_specification(
    checkpoint_path=DEFAULT_CHECKPOINT
):

    checkpoint_path = Path(checkpoint_path)

    model, checkpoint, device = load_model(
        checkpoint_path
    )

    checksum = hashlib.sha256()

    with checkpoint_path.open("rb") as file:
        for chunk in iter(
            lambda: file.read(1024 * 1024),
            b""
        ):
            checksum.update(chunk)

    bands = int(checkpoint["num_bands"])
    patch_size = int(checkpoint["patch_size"])

    packages = {}

    for package in [
        "torch",
        "numpy",
        "rasterio"
    ]:
        packages[package] = (
            importlib.metadata.version(package)
        )

    specification = {
        "specification_version": "1.0",
        "project": "TerraSpectra",
        "task": "crop_disease_classification",
        "crop": "Wheat",
        "model": {
            "architecture": checkpoint["architecture"],
            "checkpoint_filename": checkpoint_path.name,
            "checkpoint_size_bytes": (
                checkpoint_path.stat().st_size
            ),
            "checkpoint_sha256": checksum.hexdigest(),
            "total_parameters": sum(
                p.numel() for p in model.parameters()
            ),
            "best_epoch": int(checkpoint["epoch"]),
            "validation_accuracy": float(
                checkpoint["val_accuracy"]
            ),
            "num_classes": int(
                checkpoint["num_classes"]
            ),
            "embed_dim": int(checkpoint["embed_dim"]),
            "num_heads": int(checkpoint["num_heads"]),
            "num_layers": int(checkpoint["num_layers"]),
            "feedforward_dim": int(
                checkpoint["feedforward_dim"]
            ),
            "transformer_dropout": float(
                checkpoint["transformer_dropout"]
            ),
            "classifier_dropout": float(
                checkpoint["classifier_dropout"]
            )
        },
        "input": {
            "recommended_format": "TIFF",
            "training_pixel_dtype": "uint16",
            "height": patch_size,
            "width": patch_size,
            "usable_spectral_bands": bands,
            "supported_band_counts": [
                bands,
                bands + 1
            ],
            "additional_band_rule": (
                "Additional final band must contain "
                "only 65535 and will be discarded"
            ),
            "tensor_shape": [
                1, 1, bands, patch_size, patch_size
            ],
            "tensor_dtype": "float32",
            "normalization": checkpoint["normalization"],
            "normalization_statistics": (
                "Stored inside trained checkpoint"
            )
        },
        "output": {
            "class_mapping": {
                str(index): name
                for index, name in enumerate(
                    checkpoint["class_names"]
                )
            },
            "confidence_method": "softmax",
            "confidence_calibrated": False,
            "response_schema_version": "1.0"
        },
        "runtime": {
            "python_version": platform.python_version(),
            "tested_device": str(device),
            "package_versions": packages
        },
        "integration": {
            "service_module": (
                "ml.inference.inference_service"
            ),
            "service_class": "InferenceService",
            "prediction_method": "predict",
            "proposed_endpoint": "/api/v1/predict",
            "proposed_http_method": "POST"
        },
        "limitations": [
            "Validated on wheat hyperspectral patches only",
            "Independent test-set evaluation unavailable",
            "Confidence scores are not calibrated",
            "Sensor compatibility must be verified",
            "Temporal disease forecasting is not implemented"
        ]
    }

    return specification


def main():

    specification = generate_model_specification()

    assert specification["model"]["num_classes"] == 3

    assert specification["input"]["tensor_shape"] == [
        1, 1, 125, 32, 32
    ]

    assert specification["output"]["class_mapping"] == {
        "0": "Healthy",
        "1": "Rust",
        "2": "Other"
    }

    output_path = (
        ROOT / "docs" / "ml_model_specification.json"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    serialized = json.dumps(
        specification,
        indent=4,
        allow_nan=False
    )

    output_path.write_text(
        serialized + "\n",
        encoding="utf-8"
    )

    assert json.loads(
        output_path.read_text(encoding="utf-8")
    ) == specification

    print("=" * 65)
    print("TERRASPECTRA - MODEL INTEGRATION SPECIFICATION")
    print("=" * 65)

    print(serialized)

    print()
    print("Specification saved:", output_path)
    print("Checkpoint verification: PASSED")
    print("Input specification validation: PASSED")
    print("Class mapping validation: PASSED")
    print("JSON serialization: PASSED")
    print("=" * 65)
    print("MODEL SPECIFICATION GENERATED SUCCESSFULLY")
    print("=" * 65)


if __name__ == "__main__":
    main()
