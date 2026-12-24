from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(slots=True)
class DiseasePrediction:
    label: str
    confidence: float


@dataclass(slots=True)
class PlantObservation:
    plant_id: int
    timestamp: datetime
    distance_cm: float
    height_cm: float
    baseline_height_cm: float
    height_growth_cm: float
    surface_area_px: float
    baseline_surface_area_px: float
    surface_area_growth_px: float
    soil_moisture: float | None
    temperature_c: float | None
    humidity_pct: float | None
    disease: DiseasePrediction
    image_filename: str
    sample_count: int = 1
    is_baseline: bool = False

    @classmethod
    def create(
        cls,
        plant_id: int,
        distance_cm: float,
        height_cm: float,
        baseline_height_cm: float,
        height_growth_cm: float,
        surface_area_px: float,
        baseline_surface_area_px: float,
        surface_area_growth_px: float,
        soil_moisture: float | None,
        temperature_c: float | None,
        humidity_pct: float | None,
        disease_label: str,
        disease_confidence: float,
        image_filename: str,
        sample_count: int = 1,
        is_baseline: bool = False,
    ) -> "PlantObservation":
        return cls(
            plant_id=plant_id,
            timestamp=datetime.now(timezone.utc),
            distance_cm=distance_cm,
            height_cm=height_cm,
            baseline_height_cm=baseline_height_cm,
            height_growth_cm=height_growth_cm,
            surface_area_px=surface_area_px,
            baseline_surface_area_px=baseline_surface_area_px,
            surface_area_growth_px=surface_area_growth_px,
            soil_moisture=soil_moisture,
            temperature_c=temperature_c,
            humidity_pct=humidity_pct,
            disease=DiseasePrediction(label=disease_label, confidence=disease_confidence),
            image_filename=image_filename,
            sample_count=sample_count,
            is_baseline=is_baseline,
        )
