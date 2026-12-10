from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import rasterio
from rasterio.errors import RasterioIOError

from backend.app.services.upload_service import (
    UploadValidationError,
    ALLOWED_EXTENSIONS,
    CHUNK_SIZE
)

from ml.inference.spatial_inference import MAX_PIXELS


MAX_SPATIAL_UPLOAD_BYTES = 80 * 1024 * 1024


@contextmanager
def prepare_spatial_upload(upload):

    filename = upload.filename or ""
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        raise UploadValidationError(
            "UNSUPPORTED_FORMAT",
            "Only TIFF images are supported.",
            415
        )

    with TemporaryDirectory(
        prefix="terraspectra_spatial_"
    ) as directory:

        root = Path(directory)
        image_path = root / "input.tif"

        total_bytes = 0

        with image_path.open("wb") as destination:

            while True:

                chunk = upload.file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_bytes += len(chunk)

                if total_bytes > MAX_SPATIAL_UPLOAD_BYTES:

                    raise UploadValidationError(
                        "FILE_TOO_LARGE",
                        "Maximum spatial upload size is 80 MiB.",
                        413
                    )

                destination.write(chunk)

        if total_bytes == 0:

            raise UploadValidationError(
                "EMPTY_FILE",
                "The uploaded file is empty.",
                400
            )

        try:

            with rasterio.open(image_path) as source:

                if source.driver != "GTiff":

                    raise UploadValidationError(
                        "INVALID_FORMAT",
                        "Expected a valid TIFF image.",
                        415
                    )

                if (
                    source.width * source.height > MAX_PIXELS
                    or source.width > 512
                    or source.height > 512
                ):

                    raise UploadValidationError(
                        "INVALID_DIMENSIONS",
                        "Maximum raster dimensions are 512 x 512.",
                        422
                    )

                if source.count not in (125, 126):

                    raise UploadValidationError(
                        "INVALID_SPECTRAL_BANDS",
                        "Expected 125 or 126 spectral bands.",
                        422
                    )

                if any(
                    dtype != "uint16"
                    for dtype in source.dtypes
                ):

                    raise UploadValidationError(
                        "INVALID_PIXEL_TYPE",
                        "Expected uint16 hyperspectral pixels.",
                        422
                    )

        except RasterioIOError as exc:

            raise UploadValidationError(
                "INVALID_IMAGE",
                "Unable to read the uploaded TIFF.",
                422
            ) from exc

        yield image_path, root / "outputs"
