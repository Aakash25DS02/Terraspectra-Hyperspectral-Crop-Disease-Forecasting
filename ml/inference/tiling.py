from dataclasses import dataclass
from numbers import Integral

import numpy as np


@dataclass(frozen=True)
class Tile:
    row: int
    col: int
    valid_height: int
    valid_width: int
    data: np.ndarray


def tile_positions(length, tile_size=32, overlap=0):
    if not all(
        isinstance(v, Integral)
        for v in (length, tile_size, overlap)
    ):
        raise ValueError("Tile dimensions must be integers")

    if length <= 0 or tile_size <= 0:
        raise ValueError("Dimensions must be positive")

    if not 0 <= overlap < tile_size:
        raise ValueError("Invalid overlap")

    if length <= tile_size:
        return [0]

    stride = tile_size - overlap

    positions = list(
        range(0, length - tile_size + 1, stride)
    )

    last_position = length - tile_size

    if positions[-1] != last_position:
        positions.append(last_position)

    return positions


def extract_tiles(cube, tile_size=32, overlap=0):
    cube = np.asarray(cube)

    if cube.ndim != 3:
        raise ValueError(
            "Expected cube shape: bands, height, width"
        )

    bands, height, width = cube.shape

    if bands != 125:
        raise ValueError("Expected 125 usable spectral bands")

    rows = tile_positions(height, tile_size, overlap)
    cols = tile_positions(width, tile_size, overlap)

    for row in rows:
        for col in cols:
            patch = cube[
                :,
                row:row + tile_size,
                col:col + tile_size
            ]

            valid_height = patch.shape[1]
            valid_width = patch.shape[2]

            if patch.shape[1:] != (tile_size, tile_size):
                patch = np.pad(
                    patch,
                    (
                        (0, 0),
                        (0, tile_size - valid_height),
                        (0, tile_size - valid_width)
                    ),
                    mode="edge"
                )

            yield Tile(
                row=row,
                col=col,
                valid_height=valid_height,
                valid_width=valid_width,
                data=np.ascontiguousarray(patch)
            )
