import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, classification_report, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, TensorDataset

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.config import DATA_DIR
from app.ml.cnn_model import (
    CLASS_NAMES,
    FOLDER_TO_CLASS,
    IMAGENET_MEAN,
    IMAGENET_STD,
    IMG_SIZE,
    PlantDiseaseCNN,
)

DOWNLOADS_ROOT = Path(r"C:\Users\nares\Downloads")
MODEL_DIR = DATA_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)
MODEL_PATH = MODEL_DIR / "plant_disease_cnn.pt"
METRICS_PATH = MODEL_DIR / "model_metrics.json"
CACHE_PATH = DATA_DIR / "dataset_cache_128.npz"


def _load_one_image(args: tuple[Path, int]):
    path, label_idx = args
    try:
        with Image.open(path) as img:
            img.draft("RGB", (IMG_SIZE * 2, IMG_SIZE * 2))
            rgb = img.convert("RGB").resize((IMG_SIZE, IMG_SIZE), Image.Resampling.BILINEAR)
            arr = np.asarray(rgb, dtype=np.uint8)
        return arr, label_idx
    except Exception:
        return None


def load_dataset(use_cache: bool = True):
    if use_cache and CACHE_PATH.exists():
        print(f"Loading cached dataset from {CACHE_PATH} ...")
        data = np.load(CACHE_PATH)
        return data["X"], data["y"]

    tasks = []
    for folder_name, class_name in FOLDER_TO_CLASS.items():
        folder_path = DOWNLOADS_ROOT / folder_name
        if not folder_path.exists():
            matches = [p for p in DOWNLOADS_ROOT.iterdir() if p.is_dir() and p.name.lower() == folder_name]
            if matches:
                folder_path = matches[0]
            else:
                raise FileNotFoundError(f"Dataset folder not found: {folder_path}")

        label_idx = CLASS_NAMES.index(class_name)
        for p in folder_path.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
                tasks.append((p, label_idx))

    print(f"Preprocessing {len(tasks)} images to {IMG_SIZE}x{IMG_SIZE}...")
    X_list, y_list = [], []
    with ThreadPoolExecutor(max_workers=8) as pool:
        for res in pool.map(_load_one_image, tasks):
            if res is not None:
                X_list.append(res[0])
                y_list.append(res[1])

    X = np.stack(X_list, axis=0)
    y = np.array(y_list, dtype=np.int64)
    np.savez_compressed(CACHE_PATH, X=X, y=y)
    return X, y


def _normalize(x: torch.Tensor) -> torch.Tensor:
    mean = torch.tensor(IMAGENET_MEAN, device=x.device).view(1, 3, 1, 1)
    std = torch.tensor(IMAGENET_STD, device=x.device).view(1, 3, 1, 1)
    return (x - mean) / std


def _augment_batch(xb: torch.Tensor) -> torch.Tensor:
    if torch.rand(1).item() < 0.5:
        xb = torch.flip(xb, dims=[3])
    if torch.rand(1).item() < 0.5:
        xb = torch.flip(xb, dims=[2])
    scale = 0.88 + 0.24 * torch.rand(xb.size(0), 1, 1, 1, device=xb.device)
    xb = torch.clamp(xb * scale, 0.0, 1.0)
    return _normalize(xb)


def train():
    torch.manual_seed(42)
    np.random.seed(42)

    X_raw, y = load_dataset(use_cache=True)
    X_train_u8, X_val_u8, y_train, y_val = train_test_split(
        X_raw, y, test_size=0.20, random_state=42, stratify=y
    )

    X_train = torch.from_numpy(X_train_u8).permute(0, 3, 1, 2).float() / 255.0
    X_val = _normalize(torch.from_numpy(X_val_u8).permute(0, 3, 1, 2).float() / 255.0)
    y_train_t = torch.from_numpy(y_train)

    counts = np.bincount(y_train, minlength=len(CLASS_NAMES)).astype(np.float32)
    class_weights = torch.tensor(counts.sum() / (len(CLASS_NAMES) * counts), dtype=torch.float32)

    train_loader = DataLoader(TensorDataset(X_train, y_train_t), batch_size=32, shuffle=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = PlantDiseaseCNN(num_classes=len(CLASS_NAMES), pretrained=True).to(device)
    criterion = nn.CrossEntropyLoss(weight=class_weights.to(device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=1e-4)
    epochs = 10
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    best_f1 = -1.0
    best_state = None
    best_metrics = {}

    print(f"Fine-tuning MobileNetV2 Transfer Learning on {device} | Train={len(X_train)}, Val={len(X_val)} | Epochs={epochs}")
    t_start = time.time()

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for xb, yb in train_loader:
            xb, yb = _augment_batch(xb.to(device)), yb.to(device)
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * xb.size(0)
        scheduler.step()

        model.eval()
        with torch.no_grad():
            val_logits = model(X_val.to(device))
            val_preds = torch.argmax(val_logits, dim=1).cpu().numpy()

        acc = float(accuracy_score(y_val, val_preds))
        prec, rec, f1, _ = precision_recall_fscore_support(y_val, val_preds, average="macro", zero_division=0)
        print(
            f"Epoch {epoch:02d}/{epochs} | Loss={total_loss/len(X_train):.4f} | "
            f"Val Acc={acc*100:.2f}% | Macro F1={f1:.4f}"
        )

        if f1 > best_f1:
            best_f1 = float(f1)
            best_state = {k: v.cpu() for k, v in model.state_dict().items()}
            report = classification_report(y_val, val_preds, target_names=CLASS_NAMES, output_dict=True, zero_division=0)
            best_metrics = {
                "architecture": "MobileNetV2 Transfer Learning + PlantVillage 38-Class + CLIP ViT-B/32",
                "local_backbone": "MobileNetV2 (ImageNet Transfer Learning)",
                "dataset_total_images": int(len(X_raw)),
                "train_images": int(len(X_train)),
                "val_images": int(len(X_val)),
                "split": "80-20 stratified",
                "img_size": IMG_SIZE,
                "classes": CLASS_NAMES,
                "val_accuracy": round(acc, 4),
                "mean_precision": round(float(prec), 4),
                "mean_recall": round(float(rec), 4),
                "mean_f1": round(float(f1), 4),
                "per_class": {
                    c: {
                        "precision": round(report[c]["precision"], 4),
                        "recall": round(report[c]["recall"], 4),
                        "f1": round(report[c]["f1-score"], 4),
                        "support": int(report[c]["support"]),
                    }
                    for c in CLASS_NAMES
                },
                "training_seconds": round(time.time() - t_start, 1),
            }

    torch.save({"state_dict": best_state, "classes": CLASS_NAMES, "img_size": IMG_SIZE, "backbone": "mobilenet_v2"}, MODEL_PATH)
    METRICS_PATH.write_text(json.dumps(best_metrics, indent=2))
    print(f"\nSaved transfer-learned MobileNetV2 to {MODEL_PATH}")
    print(f"Best Val Accuracy: {best_metrics['val_accuracy']*100:.2f}% | Mean F1: {best_metrics['mean_f1']:.4f}")


if __name__ == "__main__":
    train()
