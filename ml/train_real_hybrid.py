import argparse
import csv
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ml.dataset.real_data_loader import (
    RealHyperspectralDataset,
)

from ml.dataset.hyperspectral_augmentation import (
    HyperspectralSpatialAugmentation,
)

from ml.hybrid_cnn_vit import (
    HyperspectralHybridCNNViT,
)

from ml.utils.load_pretrained_cnn import (
    load_pretrained_cnn,
)


SEED = 42
BATCH_SIZE = 4
CNN_LR = 0.00001
NEW_LAYERS_LR = 0.0001

CLASS_NAMES = ["Healthy", "Rust", "Other"]


def run_epoch(
    model,
    loader,
    criterion,
    device,
    optimizer=None,
):

    training = optimizer is not None

    model.train(training)

    total_loss = 0.0
    total_correct = 0
    total_samples = 0

    with torch.set_grad_enabled(training):

        for images, labels in loader:

            images = images.to(device)
            labels = labels.to(device).long()

            if training:
                optimizer.zero_grad(set_to_none=True)

            logits = model(images)

            loss = criterion(logits, labels)

            if not torch.isfinite(loss):
                raise RuntimeError(
                    "Non-finite training or validation loss."
                )

            if training:
                loss.backward()
                optimizer.step()

            total_loss += (
                loss.item() * labels.size(0)
            )

            total_correct += (
                logits.argmax(dim=1) == labels
            ).sum().item()

            total_samples += labels.size(0)

    return (
        total_loss / total_samples,
        total_correct / total_samples,
    )


def main():

    parser = argparse.ArgumentParser(
        description="Train TerraSpectra hybrid CNN-ViT"
    )

    parser.add_argument(
        "--epochs",
        type=int,
        default=2,
    )

    parser.add_argument(
        "--run-name",
        type=str,
        default="smoke",
    )

    parser.add_argument(
        "--optimizer",
        choices=["adam", "adamw"],
        default="adam",
    )

    parser.add_argument(
        "--scheduler",
        choices=["none", "cosine"],
        default="none",
    )

    parser.add_argument(
        "--weight-decay",
        type=float,
        default=0.0,
    )

    parser.add_argument(
        "--min-lr-ratio",
        type=float,
        default=0.1,
    )

    parser.add_argument(
        "--augmentation",
        action="store_true",
        help="Enable training-only spatial augmentation",
    )

    parser.add_argument(
        "--label-smoothing",
        type=float,
        default=0.0,
    )

    args = parser.parse_args()

    if (
        not math.isfinite(args.label_smoothing)
        or not 0.0 <= args.label_smoothing < 1.0
    ):
        parser.error(
            "Label smoothing must be between 0 and 1."
        )

    if (
        not math.isfinite(args.weight_decay)
        or args.weight_decay < 0
    ):
        parser.error("Weight decay must be finite and non-negative.")

    if not 0.0 <= args.min_lr_ratio <= 1.0:
        parser.error("Minimum LR ratio must be between 0 and 1.")

    if args.epochs <= 0:
        parser.error("Epochs must be positive.")

    if (
        not args.run_name
        or not all(
            c.isalnum() or c in "_-"
            for c in args.run_name
        )
    ):
        parser.error("Invalid run name.")

    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)

    device = torch.device(
        "mps" if torch.backends.mps.is_available()
        else "cpu"
    )

    data_dir = ROOT / "data/real/kaggle_2026"

    stats_path = (
        data_dir / "band_normalization.npz"
    )

    train_manifest = (
        data_dir / "train_manifest.csv"
    )

    val_manifest = (
        data_dir / "val_manifest.csv"
    )

    pretrained_path = (
        ROOT / "checkpoints/real/"
        "cnn3d_wheat_standardized_best.pth"
    )

    for path in (
        stats_path,
        train_manifest,
        val_manifest,
        pretrained_path,
    ):
        if not path.is_file():
            raise FileNotFoundError(path)

    with np.load(
        stats_path,
        allow_pickle=False,
    ) as stats:

        band_mean = stats["mean"].astype(
            np.float32
        )

        band_std = stats["std"].astype(
            np.float32
        )

    assert band_mean.shape == (125,)
    assert band_std.shape == (125,)
    assert np.isfinite(band_mean).all()
    assert np.isfinite(band_std).all()
    assert (band_std > 0).all()

    augmentation = None

    if args.augmentation:

        augmentation = HyperspectralSpatialAugmentation(
            horizontal_flip_probability=0.5,
            vertical_flip_probability=0.5,
            rotation_probability=0.5,
        )

    train_dataset = RealHyperspectralDataset(
        train_manifest,
        normalization="per_band",
        stats_path=stats_path,
        transform=augmentation,
    )

    val_dataset = RealHyperspectralDataset(
        val_manifest,
        normalization="per_band",
        stats_path=stats_path,
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
        generator=torch.Generator().manual_seed(SEED),
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    model = HyperspectralHybridCNNViT(
        num_classes=3,
        num_bands=125,
        patch_size=32,
        embed_dim=256,
        num_heads=4,
        num_layers=2,
        feedforward_dim=512,
        transformer_dropout=0.1,
        classifier_dropout=0.3,
    )

    checkpoint = load_pretrained_cnn(
        model,
        pretrained_path,
    )

    for current, key in (
        (band_mean, "band_mean"),
        (band_std, "band_std"),
    ):

        expected = checkpoint[key]

        if isinstance(expected, torch.Tensor):
            expected = expected.cpu().numpy()

        np.testing.assert_array_equal(
            current,
            expected,
        )

    print("Normalization compatibility: PASSED")

    model = model.to(device)

    train_criterion = nn.CrossEntropyLoss(
        label_smoothing=args.label_smoothing,
    )

    val_criterion = nn.CrossEntropyLoss()

    new_parameters = (
        list(model.token_embedding.parameters())
        + list(model.transformer.parameters())
        + list(model.classifier.parameters())
    )

    optimizer_class = (
        torch.optim.AdamW
        if args.optimizer == "adamw"
        else torch.optim.Adam
    )

    optimizer = optimizer_class([
        {
            "params": model.cnn.parameters(),
            "lr": CNN_LR,
        },
        {
            "params": new_parameters,
            "lr": NEW_LAYERS_LR,
        },
    ], weight_decay=args.weight_decay)

    scheduler = None

    if args.scheduler == "cosine":

        def cosine_factor(epoch):

            return (
                args.min_lr_ratio
                + (1.0 - args.min_lr_ratio)
                * (1.0 + math.cos(
                    math.pi * epoch / args.epochs
                )) / 2.0
            )

        scheduler = torch.optim.lr_scheduler.LambdaLR(
            optimizer,
            lr_lambda=cosine_factor,
        )

    checkpoint_dir = ROOT / "checkpoints/real"
    report_dir = ROOT / "reports/real"

    checkpoint_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    report_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    checkpoint_path = (
        checkpoint_dir
        / f"hybrid_wheat_{args.run_name}_best.pth"
    )

    history_path = (
        report_dir
        / f"hybrid_wheat_{args.run_name}_history.csv"
    )

    if checkpoint_path.exists() or history_path.exists():
        raise FileExistsError(
            "Run already exists. Choose a new --run-name."
        )

    best_val_accuracy = -1.0
    best_epoch = 0

    total_parameters = sum(
        p.numel() for p in model.parameters()
    )

    print("\n" + "=" * 60)
    print("TERRASPECTRA HYBRID CNN-VIT TRAINING")
    print("=" * 60)

    print("Device:", device)
    print("Run name:", args.run_name)
    print("Training images:", len(train_dataset))
    print("Validation images:", len(val_dataset))
    print("Total parameters:", f"{total_parameters:,}")
    print("Epochs:", args.epochs)
    print("Batch size:", BATCH_SIZE)
    print("CNN learning rate:", CNN_LR)
    print("New layers learning rate:", NEW_LAYERS_LR)
    print("Normalization: per_band")
    print("Optimizer:", args.optimizer)
    print("Scheduler:", args.scheduler)
    print("Weight decay:", args.weight_decay)
    print("Minimum LR ratio:", args.min_lr_ratio)
    print("Training augmentation:", args.augmentation)
    print("Validation augmentation:", False)
    print("Label smoothing:", args.label_smoothing)
    print("Training loss: CrossEntropyLoss")
    print("Validation loss: CrossEntropyLoss (unsmoothed)")

    training_start = time.perf_counter()

    with history_path.open(
        "w",
        newline="",
    ) as history_file:

        writer = csv.writer(history_file)

        writer.writerow([
            "epoch",
            "train_loss",
            "train_accuracy",
            "val_loss",
            "val_accuracy",
            "epoch_seconds",
            "cnn_lr",
            "new_layers_lr",
        ])

        for epoch in range(1, args.epochs + 1):

            epoch_start = time.perf_counter()

            current_cnn_lr = optimizer.param_groups[0]["lr"]

            current_new_layers_lr = optimizer.param_groups[1]["lr"]

            train_loss, train_accuracy = run_epoch(
                model,
                train_loader,
                train_criterion,
                device,
                optimizer,
            )

            val_loss, val_accuracy = run_epoch(
                model,
                val_loader,
                val_criterion,
                device,
            )

            elapsed = (
                time.perf_counter() - epoch_start
            )

            print(
                f"Epoch {epoch}/{args.epochs} | "
                f"Train Loss: {train_loss:.4f} | "
                f"Train Acc: {train_accuracy:.4f} | "
                f"Val Loss: {val_loss:.4f} | "
                f"Val Acc: {val_accuracy:.4f} | "
                f"CNN LR: {current_cnn_lr:.8f} | "
                f"New LR: {current_new_layers_lr:.8f} | "
                f"Time: {elapsed:.1f}s",
                flush=True,
            )

            writer.writerow([
                epoch,
                train_loss,
                train_accuracy,
                val_loss,
                val_accuracy,
                elapsed,
                current_cnn_lr,
                current_new_layers_lr,
            ])

            history_file.flush()

            if val_accuracy > best_val_accuracy:

                best_val_accuracy = val_accuracy
                best_epoch = epoch

                torch.save({
                    "architecture": "hybrid_cnn_vit",
                    "model_state_dict": model.state_dict(),
                    "num_classes": 3,
                    "num_bands": 125,
                    "patch_size": 32,
                    "embed_dim": 256,
                    "num_heads": 4,
                    "num_layers": 2,
                    "feedforward_dim": 512,
                    "transformer_dropout": 0.1,
                    "classifier_dropout": 0.3,
                    "class_names": CLASS_NAMES,
                    "normalization": "per_band",
                    "band_mean": torch.from_numpy(band_mean),
                    "band_std": torch.from_numpy(band_std),
                    "epoch": best_epoch,
                    "val_accuracy": val_accuracy,
                    "val_loss": val_loss,
                    "seed": SEED,
                    "batch_size": BATCH_SIZE,
                    "augmentation": args.augmentation,
                    "augmentation_config": {
                        "horizontal_flip_probability": 0.5,
                        "vertical_flip_probability": 0.5,
                        "rotation_probability": 0.5,
                    } if args.augmentation else None,
                    "label_smoothing": args.label_smoothing,
                    "optimizer": args.optimizer,
                    "scheduler": args.scheduler,
                    "weight_decay": args.weight_decay,
                    "min_lr_ratio": args.min_lr_ratio,
                    "cnn_lr": CNN_LR,
                    "current_cnn_lr": current_cnn_lr,
                    "current_new_layers_lr": current_new_layers_lr,
                    "new_layers_lr": NEW_LAYERS_LR,
                    "pretrained_checkpoint": pretrained_path.name,
                }, checkpoint_path)

                print(
                    "Best checkpoint saved:",
                    checkpoint_path.name,
                    flush=True,
                )

            if scheduler is not None:
                scheduler.step()

    total_minutes = (
        time.perf_counter() - training_start
    ) / 60

    print("\n" + "=" * 60)
    print("HYBRID TRAINING COMPLETED")
    print("=" * 60)

    print("Best epoch:", best_epoch)

    print(
        f"Best validation accuracy: "
        f"{best_val_accuracy * 100:.2f}%"
    )

    print(
        f"Total training time: "
        f"{total_minutes:.2f} minutes"
    )

    print("Checkpoint:", checkpoint_path)
    print("Training history:", history_path)


if __name__ == "__main__":
    main()
