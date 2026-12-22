
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import h5py
import numpy as np

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.model_service import get_model_status
from backend.app.services.dataset_validation_service import validate_dataset


client = TestClient(app)


def mock_dataset_info():
    return {
        "total_samples": 500,
        "image_height": 64,
        "image_width": 64,
        "spectral_bands": 100,
        "labels_count": 500,
        "wavelength_count": 100,
        "classes": {
            "0": "healthy",
            "1": "fungal",
            "2": "bacterial",
            "3": "viral",
            "4": "nutrient_deficiency",
        },
            "class_distribution": {
            "healthy": 100,
            "fungal": 93,
            "bacterial": 113,
            "viral": 100,
            "nutrient_deficiency": 94,
        },
    }



class TestTerraSpectraAPI(unittest.TestCase):

    def test_health_endpoint(self):
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "healthy")

    def test_dashboard_summary(self):
        with patch(
            "backend.app.routes.api.get_dataset_info",
            return_value=mock_dataset_info(),
        ):
            response = client.get("/api/v1/dashboard/summary")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total_samples"], 500)

    def test_dashboard_summary_when_dataset_missing(self):
        with patch(
            "backend.app.routes.api.get_dataset_info",
            side_effect=FileNotFoundError("Dataset missing"),
        ):
            response = client.get("/api/v1/dashboard/summary")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"],
            "Dataset is unavailable or could not be read.",
        )

    def test_dataset_information(self):
        with patch(
            "backend.app.routes.api.get_dataset_info",
            return_value=mock_dataset_info(),
        ):
            response = client.get("/api/v1/dataset/info")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "success")

    def test_dataset_information_when_dataset_missing(self):
        with patch(
            "backend.app.routes.api.get_dataset_info",
            side_effect=FileNotFoundError("Dataset missing"),
        ):
            response = client.get("/api/v1/dataset/info")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"],
            "Dataset is unavailable or could not be read.",
        )


    def test_dataset_validation(self):
        mock_validation = {
            "status": "valid",
            "valid": True,
            "checks": {
                "image_values_are_finite": True,
                "image_values_in_expected_range": True,
                "wavelengths_are_finite": True,
                "wavelengths_are_strictly_increasing": True,
            },
            "details": {
                "image_quality": {"nan_count": 0},
                "wavelength_quality": {"strictly_increasing": True},
            },
            "errors": [],
        }

        with patch(
            "backend.app.routes.api.validate_dataset",
            return_value=mock_validation,
        ):
            response = client.get("/api/v1/dataset/validate")

        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertTrue(data["valid"])
        self.assertTrue(data["checks"]["image_values_are_finite"])
        self.assertTrue(data["checks"]["image_values_in_expected_range"])
        self.assertTrue(data["checks"]["wavelengths_are_finite"])
        self.assertTrue(data["checks"]["wavelengths_are_strictly_increasing"])

    def test_dataset_validation_endpoint_structure(self):
        mock_validation = {
            "status": "valid",
            "valid": True,
            "checks": {
                "image_values_are_finite": True,
                "image_values_in_expected_range": True,
                "wavelengths_are_finite": True,
                "wavelengths_are_strictly_increasing": True,
            },
            "details": {
                "image_quality": {"nan_count": 0},
                "wavelength_quality": {"strictly_increasing": True},
            },
            "errors": [],
        }

        with patch(
            "backend.app.routes.api.validate_dataset",
            return_value=mock_validation,
        ):
            response = client.get("/api/v1/dataset/validate")

        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIn("checks", data)
        self.assertIn("details", data)
        self.assertIn("errors", data)
        self.assertIn("image_quality", data["details"])
        self.assertIn("wavelength_quality", data["details"])


    def test_dataset_statistics(self):
        with patch(
            "backend.app.routes.api.get_dataset_info",
            return_value=mock_dataset_info(),
        ):
            response = client.get("/api/v1/dataset/statistics")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["status"], "success")
        self.assertEqual(data["total_samples"], 500)
        self.assertEqual(data["image_dimensions"]["height"], 64)
        self.assertEqual(data["image_dimensions"]["width"], 64)
        self.assertEqual(data["spectral_bands"], 100)
        self.assertEqual(data["number_of_classes"], 5)

        self.assertIn("class_statistics", data)

        total_class_samples = sum(
            item["samples"]
            for item in data["class_statistics"].values()
        )

        self.assertEqual(total_class_samples, 500)
    def test_dataset_class_analysis(self):
        with patch(
            "backend.app.routes.api.get_dataset_info",
            return_value=mock_dataset_info(),
        ):
            response = client.get("/api/v1/dataset/class-analysis")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["status"], "success")
        self.assertEqual(data["total_samples"], 500)
        self.assertEqual(data["number_of_classes"], 5)

        self.assertEqual(data["largest_class"]["name"], "bacterial")
        self.assertEqual(data["largest_class"]["samples"], 113)

        self.assertEqual(data["smallest_class"]["name"], "fungal")
        self.assertEqual(data["smallest_class"]["samples"], 93)
        self.assertFalse(data["class_imbalance"]["is_imbalanced"])
        self.assertEqual(data["class_imbalance"]["ratio"], 1.22)
        self.assertEqual(
            sum(data["class_distribution"].values()),
            500,
        )

    def test_model_status(self):
        response = client.get("/api/v1/model/status")
        self.assertEqual(response.status_code, 200)
        self.assertIn("models", response.json())

    def test_home_endpoint(self):
        response = client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "running")


    def test_system_readiness(self):
        with patch(
            "backend.app.routes.api.validate_dataset",
            return_value={
                "status": "invalid",
                "valid": False,
                "errors": ["Hyperspectral dataset file is missing."],
            },
        ), patch(
            "backend.app.routes.api.get_model_status",
            return_value={"status": "pending"},
        ):
            response = client.get("/api/v1/system/readiness")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertTrue(data["api_ready"])
        self.assertFalse(data["dataset_ready"])
        self.assertEqual(data["dataset_status"], "invalid")
        self.assertIn(
            "Hyperspectral dataset file is missing.",
            data["dataset_errors"],
        )
        self.assertFalse(data["model_checkpoints_available"])
        self.assertEqual(data["model_status"], "pending")
        self.assertFalse(data["ml_inference_configured"])
        self.assertFalse(data["prediction_ready"])
        self.assertEqual(data["compatibility_status"], "unverified")



class TestModelService(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.model_directory = Path(self.temp_dir.name)

        self.model_paths = {
            "3d_cnn": self.model_directory / "cnn3d_best.pth",
            "vision_transformer": self.model_directory / "vit_best.pth",
        }

        self.patcher = patch(
            "backend.app.services.model_service.MODEL_PATHS",
            self.model_paths,
        )
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.temp_dir.cleanup()

    def test_both_models_missing(self):
        result = get_model_status()
        self.assertEqual(result["status"], "pending")

    def test_only_cnn_model_available(self):
        self.model_paths["3d_cnn"].touch()

        result = get_model_status()

        self.assertEqual(result["status"], "pending")
        self.assertTrue(result["models"]["3d_cnn"]["available"])
        self.assertFalse(
            result["models"]["vision_transformer"]["available"]
        )

    def test_both_models_available(self):
        self.model_paths["3d_cnn"].touch()
        self.model_paths["vision_transformer"].touch()

        result = get_model_status()

        self.assertEqual(result["status"], "checkpoints_available")



class TestDatasetValidationService(unittest.TestCase):



    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

        self.dataset_path = self.temp_path / "test_dataset.h5"
        self.class_names_path = self.temp_path / "class_names.txt"

        self.class_names_path.write_text(
            "0: healthy\n1: fungal\n",
            encoding="utf-8",
        )

        self.dataset_patcher = patch(
            "backend.app.services.dataset_validation_service.DATASET_PATH",
            self.dataset_path,
        )
        self.class_path_patcher = patch(
            "backend.app.services.dataset_validation_service.CLASS_NAMES_PATH",
            self.class_names_path,
        )
        self.names_patcher = patch(
            "backend.app.services.dataset_validation_service.load_class_names",
            return_value={0: "healthy", 1: "fungal"},
        )

        self.dataset_patcher.start()
        self.class_path_patcher.start()
        self.names_patcher.start()

        images = np.ones((2, 2, 2, 2), dtype=np.float32)
        labels = np.array([0, 1], dtype=np.int64)
        wavelengths = np.array([400.0, 500.0])

        with h5py.File(self.dataset_path, "w") as file:
            file.create_dataset("images", data=images)
            file.create_dataset("labels", data=labels)
            file.create_dataset("wavelengths", data=wavelengths)

    def tearDown(self):
        self.names_patcher.stop()
        self.class_path_patcher.stop()
        self.dataset_patcher.stop()
        self.temp_dir.cleanup()


    def test_dataset_validation(self):
        result = validate_dataset()
        self.assertTrue(result["valid"])
        self.assertEqual(result["status"], "valid")

    def test_dataset_dimensions(self):
        result = validate_dataset()
        details = result["details"]

        self.assertEqual(details["image_shape"], [2, 2, 2, 2])
        self.assertEqual(details["label_shape"], [2])
        self.assertEqual(details["wavelength_shape"], [2])


class TestDatasetNumericalQuality(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

        self.dataset_path = self.temp_path / "test_dataset.h5"
        self.class_names_path = self.temp_path / "class_names.txt"

        self.class_names_path.write_text(
            "0: healthy\n1: fungal\n",
            encoding="utf-8",
        )

        self.dataset_patcher = patch(
            "backend.app.services.dataset_validation_service.DATASET_PATH",
            self.dataset_path,
        )

        self.class_path_patcher = patch(
            "backend.app.services.dataset_validation_service.CLASS_NAMES_PATH",
            self.class_names_path,
        )

        self.names_patcher = patch(
            "backend.app.services.dataset_validation_service.load_class_names",
            return_value={0: "healthy", 1: "fungal"},
        )

        self.dataset_patcher.start()
        self.class_path_patcher.start()
        self.names_patcher.start()

    def tearDown(self):
        self.names_patcher.stop()
        self.class_path_patcher.stop()
        self.dataset_patcher.stop()
        self.temp_dir.cleanup()

    def create_test_dataset(self, images, wavelengths=None):
        if wavelengths is None:
            wavelengths = np.array([400.0, 500.0])

        labels = np.array([0, 1], dtype=np.int64)

        with h5py.File(self.dataset_path, "w") as file:
            file.create_dataset("images", data=images)
            file.create_dataset("labels", data=labels)
            file.create_dataset("wavelengths", data=wavelengths)

    def test_valid_numerical_data(self):
        images = np.ones((2, 2, 2, 2), dtype=np.float32)

        self.create_test_dataset(images)

        result = validate_dataset()

        self.assertTrue(result["valid"])
        self.assertTrue(result["checks"]["image_values_are_finite"])
        self.assertTrue(
            result["checks"]["image_values_in_expected_range"]
        )
        self.assertTrue(result["checks"]["wavelengths_are_finite"])
        self.assertTrue(
            result["checks"]["wavelengths_are_strictly_increasing"]
        )

    def test_nan_and_infinite_image_values(self):
        images = np.ones((2, 2, 2, 2), dtype=np.float32)

        images[0, 0, 0, 0] = np.nan
        images[1, 0, 0, 0] = np.inf

        self.create_test_dataset(images)

        result = validate_dataset()

        self.assertFalse(result["valid"])
        self.assertFalse(result["checks"]["image_values_are_finite"])

        quality = result["details"]["image_quality"]

        self.assertEqual(quality["nan_count"], 1)
        self.assertEqual(quality["infinite_count"], 1)

    def test_image_values_outside_expected_range(self):
        images = np.ones((2, 2, 2, 2), dtype=np.float32)

        images[0, 0, 0, 0] = -0.1
        images[1, 0, 0, 0] = 1.2

        self.create_test_dataset(images)

        result = validate_dataset()

        self.assertFalse(result["valid"])
        self.assertFalse(
            result["checks"]["image_values_in_expected_range"]
        )

    def test_wavelengths_not_strictly_increasing(self):
        images = np.ones((2, 2, 2, 2), dtype=np.float32)

        wavelengths = np.array([500.0, 400.0])

        self.create_test_dataset(images, wavelengths)

        result = validate_dataset()

        self.assertFalse(result["valid"])
        self.assertFalse(
            result["checks"]["wavelengths_are_strictly_increasing"]
        )


class TestDatasetQualityReportAPI(unittest.TestCase):

    @patch("backend.app.routes.api.validate_dataset")
    def test_quality_report_with_valid_dataset(self, mock_validate):
        mock_validate.return_value = {
            "status": "valid",
            "valid": True,
            "checks": {
                "check_one": True,
                "check_two": True,
            },
            "details": {
                "image_quality": {"nan_count": 0},
                "wavelength_quality": {
                    "strictly_increasing": True
                },
            },
            "errors": [],
        }

        response = client.get("/api/v1/dataset/quality-report")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertTrue(data["dataset_valid"])
        self.assertEqual(data["passed_checks"], 2)
        self.assertEqual(data["failed_checks"], 0)

    @patch("backend.app.routes.api.validate_dataset")
    def test_quality_report_with_invalid_dataset(self, mock_validate):
        mock_validate.return_value = {
            "status": "invalid",
            "valid": False,
            "checks": {
                "check_one": True,
                "check_two": False,
            },
            "details": {
                "image_quality": {},
                "wavelength_quality": {},
            },
            "errors": ["Invalid image values"],
        }

        response = client.get("/api/v1/dataset/quality-report")

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertFalse(data["dataset_valid"])
        self.assertEqual(data["passed_checks"], 1)
        self.assertEqual(data["failed_checks"], 1)


if __name__ == "__main__":
    unittest.main()
