import unittest
import math

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.prediction_service import (
    get_inference_service
)


client = TestClient(app)


class TestPredictionIntegration(unittest.TestCase):

    def test_backend_health(self):

        response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["status"],
            "healthy"
        )

    def test_prediction_status_ready(self):

        response = client.get(
            "/api/v1/prediction/status"
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["status"], "ready")
        self.assertTrue(data["prediction_available"])

        self.assertEqual(
            data["supported_models"],
            ["hybrid_cnn_vit"]
        )

    def test_prediction_class_mapping(self):

        response = client.get(
            "/api/v1/prediction/status"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.json()["classes"],
            ["Healthy", "Rust", "Other"]
        )

    def test_prediction_input_specification(self):

        response = client.get(
            "/api/v1/prediction/status"
        )

        self.assertEqual(response.status_code, 200)

        specification = response.json()[
            "input_specification"
        ]

        self.assertEqual(specification["format"], "TIFF")
        self.assertEqual(specification["height"], 32)
        self.assertEqual(specification["width"], 32)
        self.assertEqual(
            specification["spectral_bands"], 125
        )
        self.assertEqual(
            specification["normalization"],
            "per_band"
        )

    def test_model_instance_reuse(self):

        first = get_inference_service()
        second = get_inference_service()

        self.assertIs(first, second)

    def test_validation_accuracy(self):

        response = client.get(
            "/api/v1/prediction/status"
        )

        self.assertEqual(response.status_code, 200)

        accuracy = response.json()[
            "validation_accuracy"
        ]

        self.assertTrue(math.isfinite(accuracy))

        self.assertAlmostEqual(
            accuracy,
            76 / 115,
            places=7
        )

    def test_confidence_calibration_status(self):

        response = client.get(
            "/api/v1/prediction/status"
        )

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            response.json()["confidence_calibrated"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
