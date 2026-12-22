import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ml.hybrid_cnn_vit import HyperspectralHybridCNNViT


DEFAULT_CHECKPOINT = (
    ROOT / "checkpoints" / "real"
    / "hybrid_wheat_regularized_20epochs_best.pth"
)


def load_model(checkpoint_path=DEFAULT_CHECKPOINT):
    checkpoint_path = Path(checkpoint_path)

    if not checkpoint_path.is_file():
        raise FileNotFoundError(checkpoint_path)

    device = torch.device(
        "mps" if torch.backends.mps.is_available()
        else "cpu"
    )

    checkpoint = torch.load(
        checkpoint_path,
        map_location="cpu",
        weights_only=True
    )

    if checkpoint["architecture"] != "hybrid_cnn_vit":
        raise ValueError("Unsupported model architecture")

    if checkpoint["normalization"] != "per_band":
        raise ValueError("Unsupported normalization")

    model = HyperspectralHybridCNNViT(
        num_classes=checkpoint["num_classes"],
        num_bands=checkpoint["num_bands"],
        patch_size=checkpoint["patch_size"],
        embed_dim=checkpoint["embed_dim"],
        num_heads=checkpoint["num_heads"],
        num_layers=checkpoint["num_layers"],
        feedforward_dim=checkpoint["feedforward_dim"],
        transformer_dropout=checkpoint["transformer_dropout"],
        classifier_dropout=checkpoint["classifier_dropout"]
    )

    model.load_state_dict(
        checkpoint["model_state_dict"],
        strict=True
    )

    model = model.to(device)
    model.eval()

    return model, checkpoint, device


if __name__ == "__main__":
    model, checkpoint, device = load_model()

    print("=" * 50)
    print("TERRASPECTRA - INFERENCE MODEL LOADER")
    print("=" * 50)

    print("Device:", device)
    print("Architecture:", checkpoint["architecture"])
    print("Classes:", checkpoint["class_names"])
    print("Spectral bands:", checkpoint["num_bands"])
    print("Best epoch:", checkpoint["epoch"])
    print(
        f"Validation accuracy: "
        f"{checkpoint['val_accuracy'] * 100:.2f}%"
    )
    print("Parameters:", sum(
        p.numel() for p in model.parameters()
    ))

    sample = torch.zeros(
        1, 1,
        checkpoint["num_bands"],
        checkpoint["patch_size"],
        checkpoint["patch_size"],
        device=device
    )

    with torch.inference_mode():
        output = model(sample)

    assert output.shape == (1, checkpoint["num_classes"])
    assert torch.isfinite(output).all()

    print("Output shape:", tuple(output.shape))
    print("Model loading: PASSED")
    print("Inference smoke test: PASSED")
    print("=" * 50)
