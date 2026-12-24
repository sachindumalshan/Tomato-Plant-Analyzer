from __future__ import annotations

import base64
from datetime import datetime, timezone
from pathlib import Path

from pi.models import PlantObservation


class MongoPublisher:
    """Writes sensor and disease data into the existing dashboard collections."""

    def __init__(self, mongo_uri: str, db_name: str = "sensor_data"):
        try:
            from pymongo import MongoClient
        except ImportError as exc:
            raise RuntimeError("Install pymongo to publish to MongoDB.") from exc

        self._client = MongoClient(mongo_uri)
        self._db = self._client[db_name]

    def ensure_collections(self) -> None:
        for name in ("plant_height", "plant_area", "plant_status", "plant_soil", "plant_temp", "plant_images"):
            try:
                self._db.create_collection(name, timeseries={"timeField": "timestamp"})
            except Exception:
                # Collection already exists or the server does not support timeseries creation here.
                pass

    def _numeric_from_document(self, document: dict, field: str, fallback_metric: str | None = None) -> float | None:
        value = document.get(field)
        if isinstance(value, (int, float)):
            return float(value)

        data = document.get("data", "")
        if not isinstance(data, str):
            return None

        metric = fallback_metric or field
        for token in data.split("|"):
            token = token.strip()
            if token.lower().startswith(f"{metric.lower()}:"):
                try:
                    return float(token.split(":", 1)[1])
                except ValueError:
                    return None
        return None

    def load_reference(self, plant_id: int) -> dict[str, float] | None:
        height_doc = self._db["plant_height"].find_one({"plant_id": plant_id}, sort=[("timestamp", 1)])
        area_doc = self._db["plant_area"].find_one({"plant_id": plant_id}, sort=[("timestamp", 1)])

        if not height_doc or not area_doc:
            return None

        baseline_height = self._numeric_from_document(height_doc, "baseline", "HeightBase")
        baseline_area = self._numeric_from_document(area_doc, "baseline", "AreaBase")
        current_height = self._numeric_from_document(height_doc, "value", "Height")
        current_area = self._numeric_from_document(area_doc, "value", "Area")

        return {
            "baseline_height_cm": baseline_height if baseline_height is not None else (current_height or 0.0),
            "baseline_surface_area_px": baseline_area if baseline_area is not None else (current_area or 0.0),
        }

    def _measurement_document(
        self,
        *,
        plant_id: int,
        metric: str,
        value: float,
        baseline: float,
        growth: float,
        timestamp,
        sample_count: int,
        is_baseline: bool,
        source: str,
        device_id: str,
    ) -> dict:
        title = metric.title()
        return {
            "timestamp": timestamp,
            "plant_id": plant_id,
            "metric": metric,
            "value": value,
            "baseline": baseline,
            "growth": growth,
            "sample_count": sample_count,
            "is_baseline": is_baseline,
            "data": (
                f"P{plant_id}|{title}:{value:.2f}|{title}Base:{baseline:.2f}|"
                f"{title}Growth:{growth:.2f}|Samples:{sample_count}|Baseline:{str(is_baseline).lower()}"
            ),
            "source": source,
            "device_id": device_id,
        }

    def publish(self, observation: PlantObservation, image_bytes: bytes) -> None:
        timestamp = observation.timestamp or datetime.now(timezone.utc)
        image_b64 = base64.b64encode(image_bytes).decode("ascii")
        source = "raspberry-pi-edge"
        device_id = "greenhouse-row-rpi-01"

        self._db["plant_height"].insert_one(
            self._measurement_document(
                plant_id=observation.plant_id,
                metric="height",
                value=observation.height_cm,
                baseline=observation.baseline_height_cm,
                growth=observation.height_growth_cm,
                timestamp=timestamp,
                sample_count=observation.sample_count,
                is_baseline=observation.is_baseline,
                source=source,
                device_id=device_id,
            )
        )
        self._db["plant_area"].insert_one(
            self._measurement_document(
                plant_id=observation.plant_id,
                metric="area",
                value=observation.surface_area_px,
                baseline=observation.baseline_surface_area_px,
                growth=observation.surface_area_growth_px,
                timestamp=timestamp,
                sample_count=observation.sample_count,
                is_baseline=observation.is_baseline,
                source=source,
                device_id=device_id,
            )
        )
        if observation.soil_moisture is not None:
            self._db["plant_soil"].insert_one(
                {
                    "timestamp": timestamp,
                    "plant_id": observation.plant_id,
                    "data": f"P{observation.plant_id}|Soil:{observation.soil_moisture:.1f}",
                    "source": source,
                    "device_id": device_id,
                }
            )
        if observation.temperature_c is not None and observation.humidity_pct is not None:
            self._db["plant_temp"].insert_one(
                {
                    "timestamp": timestamp,
                    "plant_id": observation.plant_id,
                    "data": f"T-{observation.temperature_c:.1f}|H-{observation.humidity_pct:.1f}",
                    "source": source,
                    "device_id": device_id,
                }
            )

        self._db["plant_status"].insert_one(
            {
                "timestamp": timestamp,
                "plant_id": observation.plant_id,
                "data": f"P{observation.plant_id}|Status:{observation.disease.label}|{observation.disease.confidence:.1f}%",
                "source": source,
                "device_id": device_id,
            }
        )
        self._db["plant_images"].insert_one(
            {
                "timestamp": timestamp,
                "plant_id": observation.plant_id,
                "height": observation.height_cm,
                "height_base": observation.baseline_height_cm,
                "height_growth": observation.height_growth_cm,
                "area": observation.surface_area_px,
                "area_base": observation.baseline_surface_area_px,
                "area_growth": observation.surface_area_growth_px,
                "sample_count": observation.sample_count,
                "is_baseline": observation.is_baseline,
                "filename": observation.image_filename,
                "image_data": image_b64,
                "data": f"P{observation.plant_id}|Status:{observation.disease.label}|{observation.disease.confidence:.1f}%",
                "source": source,
                "device_id": device_id,
            }
        )

    def close(self) -> None:
        self._client.close()
