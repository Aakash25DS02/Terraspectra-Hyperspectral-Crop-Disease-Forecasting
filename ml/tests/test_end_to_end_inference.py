import csv
import sys
import warnings
from pathlib import Path

from rasterio.errors import NotGeoreferencedWarning

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.inference.predict import HyperspectralPredictor


def main():

    warnings.filterwarnings(
        "ignore",
        category=NotGeoreferencedWarning
    )

    print("=" * 65)
    print("TERRASPECTRA - END-TO-END INFERENCE TEST")
    print("=" * 65)

    predictor = HyperspectralPredictor()

    manifest = (
        ROOT / "data" / "real" / "kaggle_2026"
        / "val_manifest.csv"
    )

    with manifest.open(newline="") as file:
        rows = list(csv.DictReader(file))

    actual_labels = []
    predicted_labels = []
    results = []

    total = len(rows)

    assert total == 115

    print("Device:", predictor.device)
    print("Model:", predictor.checkpoint_path.name)
    print("Validation images:", total)
    print()

    for index, row in enumerate(rows):

        image_path = ROOT / row["filepath"]

        result = predictor.predict(image_path)

        actual_id = int(row["class_id"])
        predicted_id = result["class_id"]

        assert predictor.class_names[actual_id] == (
            row["class_name"]
        )

        assert predicted_id in range(
            len(predictor.class_names)
        )

        assert predictor.class_names[predicted_id] == (
            result["predicted_class"]
        )

        probabilities = result["class_probabilities"]

        assert list(probabilities) == predictor.class_names

        assert all(
            0 <= value <= 1
            for value in probabilities.values()
        )

        assert abs(
            sum(probabilities.values()) - 1.0
        ) < 1e-6

        assert 0 <= result["confidence"] <= 1

        assert result["confidence"] == max(
            probabilities.values()
        )

        assert result["confidence_calibrated"] is False

        actual_labels.append(actual_id)
        predicted_labels.append(predicted_id)

        results.append({
            "image_name": result["image_name"],
            "actual_class": row["class_name"],
            "predicted_class": result["predicted_class"],
            "correct": actual_id == predicted_id,
            "confidence": result["confidence"],
            "healthy_probability": probabilities["Healthy"],
            "rust_probability": probabilities["Rust"],
            "other_probability": probabilities["Other"]
        })

        completed = index + 1

        if completed % 25 == 0 or completed == total:
            print(f"Processed: {completed}/{total}")

    accuracy = accuracy_score(
        actual_labels,
        predicted_labels
    )

    macro_f1 = f1_score(
        actual_labels,
        predicted_labels,
        average="macro"
    )

    matrix = confusion_matrix(
        actual_labels,
        predicted_labels,
        labels=[0, 1, 2]
    )

    saved_accuracy = float(
        predictor.checkpoint["val_accuracy"]
    )

    difference = abs(accuracy - saved_accuracy)

    correct = sum(
        row["correct"] for row in results
    )

    incorrect = total - correct

    report = classification_report(
        actual_labels,
        predicted_labels,
        labels=[0, 1, 2],
        target_names=predictor.class_names,
        digits=4,
        zero_division=0
    )

    print()
    print("=" * 65)
    print("FINAL INFERENCE RESULTS")
    print("=" * 65)

    print("Total images:", total)
    print("Successfully processed:", len(results))
    print("Correct predictions:", correct)
    print("Incorrect predictions:", incorrect)

    print(f"Inference accuracy: {accuracy * 100:.2f}%")
    print(f"Checkpoint accuracy: {saved_accuracy * 100:.2f}%")
    print(f"Accuracy difference: {difference:.10f}")
    print(f"Macro F1-score: {macro_f1:.4f}")

    print()
    print("Classification report:")
    print(report)

    print("Confusion matrix:")
    print(matrix)

    expected_matrix = [
        [14, 20, 4],
        [3, 37, 0],
        [3, 9, 25]
    ]

    assert len(results) == total

    assert difference < 1e-8, (
        "Inference accuracy differs from checkpoint"
    )

    assert matrix.tolist() == expected_matrix, (
        "Confusion matrix differs from previous evaluation"
    )

    report_dir = ROOT / "reports" / "real"
    report_dir.mkdir(parents=True, exist_ok=True)

    csv_path = (
        report_dir / "end_to_end_inference_results.csv"
    )

    with csv_path.open("w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys())
        )

        writer.writeheader()
        writer.writerows(results)

    print()
    print("Prediction output validation: PASSED")
    print("Probability validation: PASSED")
    print("Checkpoint accuracy consistency: PASSED")
    print("Confusion matrix consistency: PASSED")
    print("Results saved:", csv_path)

    print("=" * 65)
    print("ALL END-TO-END INFERENCE TESTS PASSED")
    print("=" * 65)


if __name__ == "__main__":
    main()
