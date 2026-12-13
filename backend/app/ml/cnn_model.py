import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.models import MobileNet_V2_Weights, mobilenet_v2

IMG_SIZE = 128
CLASS_NAMES = ["Blight", "Brown Spot", "Healthy", "Pest Damage", "Tungro"]

FOLDER_TO_CLASS = {
    "blight": "Blight",
    "brown spot": "Brown Spot",
    "healthy": "Healthy",
    "pest damage": "Pest Damage",
    "tungro": "Tungro",
}

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


class PlantDiseaseCNN(nn.Module):
    """Transfer-learning MobileNetV2 architecture for leaf disease & pest classification with CAM support."""

    def __init__(self, num_classes: int = len(CLASS_NAMES), pretrained: bool = False) -> None:
        super().__init__()
        weights = MobileNet_V2_Weights.DEFAULT if pretrained else None
        backbone = mobilenet_v2(weights=weights)
        self.features = backbone.features  # output channels: 1280
        self.pool = nn.AdaptiveAvgPool2d((1, 1))
        self.dropout = nn.Dropout(0.25)
        self.classifier = nn.Linear(1280, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        fmap = self.features(x)
        pooled = self.pool(fmap).flatten(1)
        return self.classifier(self.dropout(pooled))

    @torch.no_grad()
    def predict_with_cam(self, x: torch.Tensor):
        """Return class probabilities and exact spatial Class Activation Map from final MobileNetV2 conv layer."""
        self.eval()
        fmap = self.features(x)  # (1, 1280, H', W')
        pooled = self.pool(fmap).flatten(1)
        logits = self.classifier(pooled)
        probs = F.softmax(logits, dim=1)[0]
        pred_idx = int(torch.argmax(probs).item())

        weights = self.classifier.weight[pred_idx]
        cam = torch.einsum("c,chw->hw", weights, fmap[0])
        cam = F.relu(cam)
        if cam.max() > 0:
            cam = cam / cam.max()
        return probs.cpu().numpy(), pred_idx, cam.cpu().numpy()
