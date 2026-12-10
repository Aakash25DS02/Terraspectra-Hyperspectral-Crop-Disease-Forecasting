import csv
import io
import json
import time
import zipfile
from pathlib import Path

import httpx
import numpy as np
import rasterio

from rasterio.io import MemoryFile
from rasterio.transform import from_origin


API_URL = "http://127.0.0.1:8000"

OUTPUT_DIR = Path("reports/real/spatial_demo")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

manifest = Path(
    "data/real/kaggle_2026/val_manifest.csv"
)

with manifest.open() as file:
    samples = list(csv.DictReader(file))

patches = []

for name in ["Healthy", "Rust", "Other"]:

    sample = next(
        row for row in samples
        if row["class_name"] == name
    )

    with rasterio.open(sample["filepath"]) as src:
        patches.append(src.read()[:125])

row = np.concatenate(
    [patches[0], patches[1], patches[2], patches[0]],
    axis=2
)

cube = np.tile(row, (1, 4, 1))

image_path = OUTPUT_DIR / "demo_raster.tif"

transform = from_origin(
    500000, 2000000, 1, 1
)

with rasterio.open(
    image_path,
    "w",
    driver="GTiff",
    height=128,
    width=128,
    count=125,
    dtype="uint16",
    crs="EPSG:32643",
    transform=transform
) as dst:

    dst.write(cube)

print("=" * 60)
print("LIVE SPATIAL API EVALUATION")
print("=" * 60)

print("Input shape:", cube.shape)
print("Input size:", image_path.stat().st_size, "bytes")

with httpx.Client(timeout=120.0) as client:

    health = client.get(API_URL + "/health")

    health.raise_for_status()

    print("Backend health:", health.json())

    start = time.perf_counter()

    with image_path.open("rb") as file:

        response = client.post(
            API_URL + "/api/v1/predict/spatial",
            files={
                "file": (
                    image_path.name,
                    file,
                    "image/tiff"
                )
            },
            data={"overlap": "16"}
        )

    elapsed = (time.perf_counter() - start) * 1000

print("HTTP status:", response.status_code)

if response.status_code != 200:
    raise RuntimeError(response.text)

assert response.headers["content-type"] == "application/zip"

zip_path = OUTPUT_DIR / "spatial_prediction.zip"

zip_path.write_bytes(response.content)

with zipfile.ZipFile(
    io.BytesIO(response.content)
) as archive:

    expected = {
        "classification_map.tif",
        "probability_map.tif",
        "confidence_map.tif",
        "metadata.json"
    }

    assert set(archive.namelist()) == expected

    metadata = json.loads(
        archive.read("metadata.json")
    )

    assert metadata["success"]
    assert metadata["tile_count"] == 49
    assert metadata["height"] == 128
    assert metadata["width"] == 128

    arrays = {}

    for name in sorted(expected):

        content = archive.read(name)

        (OUTPUT_DIR / name).write_bytes(content)

        if name.endswith(".tif"):

            with MemoryFile(content) as memory:

                with memory.open() as src:

                    assert src.shape == (128, 128)
                    assert src.crs.to_epsg() == 32643
                    assert src.transform == transform

                    arrays[name] = src.read()

            print(name, ": PASSED")

    probabilities = arrays["probability_map.tif"]

    assert probabilities.shape == (3, 128, 128)
    assert np.all(np.isfinite(probabilities))
    assert np.all((probabilities >= 0) & (probabilities <= 1))

    np.testing.assert_allclose(
        probabilities.sum(axis=0),
        1.0,
        atol=1e-6
    )

    np.testing.assert_array_equal(
        arrays["classification_map.tif"][0],
        probabilities.argmax(axis=0)
    )

    np.testing.assert_allclose(
        arrays["confidence_map.tif"][0],
        probabilities.max(axis=0),
        atol=1e-6
    )

print("\nTiles processed:", metadata["tile_count"])
print("Device:", metadata["device"])
print("Model processing:", metadata["processing_time_ms"], "ms")
print("Total HTTP latency:", round(elapsed, 3), "ms")
print("ZIP size:", len(response.content), "bytes")

print("\nPredicted distribution:")
print(json.dumps(
    metadata["predicted_pixel_distribution"],
    indent=2
))

print("\nCRS preservation: PASSED")
print("Probability consistency: PASSED")
print("ZIP download: PASSED")
print("Output directory:", OUTPUT_DIR)

print("\nALL LIVE SPATIAL API CHECKS PASSED")
