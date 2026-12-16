import torch


class HyperspectralSpatialAugmentation:

    def __init__(
        self,
        horizontal_flip_probability=0.5,
        vertical_flip_probability=0.5,
        rotation_probability=0.5,
    ):

        probabilities = [
            horizontal_flip_probability,
            vertical_flip_probability,
            rotation_probability,
        ]

        if not all(0.0 <= p <= 1.0 for p in probabilities):
            raise ValueError(
                "Probabilities must be between 0 and 1"
            )

        self.horizontal_flip_probability = (
            horizontal_flip_probability
        )

        self.vertical_flip_probability = (
            vertical_flip_probability
        )

        self.rotation_probability = rotation_probability

    def __call__(self, image):

        if not isinstance(image, torch.Tensor):
            raise TypeError("Expected a PyTorch tensor")

        if image.ndim != 4 or image.shape[0] != 1:
            raise ValueError(
                "Expected shape (1, bands, height, width)"
            )

        if image.shape[-2] != image.shape[-1]:
            raise ValueError("Expected a square spatial patch")

        if torch.rand(()).item() < self.horizontal_flip_probability:

            image = torch.flip(
                image,
                dims=(-1,),
            )

        if torch.rand(()).item() < self.vertical_flip_probability:

            image = torch.flip(
                image,
                dims=(-2,),
            )

        if torch.rand(()).item() < self.rotation_probability:

            k = torch.randint(
                low=1,
                high=4,
                size=(1,),
            ).item()

            image = torch.rot90(
                image,
                k=k,
                dims=(-2, -1),
            )

        return image.contiguous()


def main():

    torch.manual_seed(42)

    augmentation = HyperspectralSpatialAugmentation()

    image = torch.randn(1, 125, 32, 32)

    original = image.clone()

    augmented = augmentation(image)

    assert augmented.shape == image.shape
    assert augmented.dtype == image.dtype
    assert torch.isfinite(augmented).all()

    assert torch.equal(image, original)

    original_sorted = torch.sort(
        original.flatten(start_dim=2),
        dim=-1,
    ).values

    augmented_sorted = torch.sort(
        augmented.flatten(start_dim=2),
        dim=-1,
    ).values

    assert torch.equal(
        original_sorted,
        augmented_sorted,
    )

    print("=" * 60)
    print("TERRASPECTRA SPATIAL AUGMENTATION TEST")
    print("=" * 60)

    print("Original shape:", tuple(image.shape))
    print("Augmented shape:", tuple(augmented.shape))
    print("Data type:", augmented.dtype)
    print("Shape preservation: PASSED")
    print("Finite values: PASSED")
    print("Original tensor preservation: PASSED")
    print("Spectral band pixel preservation: PASSED")

    print("=" * 60)
    print("SPATIAL AUGMENTATION TEST PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    main()
