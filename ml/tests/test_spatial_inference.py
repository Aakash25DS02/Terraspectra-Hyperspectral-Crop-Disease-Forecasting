import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin

from ml.inference.spatial_inference import predict_raster
from ml.inference.tiled_inference import TiledInferenceEngine


class TestSpatialInference(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.engine = TiledInferenceEngine()

        manifest = Path(
            "data/real/kaggle_2026/val_manifest.csv"
        )

        with manifest.open() as file:
            sample = next(csv.DictReader(file))

        with rasterio.open(sample["filepath"]) as src:
            patch = src.read()[:125]

        cls.cube = np.tile(patch, (1, 2, 2))

    def test_spatial_outputs(self):

        with tempfile.TemporaryDirectory() as directory:

            root = Path(directory)
            image = root / "test_raster.tif"

            transform = from_origin(
                500000, 2000000, 1, 1
            )

            with rasterio.open(
                image,
                "w",
                driver="GTiff",
                height=64,
                width=64,
                count=125,
                dtype="uint16",
                crs="EPSG:32643",
                transform=transform
            ) as dst:

                dst.write(self.cube)

            result = predict_raster(
                image,
                root / "outputs",
                overlap=16,
                engine=self.engine
            )

            self.assertEqual(result["tile_count"], 9)
            self.assertTrue(result["georeferenced"])

            for name, path in result["outputs"].items():

                self.assertTrue(Path(path).is_file())

                with rasterio.open(path) as src:

                    self.assertEqual(src.height, 64)
                    self.assertEqual(src.width, 64)
                    self.assertEqual(src.transform, transform)
                    self.assertEqual(src.crs.to_epsg(), 32643)

                    values = src.read()

                    self.assertTrue(
                        np.all(np.isfinite(values))
                    )

                    if name == "classification_map":

                        self.assertEqual(src.count, 1)

                        self.assertTrue(
                            np.all(np.isin(values, [0, 1, 2]))
                        )

                    elif name == "probability_map":

                        self.assertEqual(src.count, 3)

                        np.testing.assert_allclose(
                            values.sum(axis=0),
                            1.0,
                            atol=1e-6
                        )

                    elif name == "confidence_map":

                        self.assertEqual(src.count, 1)

                        self.assertTrue(
                            np.all((values >= 0) & (values <= 1))
                        )

                print(f"\n{name}: PASSED")

            print("\nRaster dimensions: 64 x 64")
            print("Tiles processed:", result["tile_count"])
            print("CRS preservation: PASSED")
            print("Transform preservation: PASSED")
            print("Processing:", result["processing_time_ms"], "ms")
            print("Distribution:", result["predicted_pixel_distribution"])

            with self.assertRaises(FileExistsError):

                predict_raster(
                    image,
                    root / "outputs",
                    engine=self.engine
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
