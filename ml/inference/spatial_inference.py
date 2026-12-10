import argparse
from pathlib import Path

import numpy as np
import rasterio

from ml.inference.tiled_inference import TiledInferenceEngine


MAX_PIXELS = 512 * 512


def predict_raster(
    input_path,
    output_dir,
    overlap=16,
    engine=None
):

    input_path = Path(input_path)
    output_dir = Path(output_dir)

    with rasterio.open(input_path) as src:

        if src.driver != "GTiff":
            raise ValueError("Expected GeoTIFF input")

        if src.count not in (125, 126):
            raise ValueError("Expected 125 or 126 bands")

        if any(dtype != "uint16" for dtype in src.dtypes):
            raise ValueError("Expected uint16 input")

        if src.width * src.height > MAX_PIXELS:
            raise ValueError("Raster exceeds prototype size limit")

        if np.any(src.read_masks() == 0):
            raise ValueError("Masked or NoData pixels unsupported")

        cube = src.read()

        profile = {
            "driver": "GTiff",
            "height": src.height,
            "width": src.width,
            "crs": src.crs,
            "transform": src.transform,
            "compress": "deflate"
        }

    if engine is None:
        engine = TiledInferenceEngine()

    result = engine.predict(cube, overlap=overlap)

    output_dir.mkdir(parents=True, exist_ok=True)

    outputs = {
        "classification_map": output_dir / "classification_map.tif",
        "probability_map": output_dir / "probability_map.tif",
        "confidence_map": output_dir / "confidence_map.tif"
    }

    if any(path.exists() for path in outputs.values()):
        raise FileExistsError("Output files already exist")

    with rasterio.open(
        outputs["classification_map"],
        "w",
        **profile,
        count=1,
        dtype="uint8"
    ) as dst:

        dst.write(
            result["class_map"].astype(np.uint8), 1
        )

        dst.set_band_description(1, "Predicted class ID")

        dst.update_tags(
            class_0="Healthy",
            class_1="Rust",
            class_2="Other",
            prediction_type="patch_level_classification"
        )

        dst.write_colormap(1, {
            0: (46, 160, 67, 255),
            1: (220, 110, 30, 255),
            2: (120, 130, 150, 255)
        })

    with rasterio.open(
        outputs["probability_map"],
        "w",
        **profile,
        count=3,
        dtype="float32"
    ) as dst:

        dst.write(result["probability_map"])

        for index, name in enumerate(result["classes"], 1):
            dst.set_band_description(index, name)

        dst.update_tags(confidence_calibrated="false")

    with rasterio.open(
        outputs["confidence_map"],
        "w",
        **profile,
        count=1,
        dtype="float32"
    ) as dst:

        dst.write(result["confidence_map"], 1)

        dst.set_band_description(
            1, "Maximum class probability"
        )

        dst.update_tags(confidence_calibrated="false")

    unique, counts = np.unique(
        result["class_map"], return_counts=True
    )

    total = result["height"] * result["width"]

    distribution = {
        name: 0.0 for name in result["classes"]
    }

    for class_id, count in zip(unique, counts):

        distribution[result["classes"][class_id]] = round(
            int(count) / total * 100, 2
        )

    return {
        "height": result["height"],
        "width": result["width"],
        "tile_count": result["tile_count"],
        "device": result["device"],
        "processing_time_ms": result["processing_time_ms"],
        "georeferenced": profile["crs"] is not None,
        "predicted_pixel_distribution": distribution,
        "outputs": {
            name: str(path)
            for name, path in outputs.items()
        }
    }


if __name__ == "__main__":

    import json

    parser = argparse.ArgumentParser()

    parser.add_argument("--image", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--overlap", type=int, default=16)

    args = parser.parse_args()

    result = predict_raster(
        args.image,
        args.output_dir,
        overlap=args.overlap
    )

    print(json.dumps(result, indent=4))
