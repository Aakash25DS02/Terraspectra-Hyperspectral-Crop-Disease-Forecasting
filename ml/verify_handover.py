"""Verify TerraSpectra ML handover files."""

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/real/kaggle_2026"
CHECKPOINT = ROOT / (
    "checkpoints/real/"
    "hybrid_wheat_regularized_20epochs_best.pth"
)

EXPECTED_SHA256 = (
    "8a844bed5df6fd49be9f4ae1fca595a9c"
    "0eb8be116d58c4d73d90154dc13c3ca"
)


def verify_handover():
    errors = []

    print("=" * 55)
    print("TERRASPECTRA - ML HANDOVER VERIFICATION")
    print("=" * 55)

    required = {
        "Final model checkpoint": CHECKPOINT,
        "Clean manifest": DATA / "clean_train_manifest.csv",
        "Training manifest": DATA / "train_manifest.csv",
        "Validation manifest": DATA / "val_manifest.csv",
    }

    for name, path in required.items():
        if path.is_file() and path.stat().st_size > 0:
            print(f"[PASS] {name}")
        else:
            print(f"[FAIL] {name}")
            errors.append(name)

    if CHECKPOINT.is_file():
        with CHECKPOINT.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()

        if digest == EXPECTED_SHA256:
            print("[PASS] Checkpoint integrity")
        else:
            print("[FAIL] Checkpoint checksum mismatch")
            errors.append("Checkpoint integrity")

    expected_counts = {
        "clean_train_manifest.csv": 575,
        "train_manifest.csv": 460,
        "val_manifest.csv": 115,
    }

    for filename, expected in expected_counts.items():
        manifest = DATA / filename

        if not manifest.is_file():
            continue

        with manifest.open(newline="") as file:
            rows = list(csv.DictReader(file))

        missing = [
            row.get("filepath", "")
            for row in rows
            if not row.get("filepath")
            or not (ROOT / row["filepath"]).is_file()
        ]

        print(f"\nManifest: {filename}")
        print(f"Expected samples: {expected}")
        print(f"Available records: {len(rows)}")
        print(f"Missing images: {len(missing)}")

        if len(rows) != expected or missing:
            errors.append(filename)
            print("[FAIL] Dataset verification")
        else:
            print("[PASS] Dataset verification")

    print("\n" + "=" * 55)

    if errors:
        print("STATUS: HANDOVER INCOMPLETE")
        print("Failed checks:", len(errors))
        return 1

    print("STATUS: HANDOVER VERIFIED")
    print("Required ML files are ready for integration testing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(verify_handover())
