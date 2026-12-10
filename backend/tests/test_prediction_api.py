import csv
import math
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.prediction_service import predict_image


ROOT = Path(__file__).resolve().parents[2]

MANIFEST = (
    ROOT / "data/real/kaggle_2026/val_manifest.csv"
)

CLASSES = ["Healthy", "Rust", "Other"]


class TestPredictionAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        cls.client = TestClient(app)
        cls.samples = {}

        with MANIFEST.open(newline="") as file:

            for row in csv.DictReader(file):

                class_name = row["class_name"]

                if class_name not in cls.samples:

                    cls.samples[class_name] = (
                        ROOT / row["filepath"]
                    )

        assert set(cls.samples) == set(CLASSES)

    @classmethod
    def tearDownClass(cls):

        cls.client.close()

    def upload_image(self, image_path):

        with image_path.open("rb") as file:

            response = self.client.post(
                "/api/v1/predict",
                files={
                    "file": (
                        image_path.name,
                        file,
                        "image/tiff"
                    )
                }
            )

        self.assertEqual(
            response.status_code,
            200,
            response.text
        )

        return response.json()

    def validate_prediction(self, actual_class):

        image_path = self.samples[actual_class]

        result = self.upload_image(image_path)

        self.assertTrue(result["success"])
        self.assertEqual(result["schema_version"], "1.0")
        self.assertIsNone(result["error"])

        data = result["data"]
        model = result["model"]

        self.assertEqual(
            data["image_name"],
            image_path.name
        )

        self.assertEqual(data["crop"], "Wheat")

        self.assertIn(
            data["predicted_class"],
            CLASSES
        )

        self.assertEqual(
            CLASSES[data["class_id"]],
            data["predicted_class"]
        )

        self.assertEqual(
            model["architecture"],
            "hybrid_cnn_vit"
        )

        self.assertEqual(model["spectral_bands"], 125)

        probabilities = data["class_probabilities"]

        self.assertEqual(
            set(probabilities),
            set(CLASSES)
        )

        for probability in probabilities.values():

            self.assertTrue(math.isfinite(probability))
            self.assertGreaterEqual(probability, 0)
            self.assertLessEqual(probability, 1)

        self.assertAlmostEqual(
            sum(probabilities.values()),
            1.0,
            places=6
        )

        self.assertAlmostEqual(
            data["confidence"],
            max(probabilities.values()),
            places=6
        )

        self.assertAlmostEqual(
            data["confidence_percentage"],
            data["confidence"] * 100,
            places=6
        )

        self.assertFalse(data["confidence_calibrated"])

        self.assertTrue(
            math.isfinite(result["processing_time_ms"])
        )

        self.assertGreaterEqual(
            result["processing_time_ms"],
            0
        )

        print(
            f"\nActual: {actual_class} | "
            f"Predicted: {data['predicted_class']} | "
            f"Confidence: "
            f"{data['confidence_percentage']:.2f}% | "
            f"Time: {result['processing_time_ms']:.3f} ms"
        )

    def test_healthy_image_upload(self):

        self.validate_prediction("Healthy")

    def test_rust_image_upload(self):

        self.validate_prediction("Rust")

    def test_other_image_upload(self):

        self.validate_prediction("Other")

    def test_api_matches_direct_inference(self):

        for class_name, image_path in self.samples.items():

            with self.subTest(class_name=class_name):

                api_result = self.upload_image(image_path)

                direct_result = predict_image(image_path)

                self.assertTrue(direct_result["success"])

                api_data = api_result["data"]
                direct_data = direct_result["data"]

                self.assertEqual(
                    api_data["predicted_class"],
                    direct_data["predicted_class"]
                )

                for name in CLASSES:

                    self.assertAlmostEqual(
                        api_data["class_probabilities"][name],
                        direct_data["class_probabilities"][name],
                        places=5
                    )

    def test_repeated_prediction_consistency(self):

        image_path = self.samples["Healthy"]

        first = self.upload_image(image_path)
        second = self.upload_image(image_path)

        self.assertEqual(
            first["data"]["predicted_class"],
            second["data"]["predicted_class"]
        )

        self.assertAlmostEqual(
            first["data"]["confidence"],
            second["data"]["confidence"],
            places=5
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
