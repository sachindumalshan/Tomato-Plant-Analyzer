#!/usr/bin/env python3
"""Generate synthetic readings and top-view images for the first three plants."""

from __future__ import annotations

import argparse
import base64
import io
import logging
import math
import os
import random
import signal
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from pymongo.database import Database

from dotenv import load_dotenv
from PIL import Image, ImageDraw
from pymongo import MongoClient

PLANT_NUMBERS = (1, 2, 3)
COLLECTION_NAMES = ("plant_height", "plant_area", "plant_status", "plant_soil", "plant_temp", "plant_images")
SOURCE = "raspberry-pi-simulator"
DEVICE_ID = "greenhouse-bed-pi-01"
IMAGE_SIZE = 512
RUNNING = True


def handle_shutdown(_signum: int, _frame: object) -> None:
    global RUNNING
    RUNNING = False


def make_top_view_image(plant_number: int, rng: random.Random) -> bytes:
    """Draw a small, synthetic overhead image of a tomato seedling."""
    image = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), "#60452f")
    draw = ImageDraw.Draw(image)

    for _ in range(420):
        x = rng.randrange(IMAGE_SIZE)
        y = rng.randrange(IMAGE_SIZE)
        radius = rng.choice((1, 2, 3))
        shade = rng.choice(("#72583d", "#513c2c", "#806344"))
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=shade)

    center_x = IMAGE_SIZE // 2
    center_y = IMAGE_SIZE // 2
    leaf_count = 8 + plant_number
    leaf_length = 110 + plant_number * 8
    leaf_width = 43 + plant_number * 2
    for index in range(leaf_count):
        angle = (2 * math.pi * index / leaf_count) + rng.uniform(-0.15, 0.15)
        end_x = center_x + math.cos(angle) * leaf_length
        end_y = center_y + math.sin(angle) * leaf_length
        side_x = math.cos(angle + math.pi / 2) * leaf_width
        side_y = math.sin(angle + math.pi / 2) * leaf_width
        base_x = center_x + math.cos(angle) * 12
        base_y = center_y + math.sin(angle) * 12
        tip_x = end_x + math.cos(angle) * 30
        tip_y = end_y + math.sin(angle) * 30
        polygon = [
            (base_x, base_y),
            (end_x + side_x, end_y + side_y),
            (tip_x, tip_y),
            (end_x - side_x, end_y - side_y),
        ]
        leaf_color = rng.choice(("#3b8743", "#4b9b4e", "#579f50", "#34783e"))
        draw.polygon(polygon, fill=leaf_color)
        draw.line(
            (base_x, base_y, tip_x, tip_y),
            fill="#a0bd68",
            width=3,
        )

    draw.ellipse(
        (center_x - 17, center_y - 17, center_x + 17, center_y + 17),
        fill="#9c7545",
        outline="#c1a06a",
        width=4,
    )

    output = io.BytesIO()
    image.save(output, format="PNG", optimize=True)
    return output.getvalue()


def make_records(
    timestamp: datetime,
    rng: random.Random | None = None,
) -> dict[str, list[dict[str, object]]]:
    """Build MongoDB documents matching the dashboard's existing collections."""
    rng = rng or random.Random()
    records: dict[str, list[dict[str, object]]] = {
        name: [] for name in COLLECTION_NAMES
    }

    temperature = rng.uniform(21.0, 29.0)
    humidity = rng.uniform(55.0, 82.0)
    records["plant_temp"].append({
        "data": f"T-{temperature:.1f}|H-{humidity:.1f}",
        "timestamp": timestamp,
        "source": SOURCE,
        "device_id": DEVICE_ID,
    })

    health_statuses = ("Healthy", "Healthy", "Early Blight")
    for plant_number in PLANT_NUMBERS:
        height = rng.uniform(7.0, 14.0)
        area = rng.uniform(12.0, 32.0)
        soil = rng.uniform(35.0, 78.0)
        status = health_statuses[plant_number - 1]
        confidence = rng.uniform(82.0, 98.0) if status == "Healthy" else rng.uniform(65.0, 82.0)
        prefix = f"P{plant_number}"

        readings = (
            ("plant_height", f"{prefix}|Height: {height:.1f}"),
            ("plant_area", f"{prefix}|Area: {area:.1f}"),
            ("plant_status", f"{prefix}|Status: {status}|{confidence:.1f}%"),
            ("plant_soil", f"{prefix}|Soil: {soil:.1f}"),
        )
        for collection_name, data in readings:
            records[collection_name].append({
                "data": data,
                "timestamp": timestamp,
                "source": SOURCE,
                "device_id": DEVICE_ID,
            })

        image_bytes = make_top_view_image(plant_number, rng)
        records["plant_images"].append({
            "filename": f"image_{plant_number}.png",
            "image_data": base64.b64encode(image_bytes).decode("ascii"),
            "timestamp": timestamp,
            "source": SOURCE,
            "device_id": DEVICE_ID,
        })

    return records


def upload_cycle(
    database: Database,
    rng: random.Random | None = None,
    retention_hours: float = 24,
) -> int:
    timestamp = datetime.now(timezone.utc)
    records = make_records(timestamp, rng)
    inserted_count = 0
    for collection_name, documents in records.items():
        if documents:
            result = database[collection_name].insert_many(documents)
            inserted_count += len(result.inserted_ids)
    if retention_hours > 0:
        cutoff = timestamp - timedelta(hours=retention_hours)
        for collection_name in COLLECTION_NAMES:
            database[collection_name].delete_many({
                "source": SOURCE,
                "device_id": DEVICE_ID,
                "timestamp": {"$lt": cutoff},
            })
    return inserted_count


def main() -> int:
    load_dotenv(Path(__file__).with_name(".env"))

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--interval",
        type=float,
        default=300,
        help="seconds between uploads (default: 300)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="upload one batch, then exit",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="generate sample records and images without connecting to MongoDB",
    )
    parser.add_argument(
        "--retention-hours",
        type=float,
        default=24,
        help="keep simulator records for this many hours (default: 24; use 0 to keep all)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    if args.interval <= 0:
        parser.error("--interval must be greater than zero")
    if args.retention_hours < 0:
        parser.error("--retention-hours cannot be negative")

    if args.dry_run:
        records = make_records(datetime.now(timezone.utc), random.Random(42))
        logging.info(
            "Dry run generated %d sensor records and %d top-view images.",
            sum(len(records[name]) for name in COLLECTION_NAMES if name != "plant_images"),
            len(records["plant_images"]),
        )
        for name, documents in records.items():
            logging.info("%s: %d records", name, len(documents))
        return 0

    uri = os.environ.get("MONGODB_URI")
    if not uri:
        logging.error(
            "MONGODB_URI is not set. Add it to this folder's .env file or environment."
        )
        return 1

    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    try:
        with MongoClient(uri, serverSelectionTimeoutMS=10_000) as client:
            client.admin.command("ping")
            database = client.get_default_database("tomato_analyzer")
            logging.info(
                "Connected to MongoDB database '%s'; uploading Plants 1–3.",
                database.name,
            )

            while RUNNING:
                count = upload_cycle(database, retention_hours=args.retention_hours)
                logging.info("Uploaded %d records (including 3 synthetic PNG images).", count)
                if args.once or not RUNNING:
                    break
                deadline = time.monotonic() + args.interval
                while RUNNING and time.monotonic() < deadline:
                    remaining = max(0.0, deadline - time.monotonic())
                    time.sleep(min(1.0, remaining))
    except Exception:
        logging.exception("MongoDB upload failed.")
        return 1

    logging.info("Simulator stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
