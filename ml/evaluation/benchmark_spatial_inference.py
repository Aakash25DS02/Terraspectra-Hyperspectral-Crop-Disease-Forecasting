import csv
import resource
import sys
import time
from pathlib import Path

import numpy as np
import rasterio
import torch

from ml.inference.tiled_inference import TiledInferenceEngine


def synchronize(device):
    if str(device) == "mps":
        torch.mps.synchronize()
    elif str(device).startswith("cuda"):
        torch.cuda.synchronize()


def peak_memory_mb():
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    divisor = 1024 * 1024 if sys.platform == "darwin" else 1024
    return usage / divisor


def main():
    manifest = Path("data/real/kaggle_2026/val_manifest.csv")

    with manifest.open() as file:
        sample = next(csv.DictReader(file))

    with rasterio.open(sample["filepath"]) as source:
        patch = source.read()[:125]

    engine = TiledInferenceEngine()

    print("\n===== SPATIAL INFERENCE BENCHMARK =====")
    print(f"Device: {engine.device}")
    print("Warming up model...")

    engine.predict(patch, overlap=0)
    synchronize(engine.device)

    results = []

    for size in (32, 64, 128, 256, 512):
        cube = np.tile(
            patch,
            (1, size // 32, size // 32)
        )

        for overlap in (0, 16):
            timings = []

            for _ in range(3):
                synchronize(engine.device)
                start = time.perf_counter()

                result = engine.predict(
                    cube,
                    overlap=overlap
                )

                synchronize(engine.device)

                elapsed = time.perf_counter() - start
                timings.append(elapsed)

                assert result["class_map"].shape == (size, size)
                assert np.all(result["coverage_map"] > 0)
                assert np.allclose(
                    result["probability_map"].sum(axis=0),
                    1.0,
                    atol=1e-5
                )

            average = float(np.mean(timings))
            tiles = result["tile_count"]

            row = {
                "raster_size": f"{size}x{size}",
                "overlap": overlap,
                "tiles": tiles,
                "average_ms": round(average * 1000, 3),
                "tiles_per_second": round(tiles / average, 2),
                "pixels_per_second": round(size * size / average, 2),
                "input_memory_mb": round(cube.nbytes / 1024**2, 2),
                "process_peak_rss_mb": round(peak_memory_mb(), 2),
                "device": str(engine.device)
            }

            results.append(row)

            print(
                f"{size}x{size} | "
                f"Overlap: {overlap} | "
                f"Tiles: {tiles} | "
                f"Time: {row['average_ms']} ms | "
                f"Throughput: {row['tiles_per_second']} tiles/s | "
                f"Peak RSS: {row['process_peak_rss_mb']} MB",
                flush=True
            )

    output = Path(
        "reports/real/spatial_inference_benchmark.csv"
    )

    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0])
        )
        writer.writeheader()
        writer.writerows(results)

    print(f"\nConfigurations tested: {len(results)}")
    print("All spatial validation checks: PASSED")
    print(f"Benchmark saved: {output}")


if __name__ == "__main__":
    main()
