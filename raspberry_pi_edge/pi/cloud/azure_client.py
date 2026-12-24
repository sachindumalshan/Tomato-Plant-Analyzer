from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AzurePrediction:
    label: str
    confidence: float


class AzurePlantDetectionClient:
    """Sends plant images to the Azure VM inference API."""

    def __init__(self, endpoint_url: str, timeout_s: int = 60):
        self.endpoint_url = endpoint_url.rstrip("/")
        self.timeout_s = timeout_s

    def predict_image(self, image_path: Path, plant_id: int) -> AzurePrediction:
        try:
            import requests
        except ImportError as exc:
            raise RuntimeError("Install requests to call the Azure inference API.") from exc

        with image_path.open("rb") as handle:
            response = requests.post(
                f"{self.endpoint_url}/predict",
                files={"image": (image_path.name, handle, "image/jpeg")},
                data={"plant_id": str(plant_id)},
                timeout=self.timeout_s,
            )
        response.raise_for_status()
        payload = response.json()
        return AzurePrediction(
            label=str(payload["label"]),
            confidence=float(payload["confidence"]),
        )
