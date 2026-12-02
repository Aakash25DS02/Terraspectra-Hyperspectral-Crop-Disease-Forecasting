import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REPORT_DIR = ROOT / "reports/real"

MODELS = {
    "Original 3D-CNN":
        "cnn3d_wheat_20epochs_best_report.txt",

    "Standardized 3D-CNN":
        "cnn3d_wheat_standardized_best_report.txt",

    "Original Hybrid CNN-ViT":
        "hybrid_wheat_20epochs_best_report.txt",

    "Optimized Hybrid CNN-ViT":
        "hybrid_wheat_optimized_20epochs_best_report.txt",

    "Regularized Hybrid CNN-ViT":
        "hybrid_wheat_regularized_20epochs_best_report.txt",
}


def extract_metrics(path):

    content = path.read_text()

    metrics = {}

    for class_name in ["Healthy", "Rust", "Other"]:

        pattern = (
            rf"^\s*{class_name}\s+"
            r"(\d+\.\d+)\s+"
            r"(\d+\.\d+)\s+"
            r"(\d+\.\d+)\s+"
            r"(\d+)\s*$"
        )

        match = re.search(
            pattern,
            content,
            re.MULTILINE,
        )

        if not match:
            raise ValueError(
                f"Missing class metrics: {class_name}"
                f" in {path.name}"
            )

        key = class_name.lower()

        metrics[f"{key}_precision"] = float(
            match.group(1)
        )

        metrics[f"{key}_recall"] = float(
            match.group(2)
        )

        metrics[f"{key}_f1"] = float(
            match.group(3)
        )

    accuracy = re.search(
        r"^\s*accuracy\s+(\d+\.\d+)\s+\d+\s*$",
        content,
        re.MULTILINE,
    )

    macro = re.search(
        r"^\s*macro avg\s+"
        r"(\d+\.\d+)\s+"
        r"(\d+\.\d+)\s+"
        r"(\d+\.\d+)\s+\d+\s*$",
        content,
        re.MULTILINE,
    )

    weighted = re.search(
        r"^\s*weighted avg\s+"
        r"(\d+\.\d+)\s+"
        r"(\d+\.\d+)\s+"
        r"(\d+\.\d+)\s+\d+\s*$",
        content,
        re.MULTILINE,
    )

    if not all([accuracy, macro, weighted]):
        raise ValueError(
            f"Missing summary metrics in {path.name}"
        )

    metrics["accuracy"] = float(
        accuracy.group(1)
    )

    metrics["macro_f1"] = float(
        macro.group(3)
    )

    metrics["weighted_f1"] = float(
        weighted.group(3)
    )

    return metrics


def main():

    results = []

    print("=" * 70)
    print("TERRASPECTRA REAL MODEL COMPARISON")
    print("=" * 70)

    for model_name, filename in MODELS.items():

        path = REPORT_DIR / filename

        if not path.is_file():
            raise FileNotFoundError(path)

        metrics = extract_metrics(path)

        results.append({
            "model": model_name,
            **metrics,
        })

        print(f"\n{model_name}")
        print("-" * 50)

        print(
            f"Accuracy: "
            f"{metrics['accuracy'] * 100:.2f}%"
        )

        print(
            f"Macro F1: "
            f"{metrics['macro_f1']:.4f}"
        )

        print(
            f"Weighted F1: "
            f"{metrics['weighted_f1']:.4f}"
        )

        for name in ["healthy", "rust", "other"]:

            print(
                f"{name.capitalize()} recall: "
                f"{metrics[name + '_recall'] * 100:.2f}%"
            )

    output_path = (
        REPORT_DIR / "all_model_comparison.csv"
    )

    with output_path.open(
        "w",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys()),
        )

        writer.writeheader()
        writer.writerows(results)

    best_macro = max(
        row["macro_f1"] for row in results
    )

    best_accuracy = max(
        row["accuracy"] for row in results
    )

    print("\n" + "=" * 70)
    print("MODEL COMPARISON SUMMARY")
    print("=" * 70)

    print("\nBest validation accuracy:")

    for row in results:

        if row["accuracy"] == best_accuracy:

            print(
                f"  {row['model']}: "
                f"{best_accuracy * 100:.2f}%"
            )

    print("\nBest macro F1-score:")

    for row in results:

        if row["macro_f1"] == best_macro:

            print(
                f"  {row['model']}: "
                f"{best_macro:.4f}"
            )

    print("\nComparison report:", output_path)

    print("\nMODEL COMPARISON COMPLETED!")


if __name__ == "__main__":
    main()
