import csv
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import torch

from rasterio.errors import NotGeoreferencedWarning

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.inference.predict import HyperspectralPredictor


def synchronize(device):

    if device.type == "mps":
        torch.mps.synchronize()

    elif device.type == "cuda":
        torch.cuda.synchronize(device)


def main():

    warnings.filterwarnings(
        "ignore",
        category=NotGeoreferencedWarning
    )

    print("=" * 65)
    print("TERRASPECTRA - INFERENCE SPEED BENCHMARK")
    print("=" * 65)

    load_start = time.perf_counter()

    predictor = HyperspectralPredictor()

    synchronize(predictor.device)

    load_time = time.perf_counter() - load_start

    manifest = (
        ROOT / "data" / "real" / "kaggle_2026"
        / "val_manifest.csv"
    )

    with manifest.open(newline="") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 115

    print("Device:", predictor.device)
    print("Model:", predictor.checkpoint_path.name)
    print("Images:", len(rows))

    print(f"Model loading time: {load_time:.4f} seconds")

    print()
    print("Running 5 warm-up predictions...")

    for row in rows[:5]:

        predictor.predict(
            ROOT / row["filepath"]
        )

    synchronize(predictor.device)

    print("Warm-up completed")
    print()
    print("Starting inference benchmark...")

    latencies = []
    results = []

    benchmark_start = time.perf_counter()

    for index, row in enumerate(rows):

        image_path = ROOT / row["filepath"]

        synchronize(predictor.device)

        start = time.perf_counter()

        result = predictor.predict(image_path)

        synchronize(predictor.device)

        elapsed = time.perf_counter() - start

        latency_ms = elapsed * 1000

        latencies.append(latency_ms)

        results.append({
            "image_name": image_path.name,
            "actual_class": row["class_name"],
            "predicted_class": result["predicted_class"],
            "confidence": result["confidence"],
            "latency_ms": latency_ms
        })

        completed = index + 1

        if completed % 25 == 0 or completed == len(rows):

            print(
                f"Benchmarked: {completed}/{len(rows)}"
            )

    total_time = (
        time.perf_counter() - benchmark_start
    )

    latencies = np.asarray(
        latencies,
        dtype=np.float64
    )

    assert np.isfinite(latencies).all()
    assert np.all(latencies > 0)

    average = float(np.mean(latencies))
    median = float(np.median(latencies))
    minimum = float(np.min(latencies))
    maximum = float(np.max(latencies))
    p95 = float(np.percentile(latencies, 95))

    throughput = len(rows) / total_time

    summary = [
        f"Device: {predictor.device}",
        f"Model: {predictor.checkpoint_path.name}",
        f"Total images: {len(rows)}",
        f"Warm-up predictions: 5",
        f"Model loading time: {load_time:.4f} seconds",
        f"Average latency: {average:.2f} ms",
        f"Median latency: {median:.2f} ms",
        f"Minimum latency: {minimum:.2f} ms",
        f"Maximum latency: {maximum:.2f} ms",
        f"P95 latency: {p95:.2f} ms",
        f"Total processing time: {total_time:.4f} seconds",
        f"Throughput: {throughput:.2f} images/second"
    ]

    print()
    print("=" * 65)
    print("FINAL BENCHMARK RESULTS")
    print("=" * 65)

    for line in summary:
        print(line)

    report_dir = ROOT / "reports" / "real"

    report_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    csv_path = (
        report_dir / "inference_benchmark.csv"
    )

    summary_path = (
        report_dir / "inference_benchmark_summary.txt"
    )

    with csv_path.open("w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys())
        )

        writer.writeheader()
        writer.writerows(results)

    summary_path.write_text(
        "\n".join(summary) + "\n"
    )

    print()
    print("Detailed results:", csv_path)
    print("Benchmark summary:", summary_path)

    print("Latency validation: PASSED")
    print("Throughput measurement: PASSED")
    print("=" * 65)
    print("INFERENCE BENCHMARK COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()
