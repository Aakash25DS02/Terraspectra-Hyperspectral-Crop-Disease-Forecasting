import csv
import time
from pathlib import Path

import numpy as np
import rasterio

from ml.inference.tiled_inference import TiledInferenceEngine
from ml.evaluation.benchmark_spatial_inference import (
    synchronize,
    peak_memory_mb
)


def main():

    manifest = Path(
        "data/real/kaggle_2026/val_manifest.csv"
    )

    with manifest.open() as file:
        samples = list(csv.DictReader(file))

    patches = []

    for name in ("Healthy", "Rust", "Other"):

        sample = next(
            row for row in samples
            if row["class_name"] == name
        )

        with rasterio.open(sample["filepath"]) as src:
            patches.append(src.read()[:125])

    cube = np.tile(
        np.concatenate(patches, axis=2),
        (1, 8, 3)
    )[:, :256, :256].copy()

    engine = TiledInferenceEngine()

    reference = engine.predict(
        cube, overlap=16, batch_size=1
    )

    results = []
    baseline = None

    print("\n===== BATCH INFERENCE BENCHMARK =====")
    print("Device:", engine.device)
    print("Raster:", cube.shape)
    print("Tiles:", reference["tile_count"])

    for batch_size in (1, 4, 8, 16):

        engine.predict(
            cube[:, :64, :64],
            overlap=16,
            batch_size=batch_size
        )

        timings = []

        for _ in range(3):

            synchronize(engine.device)
            start = time.perf_counter()

            result = engine.predict(
                cube,
                overlap=16,
                batch_size=batch_size
            )

            synchronize(engine.device)

            timings.append(
                time.perf_counter() - start
            )

            np.testing.assert_allclose(
                result["probability_map"],
                reference["probability_map"],
                atol=1e-5,
                rtol=0
            )

            np.testing.assert_array_equal(
                result["class_map"],
                reference["class_map"]
            )

            np.testing.assert_array_equal(
                result["coverage_map"],
                reference["coverage_map"]
            )

        average = float(np.mean(timings))

        if baseline is None:
            baseline = average

        difference = float(np.max(np.abs(
            result["probability_map"]
            - reference["probability_map"]
        )))

        row = {
            "batch_size": batch_size,
            "tiles": result["tile_count"],
            "average_ms": round(average * 1000, 3),
            "tiles_per_second": round(
                result["tile_count"] / average, 2
            ),
            "speedup": round(baseline / average, 3),
            "max_probability_difference": difference,
            "peak_rss_mb": round(peak_memory_mb(), 2),
            "consistency": "PASSED"
        }

        results.append(row)

        print(
            f"Batch: {batch_size} | "
            f"Time: {row['average_ms']} ms | "
            f"Throughput: {row['tiles_per_second']} tiles/s | "
            f"Speedup: {row['speedup']}x | "
            f"Difference: {difference:.10f} | "
            f"Peak RSS: {row['peak_rss_mb']} MB | "
            "PASSED",
            flush=True
        )

    best = min(
        results,
        key=lambda row: row["average_ms"]
    )

    output = Path(
        "reports/real/batch_inference_benchmark.csv"
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", newline="") as file:
        writer = csv.DictWriter(
            file, fieldnames=list(results[0])
        )
        writer.writeheader()
        writer.writerows(results)

    print("\nAll batch consistency checks: PASSED")
    print("Fastest batch size:", best["batch_size"])
    print("Best speedup:", best["speedup"], "x")
    print("Benchmark saved:", output)


if __name__ == "__main__":
    main()
