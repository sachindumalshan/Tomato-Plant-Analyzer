from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    # Folder layout used by the Raspberry Pi stack.
    base_dir: Path
    capture_dir: Path
    image_dir: Path

    # Database and cloud inference settings.
    mongo_uri: str | None
    mongo_db: str
    azure_detection_url: str | None

    # Plant-row and motion settings.
    plant_count: int
    reference_height_cm: float
    plant_spacing_cm: float
    baseline_sample_count: int
    baseline_sample_delay_s: float
    steps_per_slot: int
    step_delay_s: float
    home_steps: int

    # Hardware pins.
    camera_index: int
    motor_pins: tuple[int, int, int, int]
    dht_pin: int
    dht_type: str

    # Distance sensor calibration.
    distance_offset_cm: float

    # Device metadata written into MongoDB.
    source: str = "raspberry-pi-edge"
    device_id: str = "greenhouse-row-rpi-01"


def load_config() -> AppConfig:
    base_dir = Path(__file__).resolve().parents[1]
    capture_dir = Path(os.getenv("RPI_CAPTURE_DIR", base_dir / "capture_data"))
    image_dir = Path(os.getenv("RPI_IMAGE_DIR", capture_dir / "leaves_images"))

    motor_pins = tuple(
        int(value)
        for value in os.getenv("RPI_MOTOR_PINS", "17,18,27,22").split(",")
    )
    if len(motor_pins) != 4:
        raise ValueError("RPI_MOTOR_PINS must contain exactly 4 BCM pins")

    return AppConfig(
        base_dir=base_dir,
        capture_dir=capture_dir,
        image_dir=image_dir,
        mongo_uri=os.getenv("MONGODB_URI"),
        mongo_db=os.getenv("MONGODB_DB", "sensor_data"),
        azure_detection_url=os.getenv("AZURE_PLANT_DETECTION_URL"),
        plant_count=int(os.getenv("PLANT_COUNT", "3")),
        reference_height_cm=float(os.getenv("REFERENCE_HEIGHT_CM", "16.0")),
        plant_spacing_cm=float(os.getenv("PLANT_SPACING_CM", "1.0")),
        baseline_sample_count=max(1, int(os.getenv("BASELINE_SAMPLE_COUNT", "5"))),
        baseline_sample_delay_s=float(os.getenv("BASELINE_SAMPLE_DELAY_S", "0.25")),
        steps_per_slot=int(os.getenv("STEPS_PER_SLOT", "8000")),
        step_delay_s=float(os.getenv("STEP_DELAY_S", "0.001")),
        home_steps=int(os.getenv("HOME_STEPS", "16000")),
        camera_index=int(os.getenv("CAMERA_INDEX", "0")),
        motor_pins=motor_pins,
        dht_pin=int(os.getenv("DHT_PIN", "26")),
        dht_type=os.getenv("DHT_TYPE", "DHT11"),
        distance_offset_cm=float(os.getenv("DISTANCE_OFFSET_CM", "0.0")),
    )
