import base64
import io
import random
from datetime import datetime, timedelta, timezone

from PIL import Image

from plant_bed_simulator import (
    COLLECTION_NAMES,
    DEVICE_ID,
    SOURCE,
    make_records,
    upload_cycle,
)


class FakeCollection:
    def __init__(self):
        self.inserted = []
        self.deleted_filters = []

    def insert_many(self, documents):
        self.inserted.extend(documents)
        return type("InsertResult", (), {"inserted_ids": list(range(len(documents)))})()

    def delete_many(self, query):
        self.deleted_filters.append(query)


class FakeDatabase(dict):
    def __getitem__(self, name):
        if name not in self:
            self[name] = FakeCollection()
        return super().__getitem__(name)


def test_generates_sensor_records_for_three_active_plants():
    records = make_records(
        datetime(2026, 11, 27, tzinfo=timezone.utc),
        random.Random(42),
    )

    assert set(records) == set(COLLECTION_NAMES)
    assert len(records["plant_temp"]) == 1
    for collection in ("plant_height", "plant_area", "plant_status", "plant_soil", "plant_images"):
        assert len(records[collection]) == 3

    assert {record["source"] for record in records["plant_status"]} == {SOURCE}
    assert [record["data"].split("|")[0] for record in records["plant_height"]] == [
        "P1",
        "P2",
        "P3",
    ]


def test_fake_top_view_images_are_dashboard_compatible_pngs():
    records = make_records(
        datetime(2026, 11, 27, tzinfo=timezone.utc),
        random.Random(42),
    )

    for plant_number, record in enumerate(records["plant_images"], start=1):
        assert record["filename"] == f"image_{plant_number}.png"
        image_bytes = base64.b64decode(record["image_data"])
        with Image.open(io.BytesIO(image_bytes)) as image:
            assert image.format == "PNG"
            assert image.size == (512, 512)


def test_upload_cycle_inserts_sample_records_and_scopes_retention():
    database = FakeDatabase()
    now = datetime.now(timezone.utc)
    uploaded = upload_cycle(database, random.Random(42), retention_hours=24)

    assert uploaded == 16
    assert len(database["plant_images"].inserted) == 3
    for collection in database.values():
        query = collection.deleted_filters[0]
        assert query["source"] == SOURCE
        assert query["device_id"] == DEVICE_ID
        cutoff = query["timestamp"]["$lt"]
        assert isinstance(cutoff, datetime)
        assert now - timedelta(hours=24, seconds=2) < cutoff < now - timedelta(hours=23, minutes=59)
