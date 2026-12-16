
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import rasterio
from rasterio.errors import RasterioIOError


MAX_UPLOAD_BYTES = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {".tif", ".tiff"}

CHUNK_SIZE = 64 * 1024


class UploadValidationError(Exception):

    def __init__(self, code, message, status_code):

        super().__init__(message)

        self.code = code
        self.message = message
        self.status_code = status_code


@contextmanager
def prepare_uploaded_image(upload):

    filename = upload.filename or ""

    filename = filename.replace("\\", "/")
    filename = Path(filename).name

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        raise UploadValidationError(
            "UNSUPPORTED_FORMAT",
            "Only TIFF hyperspectral images are supported.",
            415
        )

    with TemporaryDirectory(
        prefix="terraspectra_upload_"
    ) as directory:

        image_path = Path(directory) / filename

        total_bytes = 0

        with image_path.open("wb") as destination:

            while True:

                chunk = upload.file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_bytes += len(chunk)

                if total_bytes > MAX_UPLOAD_BYTES:

                    raise UploadValidationError(
                        "FILE_TOO_LARGE",
                        "Maximum upload size is 5 MiB.",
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

            with rasterio.open(
                image_path,
                driver="GTiff"
            ) as source:

                if source.driver != "GTiff":

                    raise UploadValidationError(
                        "INVALID_FORMAT",
                        "The file is not a valid TIFF image.",
                        415
                    )

                if source.width != 32 or source.height != 32:

                    raise UploadValidationError(
                        "INVALID_DIMENSIONS",
                        "Image dimensions must be 32 x 32.",
                        422
                    )

                if source.count not in (125, 126):

                    raise UploadValidationError(
                        "INVALID_SPECTRAL_BANDS",
                        "Image must contain 125 or 126 bands.",
                        422
                    )

                if any(
                    dtype != "uint16"
                    for dtype in source.dtypes
                ):

                    raise UploadValidationError(
                        "INVALID_PIXEL_TYPE",
                        "Image pixels must use uint16 format.",
                        422
                    )

                image = source.read()

                # Validate the optional 126th band.
                if source.count == 126:

                    if not np.all(image[-1] == 65535):

                        raise UploadValidationError(
                            "INVALID_INPUT",
                            "The additional spectral band must contain only 65535.",
                            422
                        )

                    image = image[:125]

                # Reject images containing only zero values.
                if not np.any(image):

                    raise UploadValidationError(
                        "INVALID_INPUT",
                        "Image contains only zero values.",
                        422
                    )

        except RasterioIOError as exc:

            raise UploadValidationError(
                "INVALID_IMAGE",
                "Unable to read the uploaded TIFF image.",
                422
            ) from exc

        yield image_path
