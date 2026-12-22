import numpy as np
from fastapi.testclient import TestClient
from rasterio.io import MemoryFile

from backend.app.main import app


client = TestClient(app)


def create_test_tiff(width=32, height=32, bands=125):
    with MemoryFile() as memfile:
        with memfile.open(
            driver="GTiff",
            width=width,
            height=height,
            count=bands,
            dtype="uint16",
        ) as dataset:
            dataset.write(
                np.ones((bands, height, width), dtype=np.uint16)
            )

        return memfile.read()


def test_valid_hyperspectral_upload():
    response = client.post(
        "/api/v1/upload/validate",
        files={
            "file": (
                "test_hyperspectral.tif",
                create_test_tiff(),
                "image/tiff",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["valid"] is True
    assert response.json()["image"]["spectral_bands"] == 125
    assert response.json()["prediction_status"] == "not_run"


def test_unsupported_file_format():
    response = client.post(
        "/api/v1/upload/validate",
        files={
            "file": ("test.jpg", b"invalid image", "image/jpeg")
        },
    )

    assert response.status_code == 415
    assert response.json()["detail"]["code"] == "UNSUPPORTED_FORMAT"


def test_invalid_image_dimensions():
    response = client.post(
        "/api/v1/upload/validate",
        files={
            "file": (
                "wrong_dimensions.tif",
                create_test_tiff(width=64, height=64),
                "image/tiff",
            )
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_DIMENSIONS"