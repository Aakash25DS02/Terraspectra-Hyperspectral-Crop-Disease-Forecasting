import csv
import io
import json
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import rasterio

from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from fastapi.testclient import TestClient

from backend.app.main import app


class TestSpatialPredictionAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.client = TestClient(app)

        manifest = Path(
            "data/real/kaggle_2026/val_manifest.csv"
        )

        with manifest.open() as file:
            sample = next(csv.DictReader(file))

        with rasterio.open(sample["filepath"]) as src:
            cls.patch = src.read()[:125]

        cls.cube = np.tile(cls.patch, (1, 2, 2))

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def make_tiff(self, cube):

        with MemoryFile() as memory:

            with memory.open(
                driver="GTiff",
                height=cube.shape[1],
                width=cube.shape[2],
                count=cube.shape[0],
                dtype=cube.dtype,
                crs="EPSG:32643",
                transform=from_origin(
                    500000, 2000000, 1, 1
                )
            ) as dst:

                dst.write(cube)

            return memory.read()

    def upload(self, cube, overlap=16):

        return self.client.post(
            "/api/v1/predict/spatial",
            files={
                "file": (
                    "test_raster.tif",
                    self.make_tiff(cube),
                    "image/tiff"
                )
            },
            data={"overlap": str(overlap)}
        )

    def check_error(self, response, status, code):

        self.assertEqual(
            response.status_code, status,
            response.text
        )

        result = response.json()

        self.assertFalse(result["success"])
        self.assertEqual(result["error"]["code"], code)

    def test_spatial_prediction_zip(self):

        response = self.upload(self.cube)

        self.assertEqual(
            response.status_code, 200,
            response.text if response.status_code != 200 else ""
        )

        self.assertEqual(
            response.headers["content-type"],
            "application/zip"
        )

        with zipfile.ZipFile(
            io.BytesIO(response.content)
        ) as archive:

            self.assertEqual(
                set(archive.namelist()),
                {
                    "classification_map.tif",
                    "probability_map.tif",
                    "confidence_map.tif",
                    "metadata.json"
                }
            )

            metadata = json.loads(
                archive.read("metadata.json")
            )

            self.assertTrue(metadata["success"])
            self.assertEqual(metadata["crop"], "Wheat")
            self.assertEqual(metadata["height"], 64)
            self.assertEqual(metadata["width"], 64)
            self.assertEqual(metadata["tile_count"], 9)
            self.assertTrue(metadata["georeferenced"])
            self.assertFalse(metadata["confidence_calibrated"])

            arrays = {}

            for name in [
                "classification_map",
                "probability_map",
                "confidence_map"
            ]:

                with MemoryFile(
                    archive.read(name + ".tif")
                ) as memory:

                    with memory.open() as src:

                        self.assertEqual(src.height, 64)
                        self.assertEqual(src.width, 64)
                        self.assertEqual(src.crs.to_epsg(), 32643)

                        self.assertEqual(
                            src.transform,
                            from_origin(500000, 2000000, 1, 1)
                        )

                        arrays[name] = src.read()

                print(f"\n{name}: PASSED")

            probabilities = arrays["probability_map"]

            self.assertEqual(
                probabilities.shape, (3, 64, 64)
            )

            self.assertTrue(
                np.all(np.isfinite(probabilities))
            )

            self.assertTrue(
                np.all(
                    (probabilities >= 0) &
                    (probabilities <= 1)
                )
            )

            np.testing.assert_allclose(
                probabilities.sum(axis=0),
                1.0,
                atol=1e-6
            )

            np.testing.assert_array_equal(
                arrays["classification_map"][0],
                probabilities.argmax(axis=0)
            )

            np.testing.assert_allclose(
                arrays["confidence_map"][0],
                probabilities.max(axis=0),
                atol=1e-6
            )

            print("\nZIP download: PASSED")
            print("Metadata validation: PASSED")
            print("Spatial consistency: PASSED")
            print("Tiles processed:", metadata["tile_count"])
            print("Processing:", metadata["processing_time_ms"], "ms")
            print("ZIP size:", len(response.content), "bytes")

    def test_missing_file(self):

        response = self.client.post(
            "/api/v1/predict/spatial"
        )

        self.check_error(response, 422, "MISSING_FILE")

    def test_invalid_overlap(self):

        response = self.upload(self.cube, overlap=32)

        self.check_error(response, 422, "INVALID_OVERLAP")

    def test_unsupported_format(self):

        response = self.client.post(
            "/api/v1/predict/spatial",
            files={
                "file": (
                    "image.png",
                    b"invalid",
                    "image/png"
                )
            }
        )

        self.check_error(response, 415, "UNSUPPORTED_FORMAT")

    def test_empty_file(self):

        response = self.client.post(
            "/api/v1/predict/spatial",
            files={
                "file": ("empty.tif", b"", "image/tiff")
            }
        )

        self.check_error(response, 400, "EMPTY_FILE")

    def test_corrupt_tiff(self):

        response = self.client.post(
            "/api/v1/predict/spatial",
            files={
                "file": (
                    "corrupt.tif",
                    b"not a TIFF",
                    "image/tiff"
                )
            }
        )

        self.check_error(response, 422, "INVALID_IMAGE")

    def test_invalid_bands(self):

        response = self.upload(self.cube[:3])

        self.check_error(
            response, 422, "INVALID_SPECTRAL_BANDS"
        )

    def test_invalid_pixel_type(self):

        response = self.upload(
            self.cube.astype(np.float32)
        )

        self.check_error(
            response, 422, "INVALID_PIXEL_TYPE"
        )

    def test_invalid_dimensions(self):

        cube = np.ones(
            (125, 32, 513),
            dtype=np.uint16
        )

        response = self.upload(cube)

        self.check_error(
            response, 422, "INVALID_DIMENSIONS"
        )

    def test_zero_raster(self):

        response = self.upload(
            np.zeros_like(self.cube)
        )

        self.check_error(response, 422, "INVALID_INPUT")

    def test_upload_limit(self):

        with patch(
            "backend.app.services.spatial_upload_service."
            "MAX_SPATIAL_UPLOAD_BYTES",
            100
        ):

            response = self.upload(self.cube)

        self.check_error(response, 413, "FILE_TOO_LARGE")

    def test_model_unavailable(self):

        with patch(
            "backend.app.routes.spatial_prediction."
            "get_inference_service",
            side_effect=FileNotFoundError
        ):

            response = self.upload(self.cube)

        self.check_error(
            response, 503, "MODEL_UNAVAILABLE"
        )

    def test_single_patch_endpoint_regression(self):

        response = self.client.post(
            "/api/v1/predict",
            files={
                "file": (
                    "patch.tif",
                    self.make_tiff(self.patch),
                    "image/tiff"
                )
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
