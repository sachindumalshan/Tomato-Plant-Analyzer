from __future__ import annotations

import argparse
import time
from statistics import median
from pathlib import Path

from pi.cloud.azure_client import AzurePlantDetectionClient
from pi.config import load_config
from pi.controller import SingleAxisStepper
from pi.models import PlantObservation
from pi.sensors.distance_laser import LaserDistanceSensor
from pi.sensors.environment import TemperatureHumiditySensor
from pi.sensors.soil_moisture import SoilMoistureReader
from pi.storage.mongo import MongoPublisher
from pi.vision.capture import capture_frame, encode_frame_bytes, save_frame
from pi.vision.metrics import estimate_surface_area


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Single-axis Raspberry Pi greenhouse workflow")
    parser.add_argument("--once", action="store_true", help="Run one scan over all plants and exit")
    return parser.parse_args()


def capture_measurement_sample(config, distance_sensor):
    frame = capture_frame(config.camera_index)
    image_bytes = encode_frame_bytes(frame)
    surface_area_px = estimate_surface_area(frame)
    distance_cm = distance_sensor.read_distance_cm()
    height_cm = max(0.0, config.reference_height_cm - distance_cm)
    return {
        "frame": frame,
        "image_bytes": image_bytes,
        "distance_cm": distance_cm,
        "height_cm": height_cm,
        "surface_area_px": surface_area_px,
    }


def capture_baseline_measurement(config, distance_sensor):
    samples = []
    for sample_index in range(config.baseline_sample_count):
        sample = capture_measurement_sample(config, distance_sensor)
        samples.append(sample)
        if sample_index < config.baseline_sample_count - 1:
            time.sleep(config.baseline_sample_delay_s)

    baseline_height_cm = median(sample["height_cm"] for sample in samples)
    baseline_surface_area_px = median(sample["surface_area_px"] for sample in samples)

    representative = min(
        samples,
        key=lambda sample: abs(sample["height_cm"] - baseline_height_cm)
        + abs(sample["surface_area_px"] - baseline_surface_area_px),
    )
    return {
        "baseline_height_cm": baseline_height_cm,
        "baseline_surface_area_px": baseline_surface_area_px,
        "image_bytes": representative["image_bytes"],
        "distance_cm": representative["distance_cm"],
        "height_cm": baseline_height_cm,
        "surface_area_px": baseline_surface_area_px,
        "sample_count": config.baseline_sample_count,
        "frame": representative["frame"],
        "is_baseline": True,
    }


def build_current_measurement(config, distance_sensor, baseline):
    sample = capture_measurement_sample(config, distance_sensor)
    return {
        "baseline_height_cm": baseline["baseline_height_cm"],
        "baseline_surface_area_px": baseline["baseline_surface_area_px"],
        "distance_cm": sample["distance_cm"],
        "height_cm": sample["height_cm"],
        "surface_area_px": sample["surface_area_px"],
        "height_growth_cm": sample["height_cm"] - baseline["baseline_height_cm"],
        "surface_area_growth_px": sample["surface_area_px"] - baseline["baseline_surface_area_px"],
        "image_bytes": sample["image_bytes"],
        "frame": sample["frame"],
        "sample_count": 1,
        "is_baseline": False,
    }


def main() -> int:
    args = parse_args()
    config = load_config()

    config.capture_dir.mkdir(parents=True, exist_ok=True)
    config.image_dir.mkdir(parents=True, exist_ok=True)

    rail = SingleAxisStepper(
        pins=config.motor_pins,
        step_delay_s=config.step_delay_s,
        steps_per_slot=config.steps_per_slot,
        home_steps=config.home_steps,
    )
    distance_sensor = LaserDistanceSensor(offset_cm=config.distance_offset_cm)
    env_sensor = TemperatureHumiditySensor(pin=config.dht_pin, sensor_type=config.dht_type)
    soil_reader = SoilMoistureReader()

    mongo = MongoPublisher(config.mongo_uri, config.mongo_db) if config.mongo_uri else None
    if mongo is not None:
        mongo.ensure_collections()

    azure_client = (
        AzurePlantDetectionClient(config.azure_detection_url)
        if config.azure_detection_url
        else None
    )

    try:
        temperature_c, humidity_pct = env_sensor.read()
        soil_values = soil_reader.read_row(expected_count=config.plant_count)

        for plant_id in range(1, config.plant_count + 1):
            rail.move_to_slot(plant_id)

            reference = mongo.load_reference(plant_id) if mongo is not None else None
            if reference is None:
                measurement = capture_baseline_measurement(config, distance_sensor)
            else:
                measurement = build_current_measurement(config, distance_sensor, reference)

            frame = measurement["frame"]
            image_path = config.image_dir / f"plant_{plant_id}.jpg"
            save_frame(frame, image_path)
            image_bytes = measurement["image_bytes"]
            surface_area_px = measurement["surface_area_px"]
            height_cm = measurement["height_cm"]
            baseline_height_cm = measurement["baseline_height_cm"]
            baseline_surface_area_px = measurement["baseline_surface_area_px"]
            height_growth_cm = measurement.get("height_growth_cm", 0.0)
            surface_area_growth_px = measurement.get("surface_area_growth_px", 0.0)
            sample_count = measurement["sample_count"]
            is_baseline = measurement["is_baseline"]

            soil_moisture = soil_values[plant_id - 1] if plant_id - 1 < len(soil_values) else None

            if azure_client is not None:
                prediction = azure_client.predict_image(image_path, plant_id)
                disease_label = prediction.label
                disease_confidence = prediction.confidence
            else:
                disease_label = "Unknown"
                disease_confidence = 0.0

            observation = PlantObservation.create(
                plant_id=plant_id,
                distance_cm=measurement["distance_cm"],
                height_cm=height_cm,
                baseline_height_cm=baseline_height_cm,
                height_growth_cm=height_growth_cm,
                surface_area_px=surface_area_px,
                baseline_surface_area_px=baseline_surface_area_px,
                surface_area_growth_px=surface_area_growth_px,
                soil_moisture=soil_moisture,
                temperature_c=temperature_c,
                humidity_pct=humidity_pct,
                disease_label=disease_label,
                disease_confidence=disease_confidence,
                image_filename=image_path.name,
                sample_count=sample_count,
                is_baseline=is_baseline,
            )

            if mongo is not None:
                mongo.publish(observation, image_bytes)

            print(
                f"P{plant_id} -> height={height_cm:.1f}cm (+{height_growth_cm:.1f}) area={surface_area_px:.1f}px (+{surface_area_growth_px:.1f}) disease={disease_label} ({disease_confidence:.1f}%)"
            )

            if not args.once:
                # A future version can loop continuously here; for now one pass keeps the workflow predictable.
                pass

        rail.home()
    finally:
        rail.cleanup()
        if mongo is not None:
            mongo.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
