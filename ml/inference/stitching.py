import numpy as np


class PredictionStitcher:

    def __init__(self, height, width, num_classes=3):

        if min(height, width, num_classes) <= 0:
            raise ValueError("Invalid output dimensions")

        self.height = height
        self.width = width
        self.num_classes = num_classes

        self.probability_sum = np.zeros(
            (num_classes, height, width),
            dtype=np.float64
        )

        self.coverage = np.zeros(
            (height, width),
            dtype=np.int32
        )

    def add(self, tile, probabilities):

        probabilities = np.asarray(
            probabilities, dtype=np.float64
        )

        if probabilities.shape != (self.num_classes,):
            raise ValueError("Invalid probability shape")

        if not np.all(np.isfinite(probabilities)):
            raise ValueError("Non-finite probabilities")

        if np.any(probabilities < 0) or np.any(probabilities > 1):
            raise ValueError("Invalid probability values")

        if not np.isclose(
            probabilities.sum(), 1.0,
            atol=1e-6, rtol=0
        ):
            raise ValueError("Probabilities must sum to one")

        row = tile.row
        col = tile.col
        h = tile.valid_height
        w = tile.valid_width

        if (
            row < 0 or col < 0 or h <= 0 or w <= 0
            or row + h > self.height
            or col + w > self.width
        ):
            raise ValueError("Tile exceeds output dimensions")

        self.probability_sum[
            :, row:row + h, col:col + w
        ] += probabilities[:, None, None]

        self.coverage[
            row:row + h, col:col + w
        ] += 1

    def finalize(self):

        if np.any(self.coverage == 0):
            raise ValueError("Incomplete spatial coverage")

        probability_map = (
            self.probability_sum /
            self.coverage[None, :, :]
        ).astype(np.float32)

        class_map = np.argmax(
            probability_map, axis=0
        ).astype(np.int32)

        confidence_map = np.max(
            probability_map, axis=0
        )

        return {
            "probability_map": probability_map,
            "class_map": class_map,
            "confidence_map": confidence_map,
            "coverage_map": self.coverage.copy()
        }
