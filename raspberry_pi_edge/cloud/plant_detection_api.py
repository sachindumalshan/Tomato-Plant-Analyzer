from __future__ import annotations

import base64
import io
import json
import os
from pathlib import Path

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image


BASE_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = Path(os.getenv("PLANT_MODEL_PATH", "/home/plant-detection/Image_classify.keras"))
CLASS_NAMES_PATH = MODEL_PATH.with_suffix(".classes.json")
MONGO_URI = os.getenv("MONGODB_URI")
MONGO_DB = os.getenv("MONGODB_DB", "sensor_data")

app = FastAPI(title="Tomato Plant Detection API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL = None
CLASS_NAMES: list[str] = []


def load_class_names() -> list[str]:
    if CLASS_NAMES_PATH.exists():
        return json.loads(CLASS_NAMES_PATH.read_text(encoding="utf-8"))
    return [
        "Early_blight_tomato",
        "Healthy_tomato",
        "Powdery_mildew_tomato",
        "Yellow_leaf_curl_virus_tomato",
    ]


def load_model():
    global MODEL, CLASS_NAMES
    if MODEL is not None:
        return MODEL

    try:
        import tensorflow as tf
    except ImportError as exc:
        raise RuntimeError("TensorFlow must be installed on the Azure VM.") from exc

    from tensorflow.keras.models import load_model as keras_load_model

    MODEL = keras_load_model(str(MODEL_PATH))
    CLASS_NAMES = load_class_names()
    return MODEL


def predict_image(image_bytes: bytes) -> tuple[str, float]:
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise RuntimeError("TensorFlow must be installed on the Azure VM.") from exc

    model = load_model()
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((180, 180))
    arr = np.asarray(image, dtype=np.float32)
    logits = model.predict(tf.expand_dims(arr, axis=0), verbose=0)
    scores = tf.nn.softmax(logits[0]).numpy()
    index = int(np.argmax(scores))
    return CLASS_NAMES[index], float(scores[index]) * 100.0


def save_prediction_to_mongo(plant_id: int, filename: str, image_bytes: bytes, label: str, confidence: float) -> None:
    if not MONGO_URI:
        return

    try:
        from pymongo import MongoClient
    except ImportError as exc:
        raise RuntimeError("pymongo must be installed on the Azure VM.") from exc

    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB]
    try:
        db.create_collection("plant_status", timeseries={"timeField": "timestamp"})
    except Exception:
        pass
    try:
        db.create_collection("plant_images", timeseries={"timeField": "timestamp"})
    except Exception:
        pass

    ts_doc = {
        "timestamp": __import__("datetime").datetime.utcnow(),
        "data": f"P{plant_id}|Status:{label}|{confidence:.1f}%",
        "source": "azure-plant-detection",
        "device_id": "azure-vm",
    }
    db["plant_status"].insert_one(ts_doc)
    db["plant_images"].insert_one(
        {
            **ts_doc,
            "filename": filename,
            "image_data": base64.b64encode(image_bytes).decode("ascii"),
        }
    )
    client.close()


@app.on_event("startup")
def _startup() -> None:
    load_model()


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": MODEL is not None, "classes": CLASS_NAMES}


@app.post("/predict")
async def predict(plant_id: int = Form(0), image: UploadFile = File(...)):
    if not image.filename:
        raise HTTPException(status_code=400, detail="Missing image file name")

    image_bytes = await image.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty image file")

    label, confidence = predict_image(image_bytes)
    save_prediction_to_mongo(plant_id or 0, image.filename, image_bytes, label, confidence)
    return {"plant_id": plant_id, "label": label, "confidence": confidence}
