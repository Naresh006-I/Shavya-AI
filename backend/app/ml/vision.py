import io
import json
import uuid
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter, UnidentifiedImageError
from transformers import AutoModelForImageClassification, CLIPModel, CLIPProcessor

from ..config import DATA_DIR, EXPERT_REVIEW_CONFIDENCE_THRESHOLD, HEATMAP_DIR, UPLOAD_DIR
from .cnn_model import CLASS_NAMES, IMAGENET_MEAN, IMAGENET_STD, IMG_SIZE, PlantDiseaseCNN
from .knowledge_base import CROP_CATALOG, build_comprehensive_guidance

try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass

MODEL_DIR = DATA_DIR / "models"
MODEL_PATH = MODEL_DIR / "plant_disease_cnn.pt"
METRICS_PATH = MODEL_DIR / "model_metrics.json"

_LOCAL_CNN: PlantDiseaseCNN | None = None
_LOCAL_CLASSES: list[str] = CLASS_NAMES
_LOCAL_MTIME: float = 0.0

_PV_MODEL: AutoModelForImageClassification | None = None
_CLIP_MODEL: CLIPModel | None = None
_CLIP_PROC: CLIPProcessor | None = None
_CLIP_CACHE: dict[str, Any] = {}

PLANT_PROMPTS = [
    "a close-up photograph of a plant leaf",
    "a photograph of an agricultural crop plant in a field",
    "a diseased or healthy leaf of a vegetable, fruit, cereal, or herb",
    "a plant stem, foliage, or crop canopy with leaf spots or pest damage",
]

NON_PLANT_PROMPTS = [
    "a photograph of a human face, person, or selfie",
    "a photograph of an indoor room, furniture, desk, or building",
    "a photograph of a car, motorcycle, road, or street",
    "a computer screenshot, text document, chart, or paper",
    "a photograph of an animal, pet, bird, or fish",
    "a photograph of electronics, mobile phone, or household object",
]

DISEASE_PROMPTS = [
    ("Healthy", "a completely healthy green plant leaf with no spots, blight, yellowing, or pest holes"),
    ("Blight", "a plant leaf showing dark brown or black water-soaked blight necrosis"),
    ("Brown Spot", "a plant leaf covered with circular or oval brown spots and yellow halos"),
    ("Powdery Mildew", "a plant leaf covered in white powdery mildew fungal coating"),
    ("Rust", "a plant leaf showing orange or reddish-brown rust pustules"),
    ("Bacterial Spot", "a plant leaf with small dark greasy bacterial leaf spots"),
    ("Viral Disease (Mosaic / Leaf Curl)", "a plant leaf showing yellow mosaic mottling or severe viral leaf curling"),
    ("Tungro", "a rice or cereal leaf showing bright yellow-orange tungro viral discoloration"),
    ("Pest Damage", "a plant leaf with insect chewing holes, caterpillar feeding damage, or mite injury"),
    ("Nutrient Deficiency", "a pale yellow chlorotic plant leaf caused by nitrogen or mineral deficiency"),
]

PV_CROP_MAP = {
    "Apple": ("Apple", "Fruit"),
    "Blueberry": ("Blueberry", "Fruit"),
    "Cherry": ("Cherry", "Fruit"),
    "Corn": ("Maize (Corn)", "Cereal"),
    "Grape": ("Grapes", "Fruit"),
    "Orange": ("Citrus (Orange / Lemon)", "Fruit"),
    "Peach": ("Peach", "Fruit"),
    "Bell Pepper": ("Chilli / Bell Pepper", "Vegetable"),
    "Potato": ("Potato", "Vegetable"),
    "Raspberry": ("Raspberry", "Fruit"),
    "Soybean": ("Soybean", "Pulse / Legume"),
    "Squash": ("Squash / Pumpkin", "Vegetable"),
    "Strawberry": ("Strawberry", "Fruit"),
    "Tomato": ("Tomato", "Vegetable"),
}


def _get_local_cnn() -> tuple[PlantDiseaseCNN | None, list[str]]:
    global _LOCAL_CNN, _LOCAL_CLASSES, _LOCAL_MTIME
    if not MODEL_PATH.exists():
        return None, CLASS_NAMES
    mtime = MODEL_PATH.stat().st_mtime
    if _LOCAL_CNN is not None and mtime == _LOCAL_MTIME:
        return _LOCAL_CNN, _LOCAL_CLASSES

    ckpt = torch.load(MODEL_PATH, map_location="cpu", weights_only=False)
    classes = ckpt.get("classes", CLASS_NAMES)
    model = PlantDiseaseCNN(num_classes=len(classes), pretrained=False)
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    _LOCAL_CNN = model
    _LOCAL_CLASSES = classes
    _LOCAL_MTIME = mtime
    return _LOCAL_CNN, _LOCAL_CLASSES


def _get_plantvillage_model() -> AutoModelForImageClassification:
    global _PV_MODEL
    if _PV_MODEL is None:
        _PV_MODEL = AutoModelForImageClassification.from_pretrained(
            "linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification"
        )
        _PV_MODEL.eval()
    return _PV_MODEL


@torch.no_grad()
def _get_clip():
    global _CLIP_MODEL, _CLIP_PROC, _CLIP_CACHE
    if _CLIP_MODEL is None:
        _CLIP_PROC = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        _CLIP_MODEL = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
        _CLIP_MODEL.eval()

        def _encode_texts(texts: list[str]) -> torch.Tensor:
            inputs = _CLIP_PROC(text=texts, return_tensors="pt", padding=True, truncation=True)
            out = _CLIP_MODEL.get_text_features(**inputs)
            if not isinstance(out, torch.Tensor):
                out = out.pooler_output
            return F.normalize(out, dim=-1)

        _CLIP_CACHE = {
            "plant_gate": _encode_texts(PLANT_PROMPTS + NON_PLANT_PROMPTS),
            "crops": _encode_texts([c["prompt"] for c in CROP_CATALOG]),
            "diseases": _encode_texts([d[1] for d in DISEASE_PROMPTS]),
        }
    return _CLIP_MODEL, _CLIP_PROC, _CLIP_CACHE


def get_model_metrics() -> dict[str, Any]:
    if METRICS_PATH.exists():
        try:
            data = json.loads(METRICS_PATH.read_text())
            data["weights_loaded"] = MODEL_PATH.exists()
            data["supported_crops_count"] = len(CROP_CATALOG)
            data["plantvillage_classes_count"] = 38
            return data
        except Exception:
            pass
    return {
        "architecture": "MobileNetV2 Transfer Learning + PlantVillage 38-Class + CLIP ViT-B/32",
        "classes": CLASS_NAMES,
        "supported_crops_count": len(CROP_CATALOG),
        "plantvillage_classes_count": 38,
        "weights_loaded": MODEL_PATH.exists(),
        "dataset_total_images": 0,
        "val_accuracy": None,
        "mean_f1": None,
    }


def _extract_pv_crop(pv_label: str) -> tuple[str, str]:
    for key, pair in PV_CROP_MAP.items():
        if key.lower() in pv_label.lower():
            return pair
    return "Plant", "Crop"


def _compute_lesion_maps(img: Image.Image) -> tuple[np.ndarray, dict[str, float]]:
    """Segment leaf area and compute lesion severity metrics."""
    resized = img.convert("RGB").resize((256, 256))
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    brightness = (r + g + b) / 3.0
    saturation = np.max(arr, axis=2) - np.min(arr, axis=2)
    leaf_mask = ((saturation > 0.08) | (brightness < 0.85)) & (brightness > 0.04)
    if np.sum(leaf_mask) < 500:
        leaf_mask = np.ones((256, 256), dtype=bool)

    healthy_green = (g > r * 1.04) & (g > b * 1.04) & leaf_mask
    chlorotic = (r > 0.35) & (g > 0.30) & (b < g * 0.78) & (~healthy_green) & leaf_mask
    necrotic = (r >= g * 0.90) & (brightness < 0.54) & (brightness > 0.05) & (~healthy_green) & leaf_mask
    pale_lesion = (saturation < 0.16) & (brightness > 0.55) & (brightness < 0.86) & leaf_mask

    lesion_score_map = (
        0.95 * necrotic.astype(np.float32)
        + 0.75 * chlorotic.astype(np.float32)
        + 0.55 * pale_lesion.astype(np.float32)
    )
    grad_x = np.abs(np.diff(brightness, axis=1, prepend=brightness[:, :1]))
    grad_y = np.abs(np.diff(brightness, axis=0, prepend=brightness[:1, :]))
    texture = np.clip((grad_x + grad_y) * 2.5, 0.0, 1.0) * leaf_mask.astype(np.float32)

    saliency = np.clip(0.75 * lesion_score_map + 0.25 * texture, 0.0, 1.0)
    saliency_img = Image.fromarray((saliency * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=5))
    saliency_smooth = np.asarray(saliency_img, dtype=np.float32) / 255.0
    if saliency_smooth.max() > 0:
        saliency_smooth = saliency_smooth / max(saliency_smooth.max(), 0.35)
    saliency_smooth = np.clip(saliency_smooth, 0.0, 1.0)

    total_leaf = float(np.sum(leaf_mask))
    metrics = {
        "healthy_ratio": float(np.sum(healthy_green) / total_leaf),
        "chlorotic_ratio": float(np.sum(chlorotic) / total_leaf),
        "necrotic_ratio": float(np.sum(necrotic) / total_leaf),
        "pale_ratio": float(np.sum(pale_lesion) / total_leaf),
    }
    return saliency_smooth, metrics


def _render_heatmap_overlay(base_img: Image.Image, cam: np.ndarray) -> Image.Image:
    base = base_img.convert("RGB").resize((256, 256))
    base_arr = np.asarray(base, dtype=np.float32)
    r_map = np.clip(1.5 - np.abs(4.0 * cam - 3.0), 0.0, 1.0)
    g_map = np.clip(1.5 - np.abs(4.0 * cam - 2.0), 0.0, 1.0)
    b_map = np.clip(1.5 - np.abs(4.0 * cam - 1.0), 0.0, 1.0)
    heat = np.stack([r_map, g_map, b_map], axis=-1) * 255.0
    alpha = (0.12 + 0.58 * cam)[:, :, None]
    blended = np.clip((1.0 - alpha) * base_arr + alpha * heat, 0, 255).astype(np.uint8)
    return Image.fromarray(blended)


def validate_and_load_image(image_bytes: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except (UnidentifiedImageError, OSError, Exception) as exc:
        raise ValueError("Invalid or unsupported image file. Please upload a valid JPG, PNG, WEBP, or HEIC photo.") from exc
    if img.width < 32 or img.height < 32:
        raise ValueError("Image resolution is too small (<32x32). Please upload a clearer photo.")
    return img


@torch.no_grad()
def analyze_crop_image(
    image_bytes: bytes,
    crop: str | None = None,
    crop_stage: str = "vegetative",
    hint_label: str | None = None,
) -> dict[str, Any]:
    """
    Universal AI crop & disease pipeline:
    1. Validate image
    2. Plant vs Non-Plant gate via CLIP ViT-B/32
    3. Automatic Crop Identification across 41+ vegetables, fruits, cereals, commercial & medicinal plants
    4. Disease Classification combining PlantVillage 38-Class MobileNetV2, Transfer-Learned Rice MobileNetV2, and CLIP
    5. Confidence gating & CAM explainability heatmap
    """
    img = validate_and_load_image(image_bytes)

    # 1) CLIP image encoding + Plant vs Non-Plant gate
    clip_model, clip_proc, clip_cache = _get_clip()
    clip_in = clip_proc(images=img, return_tensors="pt")
    img_emb = clip_model.get_image_features(**clip_in)
    if not isinstance(img_emb, torch.Tensor):
        img_emb = img_emb.pooler_output
    img_emb = F.normalize(img_emb, dim=-1)

    logit_scale = clip_model.logit_scale.exp().item()
    gate_logits = (img_emb @ clip_cache["plant_gate"].T)[0] * logit_scale
    gate_probs = F.softmax(gate_logits, dim=-1).cpu().numpy()
    plant_prob = float(np.sum(gate_probs[: len(PLANT_PROMPTS)]))

    if plant_prob < 0.48:
        return {
            "is_plant": False,
            "status": "invalid_non_plant",
            "detected_crop": "Not a Plant",
            "crop_category": "Invalid",
            "health_status": "Invalid Image",
            "predicted_label": "Non-Plant Image Detected",
            "confidence": round(1.0 - plant_prob, 2),
            "plant_probability": round(plant_prob, 3),
            "severity_pct": 0.0,
            "severity_level": "N/A",
            "needs_expert": False,
            "message": "No plant, leaf, or crop was detected in this image. Please upload or capture a clear close-up photo of a plant or leaf.",
        }

    # 2) CLIP Universal Crop Identification across 41+ agricultural species
    crop_logits = (img_emb @ clip_cache["crops"].T)[0] * logit_scale
    crop_probs = F.softmax(crop_logits, dim=-1).cpu().numpy()
    crop_order = np.argsort(crop_probs)[::-1]
    clip_top_idx = int(crop_order[0])
    clip_crop = CROP_CATALOG[clip_top_idx]["name"]
    clip_cat = CROP_CATALOG[clip_top_idx]["category"]
    clip_crop_conf = float(crop_probs[clip_top_idx])
    clip_top3_crops = [CROP_CATALOG[int(i)]["name"] for i in crop_order[:3]]

    # 3) CLIP Universal Disease & Health scoring
    dis_logits = (img_emb @ clip_cache["diseases"].T)[0] * logit_scale
    dis_probs = F.softmax(dis_logits, dim=-1).cpu().numpy()
    dis_order = np.argsort(dis_probs)[::-1]
    clip_dis_label = DISEASE_PROMPTS[int(dis_order[0])][0]
    clip_dis_conf = float(dis_probs[int(dis_order[0])])

    # 4) PlantVillage 38-class MobileNetV2 inference (224x224)
    pv_model = _get_plantvillage_model()
    pv_img = img.resize((224, 224), Image.Resampling.BILINEAR)
    pv_arr = np.asarray(pv_img, dtype=np.float32) / 255.0
    mean = np.array(IMAGENET_MEAN, dtype=np.float32)
    std = np.array(IMAGENET_STD, dtype=np.float32)
    pv_tensor = torch.from_numpy((pv_arr - mean) / std).permute(2, 0, 1).unsqueeze(0)
    pv_logits = pv_model(pv_tensor).logits
    pv_probs = F.softmax(pv_logits, dim=-1)[0].cpu().numpy()
    pv_order = np.argsort(pv_probs)[::-1]
    pv_top_idx = int(pv_order[0])
    pv_label = pv_model.config.id2label[pv_top_idx]
    pv_conf = float(pv_probs[pv_top_idx])
    pv_crop, pv_cat = _extract_pv_crop(pv_label)

    # 5) Local Transfer-Learned MobileNetV2 (5-class field leaf dataset)
    local_cnn, local_classes = _get_local_cnn()
    local_label, local_conf, raw_cam, local_probs = None, 0.0, None, None
    if local_cnn is not None:
        loc_img = img.resize((IMG_SIZE, IMG_SIZE), Image.Resampling.BILINEAR)
        loc_arr = np.asarray(loc_img, dtype=np.float32) / 255.0
        loc_tensor = torch.from_numpy((loc_arr - mean) / std).permute(2, 0, 1).unsqueeze(0)
        local_probs, loc_idx, raw_cam = local_cnn.predict_with_cam(loc_tensor)
        local_label = local_classes[loc_idx]
        local_conf = float(local_probs[loc_idx])

    # 6) Intelligent Ensemble Arbitration (Auto-detect crop & disease without manual crop input!)
    pv_covered_by_clip = pv_crop in clip_top3_crops
    if pv_conf >= 0.55 and (pv_covered_by_clip or pv_conf >= 0.72):
        detected_crop = pv_crop
        crop_category = pv_cat
        predicted_label = pv_label
        confidence = round(pv_conf, 2)
        model_used = "PlantVillage MobileNetV2 (38-Class)"
        top_predictions = [
            {"label": pv_model.config.id2label[int(i)], "confidence": round(float(pv_probs[int(i)]), 3)}
            for i in pv_order[:5]
        ]
    elif local_cnn is not None and (clip_crop == "Rice (Paddy)" or (clip_crop in ("Wheat", "Sugarcane", "Maize (Corn)") and local_conf >= 0.68)):
        detected_crop = clip_crop if clip_crop in ("Rice (Paddy)", "Wheat", "Sugarcane") else "Rice (Paddy)"
        crop_category = "Cereal"
        predicted_label = local_label
        confidence = round(local_conf, 2)
        model_used = "MobileNetV2 Transfer Learning (Field Dataset)"
        loc_order = np.argsort(local_probs)[::-1]
        top_predictions = [
            {"label": local_classes[int(i)], "confidence": round(float(local_probs[int(i)]), 3)}
            for i in loc_order[:5]
        ]
    else:
        detected_crop = clip_crop
        crop_category = clip_cat
        # Check if CLIP confidence is too low/ambiguous to make a reliable claim
        if clip_dis_conf < 0.28 or clip_crop_conf < 0.14:
            predicted_label = "Uncertain / Low Confidence"
            confidence = round(min(clip_dis_conf, clip_crop_conf), 2)
        else:
            predicted_label = "Healthy" if clip_dis_label == "Healthy" else f"{detected_crop} - {clip_dis_label}"
            confidence = round(clip_dis_conf, 2)
        model_used = "CLIP ViT-B/32 Universal Plant Classifier"
        top_predictions = [
            {"label": DISEASE_PROMPTS[int(i)][0], "confidence": round(float(dis_probs[int(i)]), 3)}
            for i in dis_order[:5]
        ]

    # Compute lesion severity & CAM heatmap overlay
    lesion_saliency, metrics = _compute_lesion_maps(img)
    file_stem = uuid.uuid4().hex[:12]
    orig_path = UPLOAD_DIR / f"{file_stem}.jpg"
    heat_path = HEATMAP_DIR / f"{file_stem}_eigencam.png"
    img.resize((512, 512)).save(orig_path, format="JPEG", quality=88)

    if raw_cam is not None:
        cam_pil = Image.fromarray((np.clip(raw_cam, 0.0, 1.0) * 255).astype(np.uint8)).resize(
            (256, 256), Image.Resampling.BICUBIC
        )
        cam_256 = np.asarray(cam_pil, dtype=np.float32) / 255.0
        combined_cam = np.clip(0.55 * cam_256 + 0.45 * lesion_saliency, 0.0, 1.0)
        if combined_cam.max() > 0:
            combined_cam = combined_cam / combined_cam.max()
    else:
        combined_cam = lesion_saliency

    _render_heatmap_overlay(img, combined_cam).save(heat_path, format="PNG")

    is_healthy = "healthy" in predicted_label.lower()
    is_uncertain = "uncertain" in predicted_label.lower()

    if is_uncertain:
        health_status = "Uncertain"
    elif is_healthy:
        health_status = "Healthy"
    else:
        health_status = "Diseased"

    lesion_fraction = min(
        0.92,
        metrics["necrotic_ratio"] * 1.15 + metrics["chlorotic_ratio"] * 0.9 + metrics["pale_ratio"] * 0.55,
    )
    if is_healthy:
        severity_pct = round(min(10.0, lesion_fraction * 35.0), 1)
    else:
        severity_pct = round(max(4.0, min(95.0, lesion_fraction * 100.0)), 1)

    if severity_pct < 15.0:
        severity_level = "Mild"
    elif severity_pct < 35.0:
        severity_level = "Moderate"
    else:
        severity_level = "Severe"

    needs_expert = is_uncertain or (not is_healthy and confidence < EXPERT_REVIEW_CONFIDENCE_THRESHOLD)
    rare_matches = (
        [{"label": p["label"], "score": p["confidence"], "cue": "Top AI candidate"} for p in top_predictions[:3]]
        if needs_expert
        else []
    )

    guidance = build_comprehensive_guidance(
        crop_name=detected_crop,
        crop_category=crop_category,
        disease_name=predicted_label,
        health_status=health_status,
        severity_pct=severity_pct,
        confidence=confidence,
    )

    return {
        "is_plant": True,
        "plant_probability": round(plant_prob, 3),
        "detected_crop": detected_crop,
        "crop_category": crop_category,
        "crop_confidence": round(clip_crop_conf, 2),
        "health_status": health_status,
        "predicted_label": predicted_label,
        "confidence": confidence,
        "severity_pct": severity_pct,
        "severity_level": severity_level,
        "is_rare_candidate": needs_expert,
        "rare_matches": rare_matches,
        "needs_expert": needs_expert,
        "image_url": f"/media/uploads/{orig_path.name}",
        "heatmap_url": f"/media/heatmaps/{heat_path.name}",
        "top_predictions": top_predictions,
        "top_crop_candidates": [
            {"crop": CROP_CATALOG[int(i)]["name"], "confidence": round(float(crop_probs[int(i)]), 3)}
            for i in crop_order[:3]
        ],
        "model_used": model_used,
        "guidance": guidance,
        "lesion_metrics": {k: round(v * 100, 1) for k, v in metrics.items()},
        "explainability": (
            f"{model_used} identified {detected_crop} ({crop_category}) as {health_status} "
            f"and highlighted symptomatic leaf regions ({round(metrics['necrotic_ratio'] * 100, 1)}% necrotic, "
            f"{round(metrics['chlorotic_ratio'] * 100, 1)}% chlorotic)."
        ),
    }


def analyze_recovery_image(baseline_severity_pct: float, followup_bytes: bytes) -> dict[str, Any]:
    """Compare follow-up leaf photo against baseline severity for the Recovery Tracker."""
    img = validate_and_load_image(followup_bytes)
    saliency, metrics = _compute_lesion_maps(img)

    file_stem = uuid.uuid4().hex[:12]
    orig_path = UPLOAD_DIR / f"rec_{file_stem}.jpg"
    heat_path = HEATMAP_DIR / f"rec_{file_stem}_eigencam.png"
    img.resize((512, 512)).save(orig_path, format="JPEG", quality=88)
    _render_heatmap_overlay(img, saliency).save(heat_path, format="PNG")

    lesion_fraction = min(
        0.92,
        metrics["necrotic_ratio"] * 1.15 + metrics["chlorotic_ratio"] * 0.9 + metrics["pale_ratio"] * 0.55,
    )
    followup_severity = round(max(1.0, min(95.0, lesion_fraction * 100.0)), 1)
    improvement = round(baseline_severity_pct - followup_severity, 1)

    if improvement >= 8.0 or followup_severity <= 8.0:
        status = "Recovering Well"
    elif improvement >= 0.0:
        status = "Stabilized"
    else:
        status = "Worsening - Escalate to Expert"

    return {
        "baseline_severity_pct": baseline_severity_pct,
        "followup_severity_pct": followup_severity,
        "improvement_pct": improvement,
        "recovery_status": status,
        "image_url": f"/media/uploads/{orig_path.name}",
        "heatmap_url": f"/media/heatmaps/{heat_path.name}",
    }
