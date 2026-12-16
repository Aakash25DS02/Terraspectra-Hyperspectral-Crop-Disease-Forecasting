import argparse
import csv
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.inference.model_loader import (
    load_model,
    DEFAULT_CHECKPOINT
)
from ml.inference.preprocess import preprocess_image


class HyperspectralPredictor:

    def __init__(self, checkpoint_path=DEFAULT_CHECKPOINT):

        self.model, self.checkpoint, self.device = (
            load_model(checkpoint_path)
        )

        self.class_names = list(
            self.checkpoint["class_names"]
        )

        self.checkpoint_path = Path(checkpoint_path)

        if self.class_names != ["Healthy", "Rust", "Other"]:
            raise ValueError("Unexpected class configuration")

        if len(self.class_names) != self.checkpoint["num_classes"]:
            raise ValueError("Invalid class metadata")

    def predict(self, image_path):

        image_path = Path(image_path)

        tensor = preprocess_image(
            image_path,
            self.checkpoint
        )

        tensor = tensor.to(self.device)

        with torch.inference_mode():

            logits = self.model(tensor)

            expected_shape = (
                1,
                len(self.class_names)
            )

            if tuple(logits.shape) != expected_shape:
                raise RuntimeError("Invalid model output shape")

            if not torch.isfinite(logits).all():
                raise RuntimeError("Non-finite model output")

            probabilities = torch.softmax(
                logits,
                dim=1
            )[0].cpu()

        predicted_id = int(
            probabilities.argmax().item()
        )

        predicted_class = self.class_names[predicted_id]

        if not torch.isfinite(probabilities).all():
            raise RuntimeError("Invalid probabilities")

        if torch.any(probabilities < 0) or torch.any(probabilities > 1):
            raise RuntimeError("Probabilities outside valid range")

        if abs(probabilities.sum().item() - 1.0) > 1e-6:
            raise RuntimeError("Probabilities do not sum to one")

        confidence = float(
            probabilities[predicted_id].item()
        )

        class_probabilities = {
            name: float(probabilities[index].item())
            for index, name in enumerate(self.class_names)
        }

        result = {
            "image_name": image_path.name,
            "predicted_class": predicted_class,
            "class_id": predicted_id,
            "confidence": confidence,
            "confidence_percentage": confidence * 100,
            "class_probabilities": class_probabilities,
            "confidence_calibrated": False
        }

        return result


def main():

    parser = argparse.ArgumentParser(
        description="TerraSpectra hyperspectral prediction"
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

    predictor = HyperspectralPredictor(
        checkpoint_path=args.checkpoint
    )

    print("=" * 60)
    print("TERRASPECTRA - DISEASE PREDICTION PIPELINE")
    print("=" * 60)

    print("Device:", predictor.device)
    print("Model:", predictor.checkpoint_path.name)
    print("Classes:", predictor.class_names)
    print()

    if args.image is not None:

        result = predictor.predict(args.image)

        print("Image:", result["image_name"])
        print("Predicted class:", result["predicted_class"])
        print("Class ID:", result["class_id"])
        print(f"Confidence: {result['confidence_percentage']:.2f}%")
        print("Class probabilities:")
        for name, probability in result["class_probabilities"].items():
            print(f"  {name}: {probability * 100:.2f}%")

    else:

        manifest = (
            ROOT / "data" / "real" / "kaggle_2026"
            / "val_manifest.csv"
        )

        with manifest.open(newline="") as file:
            rows = list(csv.DictReader(file))

        selected_samples = {}

        for row in rows:

            class_name = row["class_name"]

            if class_name not in selected_samples:
                selected_samples[class_name] = row

        for class_name in predictor.class_names:

            row = selected_samples[class_name]

            image_path = ROOT / row["filepath"]

            result = predictor.predict(image_path)

            print("Image:", result["image_name"])
            print("Actual class:", class_name)
            print("Predicted class:", result["predicted_class"])
            print("Class ID:", result["class_id"])
            print(f"Confidence: {result['confidence_percentage']:.2f}%")
            print("Class probabilities:")
            for name, probability in result["class_probabilities"].items():
                print(f"  {name}: {probability * 100:.2f}%")

            assert result["predicted_class"] in (
                predictor.class_names
            )

            assert predictor.class_names[
                result["class_id"]
            ] == result["predicted_class"]

            print(
                "Correct prediction:",
                result["predicted_class"] == class_name
            )

            print("-" * 60)

    print("Model initialization: PASSED")
    print("Image preprocessing: PASSED")
    print("Disease prediction pipeline: PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
