import csv
import math
import time
from pathlib import Path

import httpx
import numpy as np

BASE_URL = "http://127.0.0.1:8000"

MANIFEST = Path(
    "data/real/kaggle_2026/val_manifest.csv"
)

REFERENCE = Path(
    "reports/real/end_to_end_inference_results.csv"
)

OUTPUT = Path(
    "reports/real/live_api_evaluation_results.csv"
)

CLASSES = ["Healthy", "Rust", "Other"]


def main():

    print("=" * 65)
    print("TERRASPECTRA - LIVE API EVALUATION")
    print("=" * 65)

    with MANIFEST.open() as file:
        samples = list(csv.DictReader(file))

    with REFERENCE.open() as file:
        reference = {
            row["image_name"]: row
            for row in csv.DictReader(file)
        }

    assert len(samples) == 115
    assert len(reference) == 115

    results = []
    confusion = np.zeros((3, 3), dtype=int)

    with httpx.Client(timeout=60.0) as client:

        response = client.get(
            f"{BASE_URL}/api/v1/prediction/status"
        )

        response.raise_for_status()
        status = response.json()

        assert status["prediction_available"] is True
        assert status["classes"] == CLASSES

        print("Model:", status["model"])
        print("Device:", status["device"])
        print("Validation images:", len(samples))

        for index, sample in enumerate(samples, 1):

            image = Path(sample["filepath"])
            actual = sample["class_name"]

            assert image.is_file(), image

            with image.open("rb") as file:

                start = time.perf_counter()

                response = client.post(
                    f"{BASE_URL}/api/v1/predict",
                    files={
                        "file": (
                            image.name,
                            file,
                            "image/tiff"
                        )
                    }
                )

                latency = (
                    time.perf_counter() - start
                ) * 1000

            response.raise_for_status()

            result = response.json()

            assert result["success"] is True
            assert result["schema_version"] == "1.0"

            data = result["data"]
            predicted = data["predicted_class"]
            probabilities = data["class_probabilities"]

            assert data["image_name"] == image.name
            assert data["crop"] == "Wheat"
            assert predicted in CLASSES
            assert set(probabilities) == set(CLASSES)

            assert all(
                math.isfinite(p) and 0 <= p <= 1
                for p in probabilities.values()
            )

            assert abs(
                sum(probabilities.values()) - 1
            ) < 1e-6

            assert abs(
                data["confidence"] -
                max(probabilities.values())
            ) < 1e-6

            assert data["confidence_calibrated"] is False

            original = reference[image.name]

            assert original["actual_class"] == actual

            matches = (
                predicted == original["predicted_class"]
            )

            probability_difference = max(
                abs(
                    probabilities[name] -
                    float(original[f"{name.lower()}_probability"])
                )
                for name in CLASSES
            )

            confusion[
                CLASSES.index(actual),
                CLASSES.index(predicted)
            ] += 1

            results.append({
                "image_name": image.name,
                "actual_class": actual,
                "predicted_class": predicted,
                "correct": actual == predicted,
                "confidence": data["confidence"],
                "healthy_probability": probabilities["Healthy"],
                "rust_probability": probabilities["Rust"],
                "other_probability": probabilities["Other"],
                "matches_direct_inference": matches,
                "max_probability_difference": probability_difference,
                "processing_time_ms": result["processing_time_ms"],
                "http_latency_ms": round(latency, 3)
            })

            if index % 25 == 0 or index == len(samples):
                print(f"Processed: {index}/{len(samples)}")

    correct = sum(row["correct"] for row in results)

    matching = sum(
        row["matches_direct_inference"]
        for row in results
    )

    accuracy = correct / len(results)

    f1_scores = []

    for i in range(3):

        tp = confusion[i, i]
        fp = confusion[:, i].sum() - tp
        fn = confusion[i, :].sum() - tp

        denominator = 2 * tp + fp + fn

        f1_scores.append(
            2 * tp / denominator if denominator else 0
        )

    macro_f1 = np.mean(f1_scores)

    latencies = [
        row["http_latency_ms"] for row in results
    ]

    processing = [
        row["processing_time_ms"] for row in results
    ]

    max_difference = max(
        row["max_probability_difference"]
        for row in results
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0])
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 65)
    print("FINAL LIVE API EVALUATION RESULTS")
    print("=" * 65)

    print("Total images:", len(samples))
    print("Successful API predictions:", len(results))
    print("Correct predictions:", correct)
    print("Incorrect predictions:", len(results) - correct)
    print(f"Validation accuracy: {accuracy:.2%}")
    print(f"Macro F1-score: {macro_f1:.4f}")
    print(f"Direct inference matches: {matching}/{len(samples)}")
    print(f"Maximum probability difference: {max_difference:.10f}")

    print("\nConfusion matrix:")
    print(confusion)

    print("\nHTTP LATENCY")
    print(f"Mean: {np.mean(latencies):.3f} ms")
    print(f"Median: {np.median(latencies):.3f} ms")
    print(f"P95: {np.percentile(latencies, 95):.3f} ms")
    print(f"Minimum: {min(latencies):.3f} ms")
    print(f"Maximum: {max(latencies):.3f} ms")

    print(
        f"\nMean inference processing: "
        f"{np.mean(processing):.3f} ms"
    )

    print("\nResults saved:", OUTPUT)

    assert matching == len(samples)
    assert max_difference < 1e-5
    assert abs(
        accuracy - status["validation_accuracy"]
    ) < 1e-8

    assert np.array_equal(
        confusion,
        np.array([
            [14, 20, 4],
            [3, 37, 0],
            [3, 9, 25]
        ])
    )

    print("\nALL LIVE API EVALUATION TESTS PASSED")
    print("=" * 65)


if __name__ == "__main__":
    main()
