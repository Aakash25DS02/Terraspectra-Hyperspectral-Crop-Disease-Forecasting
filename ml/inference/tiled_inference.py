import time

import numpy as np
import torch

from ml.inference.inference_service import InferenceService
from ml.inference.tiling import extract_tiles
from ml.inference.stitching import PredictionStitcher


class TiledInferenceEngine:

    def __init__(self, checkpoint_path=None, service=None):

        if service is not None:
            self.service = service
        elif checkpoint_path is None:
            self.service = InferenceService()
        else:
            self.service = InferenceService(
                checkpoint_path=checkpoint_path
            )

        self.predictor = self.service.predictor
        self.model = self.predictor.model
        self.device = self.predictor.device
        self.checkpoint = self.predictor.checkpoint

        self.classes = list(self.predictor.class_names)

        self.tile_size = int(self.checkpoint["patch_size"])
        self.num_bands = int(self.checkpoint["num_bands"])

        self.mean = np.asarray(
            self.checkpoint["band_mean"],
            dtype=np.float32
        ).reshape(self.num_bands, 1, 1)

        self.std = np.asarray(
            self.checkpoint["band_std"],
            dtype=np.float32
        ).reshape(self.num_bands, 1, 1)

        if (
            not np.all(np.isfinite(self.mean))
            or not np.all(np.isfinite(self.std))
            or np.any(self.std <= 0)
        ):
            raise ValueError("Invalid normalization statistics")

        self.model.eval()

    def predict_batch(self, tiles):

        if not tiles:
            raise ValueError("Empty tile batch")

        patches = []

        for tile in tiles:

            patch = tile.data.astype(np.float32)

            if not np.any(patch):
                raise ValueError("All-zero hyperspectral tile")

            patch = (patch - self.mean) / self.std

            if not np.all(np.isfinite(patch)):
                raise ValueError("Invalid normalized tile")

            patches.append(patch)

        batch = np.ascontiguousarray(
            np.stack(patches, axis=0)
        )

        tensor = torch.from_numpy(
            batch
        ).unsqueeze(1).to(self.device)

        with torch.inference_mode():

            logits = self.model(tensor)

            if logits.shape != (
                len(tiles), len(self.classes)
            ):
                raise ValueError("Invalid model output shape")

            probabilities = torch.softmax(
                logits, dim=1
            ).cpu().numpy()

        if not np.all(np.isfinite(probabilities)):
            raise ValueError("Invalid model probabilities")

        return probabilities

    def predict_tile(self, tile):

        return self.predict_batch([tile])[0]

    def predict(self, cube, overlap=16, batch_size=8):

        if (
            isinstance(batch_size, bool)
            or not isinstance(batch_size, int)
            or not 1 <= batch_size <= 16
        ):
            raise ValueError("Batch size must be between 1 and 16")

        start = time.perf_counter()

        cube = np.asarray(cube)

        if cube.ndim != 3:
            raise ValueError("Expected bands, height, width")

        if cube.dtype != np.uint16:
            raise ValueError("Expected uint16 hyperspectral data")

        if cube.shape[0] == self.num_bands + 1:

            if not np.all(cube[-1] == 65535):
                raise ValueError("Invalid additional spectral band")

            cube = cube[:-1]

        if cube.shape[0] != self.num_bands:
            raise ValueError("Invalid spectral band count")

        _, height, width = cube.shape

        stitcher = PredictionStitcher(
            height, width, len(self.classes)
        )

        tile_count = 0
        pending = []

        for tile in extract_tiles(
            cube,
            tile_size=self.tile_size,
            overlap=overlap
        ):

            pending.append(tile)

            if len(pending) == batch_size:

                probabilities = self.predict_batch(pending)

                for item, prediction in zip(
                    pending, probabilities
                ):
                    stitcher.add(item, prediction)

                tile_count += len(pending)
                pending.clear()

        if pending:

            probabilities = self.predict_batch(pending)

            for item, prediction in zip(
                pending, probabilities
            ):
                stitcher.add(item, prediction)

            tile_count += len(pending)

        result = stitcher.finalize()

        result.update({
            "classes": self.classes,
            "device": str(self.device),
            "height": height,
            "width": width,
            "tile_count": tile_count,
            "batch_size": batch_size,
            "overlap": overlap,
            "confidence_calibrated": False,
            "processing_time_ms": round(
                (time.perf_counter() - start) * 1000, 3
            )
        })

        return result
