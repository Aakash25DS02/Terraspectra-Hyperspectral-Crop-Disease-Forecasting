import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import rasterio

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.upload_service import (
    MAX_UPLOAD_BYTES
)


class TestPredictionErrors(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.client = TestClient(app)

        cls.directory = TemporaryDirectory()

        cls.root = Path(cls.directory.name)

    @classmethod
    def tearDownClass(cls):

        cls.client.close()

        cls.directory.cleanup()

    def create_tiff(
        self,
        filename,
        bands=125,
        height=32,
        width=32,
        dtype="uint16",
        value=1500,
        extra_band_value=None
    ):

        path = self.root / filename

        image = np.full(
            (bands, height, width),
            value,
            dtype=dtype
        )

        if extra_band_value is not None:
            image[-1] = extra_band_value

        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            height=height,
            width=width,
            count=bands,
            dtype=dtype
        ) as destination:

            destination.write(image)

        return path

    def upload_bytes(self, filename, content):

        return self.client.post(
            "/api/v1/predict",
            files={
                "file": (
                    filename,
                    content,
                    "application/octet-stream"
                )
            }
        )

    def upload_tiff(self, path):

        return self.upload_bytes(
            path.name,
            path.read_bytes()
        )

    def assert_error(
        self,
        response,
        status_code,
        error_code
    ):

        self.assertEqual(
            response.status_code,
            status_code,
            response.text
        )

        result = response.json()

        self.assertFalse(result["success"])
        self.assertEqual(result["schema_version"], "1.0")
        self.assertIsNone(result["data"])
        self.assertIsNone(result["model"])
        self.assertIsNone(result["processing_time_ms"])

        self.assertEqual(
            result["error"]["code"],
            error_code
        )

        self.assertTrue(result["error"]["message"])

    def test_unsupported_file_extension(self):

        response = self.upload_bytes(
            "sample.jpg",
            b"invalid image"
        )

        self.assert_error(
            response, 415, "UNSUPPORTED_FORMAT"
        )

    def test_empty_file(self):

        response = self.upload_bytes(
            "empty.tif",
            b""
        )

        self.assert_error(
            response, 400, "EMPTY_FILE"
        )

    def test_oversized_file(self):

        response = self.upload_bytes(
            "large.tif",
            b"x" * (MAX_UPLOAD_BYTES + 1)
        )

        self.assert_error(
            response, 413, "FILE_TOO_LARGE"
        )

    def test_corrupted_tiff(self):

        response = self.upload_bytes(
            "corrupt.tif",
            b"This is not a valid TIFF image"
        )

        self.assert_error(
            response, 422, "INVALID_IMAGE"
        )

    def test_rgb_image(self):

        path = self.create_tiff(
            "rgb.tif",
            bands=3
        )

        self.assert_error(
            self.upload_tiff(path),
            422,
            "INVALID_SPECTRAL_BANDS"
        )

    def test_invalid_band_count(self):

        path = self.create_tiff(
            "bands124.tif",
            bands=124
        )

        self.assert_error(
            self.upload_tiff(path),
            422,
            "INVALID_SPECTRAL_BANDS"
        )

    def test_invalid_dimensions(self):

        path = self.create_tiff(
            "dimensions.tif",
            height=64,
            width=64
        )

        self.assert_error(
            self.upload_tiff(path),
            422,
            "INVALID_DIMENSIONS"
        )

    def test_invalid_pixel_type(self):

        path = self.create_tiff(
            "float32.tif",
            dtype="float32"
        )

        self.assert_error(
            self.upload_tiff(path),
            422,
            "INVALID_PIXEL_TYPE"
        )

    def test_all_zero_image(self):

        path = self.create_tiff(
            "zeros.tif",
            value=0
        )

        self.assert_error(
            self.upload_tiff(path),
            422,
            "INVALID_INPUT"
        )

    def test_invalid_extra_band(self):

        path = self.create_tiff(
            "invalid126.tif",
            bands=126,
            extra_band_value=100
        )

        self.assert_error(
            self.upload_tiff(path),
            422,
            "INVALID_INPUT"
        )

    def test_valid_extra_band(self):

        path = self.create_tiff(
            "valid126.tif",
            bands=126,
            extra_band_value=65535
        )

        response = self.upload_tiff(path)

        self.assertEqual(
            response.status_code,
            200,
            response.text
        )

        self.assertTrue(response.json()["success"])

    def test_missing_upload(self):

        response = self.client.post(
            "/api/v1/predict"
        )

        self.assert_error(
            response, 422, "MISSING_FILE"
        )

    def test_model_unavailable(self):

        path = self.create_tiff(
            "valid_model_test.tif"
        )

        with patch(
            "backend.app.routes.prediction.get_inference_service",
            side_effect=FileNotFoundError(
                "Checkpoint missing"
            )
        ):

            response = self.upload_tiff(path)

        self.assert_error(
            response, 503, "MODEL_UNAVAILABLE"
        )

    def test_unexpected_prediction_failure(self):

        path = self.create_tiff(
            "valid_failure_test.tif"
        )

        with patch(
            "backend.app.routes.prediction.predict_image",
            side_effect=RuntimeError(
                "Simulated inference failure"
            )
        ):

            response = self.upload_tiff(path)

        self.assert_error(
            response, 500, "PREDICTION_FAILED"
        )

    def test_backend_recovers_after_invalid_upload(self):

        self.upload_bytes(
            "invalid.tif",
            b"corrupt file"
        )

        path = self.create_tiff(
            "recovery.tif"
        )

        response = self.upload_tiff(path)

        self.assertEqual(
            response.status_code,
            200,
            response.text
        )

        self.assertTrue(response.json()["success"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
