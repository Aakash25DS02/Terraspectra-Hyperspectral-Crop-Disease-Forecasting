
import h5py
import numpy as np

from ml.preprocessing.dataset_loader import (
    DATASET_PATH,
    CLASS_NAMES_PATH,
    load_class_names,
)


def validate_dataset():
    """
    Validate dataset structure, metadata and numerical quality.
    Reads images in batches and never modifies the original dataset.
    """

    checks = {}
    errors = []
    details = {}

    # Check required files
    checks["dataset_file_exists"] = DATASET_PATH.is_file()
    checks["class_names_file_exists"] = CLASS_NAMES_PATH.is_file()

    if not checks["dataset_file_exists"]:
        errors.append("Hyperspectral dataset file is missing.")

    if not checks["class_names_file_exists"]:
        errors.append("Class names file is missing.")

    if errors:
        return {
            "status": "invalid",
            "valid": False,
            "checks": checks,
            "details": details,
            "errors": errors,
        }

    # Load class names
    try:
        class_names = load_class_names()
    except Exception as exc:
        return {
            "status": "invalid",
            "valid": False,
            "checks": checks,
            "details": details,
            "errors": [f"Unable to load class names: {exc}"],
        }

    try:
        with h5py.File(DATASET_PATH, "r") as file:

            required_datasets = [
                "images",
                "labels",
                "wavelengths",
            ]

            missing_datasets = [
                name for name in required_datasets
                if name not in file
            ]

            checks["required_datasets_present"] = (
                len(missing_datasets) == 0
            )

            if missing_datasets:
                errors.append(
                    "Missing HDF5 datasets: "
                    + ", ".join(missing_datasets)
                )

                return {
                    "status": "invalid",
                    "valid": False,
                    "checks": checks,
                    "details": details,
                    "errors": errors,
                }

            images = file["images"]
            labels = file["labels"]
            wavelengths = file["wavelengths"]

            image_shape = images.shape
            label_shape = labels.shape
            wavelength_shape = wavelengths.shape

            details = {
                "image_shape": list(image_shape),
                "label_shape": list(label_shape),
                "wavelength_shape": list(wavelength_shape),
                "image_dtype": str(images.dtype),
                "label_dtype": str(labels.dtype),
                "wavelength_dtype": str(wavelengths.dtype),
            }

            # Image dimension checks
            checks["image_dimensions_valid"] = (
                len(image_shape) == 4
                and all(dimension > 0 for dimension in image_shape)
            )

            if not checks["image_dimensions_valid"]:
                errors.append(
                    "Images must have four positive dimensions."
                )

            # Label dimension checks
            checks["label_dimensions_valid"] = (
                len(label_shape) == 1
                and len(image_shape) == 4
                and label_shape[0] == image_shape[0]
            )

            if not checks["label_dimensions_valid"]:
                errors.append(
                    "Label count must match the number of images."
                )

            # Wavelength dimension checks
            checks["wavelength_dimensions_valid"] = (
                len(wavelength_shape) == 1
                and len(image_shape) == 4
                and wavelength_shape[0] == image_shape[3]
            )

            if not checks["wavelength_dimensions_valid"]:
                errors.append(
                    "Wavelength count must match spectral bands."
                )

            # Class mapping checks
            labels_are_integer = np.issubdtype(
                labels.dtype, np.integer
            )

            checks["labels_are_integer"] = bool(labels_are_integer)

            if not labels_are_integer:
                errors.append("Labels must contain integer values.")

            elif len(label_shape) == 1:
                unique_labels = sorted(set(labels[:].tolist()))

                unknown_labels = [
                    int(label)
                    for label in unique_labels
                    if int(label) not in class_names
                ]

                checks["all_labels_have_class_names"] = (
                    len(unknown_labels) == 0
                )

                details["class_names"] = {
                    str(key): value
                    for key, value in class_names.items()
                }

                details["unique_labels"] = [
                    int(label) for label in unique_labels
                ]

                if unknown_labels:
                    errors.append(
                        "Class names missing for labels: "
                        + ", ".join(map(str, unknown_labels))
                    )

            else:
                checks["all_labels_have_class_names"] = False

            # Numerical image quality checks
            if (
                len(image_shape) == 4
                and all(dimension > 0 for dimension in image_shape)
            ):
                nan_count = 0
                infinite_count = 0
                minimum_value = float("inf")
                maximum_value = float("-inf")

                batch_size = 25

                for start in range(0, image_shape[0], batch_size):
                    end = min(start + batch_size, image_shape[0])

                    batch = images[start:end]

                    nan_count += int(np.isnan(batch).sum())
                    infinite_count += int(np.isinf(batch).sum())

                    if np.isfinite(batch).any():
                        minimum_value = min(
                            minimum_value,
                            float(np.nanmin(batch)),
                        )
                        maximum_value = max(
                            maximum_value,
                            float(np.nanmax(batch)),
                        )

                checks["image_values_are_finite"] = (
                    nan_count == 0 and infinite_count == 0
                )

                if not checks["image_values_are_finite"]:
                    errors.append(
                        "Image data contains NaN or infinite values."
                    )

                checks["image_values_in_expected_range"] = (
                    minimum_value >= 0.0
                    and maximum_value <= 1.0
                )

                if not checks["image_values_in_expected_range"]:
                    errors.append(
                        "Image values fall outside the expected range 0 to 1."
                    )

                details["image_quality"] = {
                    "nan_count": nan_count,
                    "infinite_count": infinite_count,
                    "minimum_value": (
                        minimum_value
                        if minimum_value != float("inf")
                        else None
                    ),
                    "maximum_value": (
                        maximum_value
                        if maximum_value != float("-inf")
                        else None
                    ),
                    "batch_size": batch_size,
                }

            # Wavelength quality checks
            if len(wavelength_shape) == 1 and wavelength_shape[0] > 0:
                wavelength_values = wavelengths[:]

                wavelengths_finite = bool(
                    np.isfinite(wavelength_values).all()
                )

                checks["wavelengths_are_finite"] = wavelengths_finite

                if not wavelengths_finite:
                    errors.append(
                        "Wavelength data contains NaN or infinite values."
                    )

                wavelengths_increasing = (
                    wavelengths_finite
                    and bool(
                        np.all(np.diff(wavelength_values) > 0)
                    )
                )

                checks["wavelengths_are_strictly_increasing"] = (
                    wavelengths_increasing
                )

                if not wavelengths_increasing:
                    errors.append(
                        "Wavelength values must be strictly increasing."
                    )

                details["wavelength_quality"] = {
                    "minimum_nm": float(
                        np.min(wavelength_values)
                    ) if wavelengths_finite else None,
                    "maximum_nm": float(
                        np.max(wavelength_values)
                    ) if wavelengths_finite else None,
                    "strictly_increasing": wavelengths_increasing,
                }

    except Exception as exc:
        errors.append(
            f"Unable to inspect HDF5 dataset: {exc}"
        )

    is_valid = (
        len(errors) == 0
        and all(checks.values())
    )

    return {
        "status": "valid" if is_valid else "invalid",
        "valid": is_valid,
        "checks": checks,
        "details": details,
        "errors": errors,
    }


if __name__ == "__main__":
    import json

    print(json.dumps(validate_dataset(), indent=4))
