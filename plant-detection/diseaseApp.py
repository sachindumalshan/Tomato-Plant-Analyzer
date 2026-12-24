#!/usr/bin/env python3
"""Classify tomato plant disease from folder images or a live camera."""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "Image_classify.keras"
DEFAULT_IMAGES_DIR = BASE_DIR / "images"
DEFAULT_OUTPUT_FILE = BASE_DIR / "ImagesAnlz.txt"
SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
IMAGE_SIZE = (180, 180)
CLASS_NAMES = [
    "Early_blight_tomato",
    "Healthy_tomato",
    "Powdery_mildew_tomato",
    "Yellow_leaf_curl_virus_tomato",
]
STATUS_BY_CLASS = {
    "Early_blight_tomato": "Early Blight",
    "Healthy_tomato": "Healthy",
    "Powdery_mildew_tomato": "Powdery Mildew",
    "Yellow_leaf_curl_virus_tomato": "Yellow leaf curl virus",
}
SOURCE = "plant-detection"
DEVICE_ID = "local-pc"
DEFAULT_DB_NAME = "tomato_analyzer"
DEFAULT_COLLECTION = "plant_status"


def load_tensorflow():
    import tensorflow as tf

    return tf


def load_model(model_path: Path):
    tf = load_tensorflow()
    from tensorflow.keras.models import load_model as keras_load_model

    return keras_load_model(str(model_path))


def load_class_names(model_path: Path) -> list[str]:
    metadata_path = model_path.with_suffix(".classes.json")
    if metadata_path.exists():
        return json.loads(metadata_path.read_text(encoding="utf-8"))
    return CLASS_NAMES


def load_image_batch(paths: list[Path]) -> np.ndarray:
    tf = load_tensorflow()
    import numpy as np

    images: list[np.ndarray] = []
    for path in paths:
        image = tf.keras.utils.load_img(path, target_size=IMAGE_SIZE)
        images.append(tf.keras.utils.img_to_array(image))
    return np.stack(images, axis=0)


def classify_scores(scores, class_names: list[str] = CLASS_NAMES) -> tuple[str, str, float]:
    index = max(range(len(scores)), key=lambda item: scores[item])
    class_name = class_names[index]
    return class_name, STATUS_BY_CLASS[class_name], float(scores[index]) * 100.0


def classify_batch(model, batch: np.ndarray, class_names: list[str] = CLASS_NAMES) -> list[tuple[str, str, float]]:
    tf = load_tensorflow()
    logits = model.predict(batch, verbose=0)
    scores = tf.nn.softmax(logits, axis=-1).numpy()
    return [classify_scores(score, class_names) for score in scores]


def format_output_line(label: str, status: str, confidence: float) -> str:
    return f"{label}|Status:{status}|{confidence:.2f}%"


def build_document(line: str, filename: str | None = None) -> dict[str, object]:
    document: dict[str, object] = {
        "timestamp": datetime.now(timezone.utc),
        "data": line,
        "source": SOURCE,
        "device_id": DEVICE_ID,
    }
    if filename:
        document["filename"] = filename
    return document


def connect_mongo(uri: str, database_name: str, collection_name: str):
    from pymongo import MongoClient

    client = MongoClient(uri)
    database = client[database_name]
    try:
        database.create_collection(
            collection_name,
            timeseries={"timeField": "timestamp"},
        )
    except Exception:
        pass
    return client, database[collection_name]


def write_output_file(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def list_input_images(images_dir: Path) -> list[Path]:
    return sorted(
        [path for path in images_dir.iterdir() if path.suffix.lower() in SUPPORTED_EXTENSIONS],
        key=lambda path: path.name.lower(),
    )


def process_folder(
    model,
    images_dir: Path,
    output_file: Path,
    class_names: list[str] = CLASS_NAMES,
    collection=None,
    delete_processed: bool = True,
) -> list[str]:
    files = list_input_images(images_dir)
    if not files:
        print(f"No supported images found in {images_dir}")
        return []

    batch = load_image_batch(files)
    predictions = classify_batch(model, batch, class_names)
    lines: list[str] = []
    documents: list[dict[str, object]] = []

    for index, (path, prediction) in enumerate(zip(files, predictions, strict=True), start=1):
        _, status, confidence = prediction
        line = format_output_line(f"P{index}", status, confidence)
        lines.append(line)
        documents.append(build_document(line, path.name))
        print(line)

    write_output_file(output_file, lines)

    if collection is not None and documents:
        collection.insert_many(documents)

    if delete_processed:
        for path in files:
            path.unlink(missing_ok=True)
            print(f"Deleted {path.name} from {images_dir}")

    print("Data upload and cleanup completed.")
    return lines


def capture_camera_frame(camera_index: int):
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required for camera mode. Install opencv-python.") from exc

    capture = cv2.VideoCapture(camera_index)
    if not capture.isOpened():
        raise RuntimeError(f"Could not open camera index {camera_index}.")

    try:
        ok, frame = capture.read()
        if not ok:
            raise RuntimeError("Could not read a frame from the camera.")
        return frame
    finally:
        capture.release()


def classify_camera_frame(model, frame, class_names: list[str] = CLASS_NAMES) -> tuple[str, str, float]:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required for camera mode. Install opencv-python.") from exc

    tf = load_tensorflow()
    resized = cv2.resize(frame, IMAGE_SIZE, interpolation=cv2.INTER_AREA)
    rgb_frame = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
    batch = tf.expand_dims(tf.keras.utils.img_to_array(rgb_frame), axis=0)
    logits = model.predict(batch, verbose=0)
    scores = tf.nn.softmax(logits[0]).numpy()
    return classify_scores(scores, class_names)


def annotate_frame(frame, status: str, confidence: float):
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required for camera mode. Install opencv-python.") from exc

    color = (0, 200, 0) if status == "Healthy" else (0, 0, 255)
    overlay = frame.copy()
    text = f"{status} ({confidence:.2f}%)"
    cv2.putText(overlay, text, (16, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2, cv2.LINE_AA)
    return overlay


class CameraStreamApp:
    def __init__(
        self,
        model,
        class_names: list[str],
        collection=None,
        output_file: Path | None = None,
        camera_index: int = 0,
        alternate_camera_index: int = 1,
        publish_interval: float = 5.0,
    ):
        try:
            import cv2
            from PIL import Image, ImageTk
            import tkinter as tk
            from tkinter import ttk
        except ImportError as exc:
            raise RuntimeError(
                "GUI mode requires pillow and tkinter. Install pillow and use a Python build with Tk support."
            ) from exc

        self.cv2 = cv2
        self.Image = Image
        self.ImageTk = ImageTk
        self.tk = tk
        self.ttk = ttk
        self.model = model
        self.class_names = class_names
        self.collection = collection
        self.output_file = output_file
        self.camera_index = camera_index
        self.alternate_camera_index = alternate_camera_index
        self.publish_interval = publish_interval
        self.active_camera_index = camera_index
        self.capture = None
        self.running = False
        self.stop_event = threading.Event()
        self.worker = None
        self.current_frame = None
        self.photo = None
        self.last_publish = 0.0
        self.latest_status = "Idle"
        self.latest_confidence = 0.0
        self.latest_line = ""
        self.root = tk.Tk()
        self.root.title("Tomato Disease Detector")
        self.root.geometry("1200x760")
        self.root.minsize(1050, 680)
        self.root.configure(bg="#0f172a")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self._configure_style()
        self._build_ui()

    def _configure_style(self):
        style = self.ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TFrame", background="#0f172a")
        style.configure("Card.TFrame", background="#111827", relief="flat")
        style.configure("TLabel", background="#0f172a", foreground="#e5e7eb", font=("Segoe UI", 11))
        style.configure("Title.TLabel", font=("Segoe UI Semibold", 22), foreground="#f8fafc")
        style.configure("Muted.TLabel", foreground="#94a3b8")
        style.configure("Status.TLabel", font=("Segoe UI Semibold", 18), foreground="#f8fafc")
        style.configure("Accent.TButton", font=("Segoe UI Semibold", 11), padding=(14, 10))
        style.map(
            "Accent.TButton",
            background=[("active", "#2563eb"), ("!disabled", "#1d4ed8")],
            foreground=[("!disabled", "#ffffff")],
        )
        style.configure("Danger.TButton", font=("Segoe UI Semibold", 11), padding=(14, 10))
        style.map(
            "Danger.TButton",
            background=[("active", "#dc2626"), ("!disabled", "#b91c1c")],
            foreground=[("!disabled", "#ffffff")],
        )
        style.configure("Secondary.TButton", font=("Segoe UI Semibold", 11), padding=(14, 10))
        style.map(
            "Secondary.TButton",
            background=[("active", "#334155"), ("!disabled", "#1f2937")],
            foreground=[("!disabled", "#ffffff")],
        )

    def _build_ui(self):
        outer = self.ttk.Frame(self.root)
        outer.pack(fill="both", expand=True, padx=18, pady=18)

        header = self.ttk.Frame(outer, style="Card.TFrame")
        header.pack(fill="x", pady=(0, 16))
        self.ttk.Label(header, text="Tomato Disease Detector", style="Title.TLabel").pack(anchor="w", padx=18, pady=(16, 2))
        self.ttk.Label(
            header,
            text="Live USB or laptop webcam detection with start, stop, and camera switching.",
            style="Muted.TLabel",
        ).pack(anchor="w", padx=18, pady=(0, 16))

        body = self.ttk.Frame(outer)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        video_card = self.ttk.Frame(body, style="Card.TFrame")
        video_card.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        video_card.rowconfigure(0, weight=1)
        video_card.columnconfigure(0, weight=1)

        self.video_label = self.tk.Label(video_card, bg="#020617", bd=0, highlightthickness=0)
        self.video_label.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        self.preview_width = 960
        self.preview_height = 540

        sidebar = self.ttk.Frame(body, style="Card.TFrame")
        sidebar.grid(row=0, column=1, sticky="nsew")
        sidebar.columnconfigure(0, weight=1)

        self.ttk.Label(sidebar, text="Status", style="Status.TLabel").grid(row=0, column=0, sticky="w", padx=16, pady=(16, 6))
        self.status_value = self.ttk.Label(sidebar, text="Idle", style="Muted.TLabel", wraplength=250)
        self.status_value.grid(row=1, column=0, sticky="w", padx=16)

        self.ttk.Label(sidebar, text="Camera", style="Status.TLabel").grid(row=2, column=0, sticky="w", padx=16, pady=(18, 6))
        self.camera_value = self.ttk.Label(sidebar, text=self._camera_name(self.active_camera_index), style="Muted.TLabel")
        self.camera_value.grid(row=3, column=0, sticky="w", padx=16)

        self.ttk.Label(sidebar, text="Last Result", style="Status.TLabel").grid(row=4, column=0, sticky="w", padx=16, pady=(18, 6))
        self.result_value = self.ttk.Label(sidebar, text="No prediction yet", style="Muted.TLabel", wraplength=250)
        self.result_value.grid(row=5, column=0, sticky="w", padx=16)

        self.ttk.Label(sidebar, text="Controls", style="Status.TLabel").grid(row=6, column=0, sticky="w", padx=16, pady=(22, 8))

        button_box = self.ttk.Frame(sidebar, style="Card.TFrame")
        button_box.grid(row=7, column=0, sticky="ew", padx=16)
        button_box.columnconfigure(0, weight=1)

        self.start_button = self.ttk.Button(button_box, text="Start", style="Accent.TButton", command=self.start)
        self.start_button.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.switch_button = self.ttk.Button(button_box, text="Switch Camera", style="Secondary.TButton", command=self.switch_camera)
        self.switch_button.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        self.stop_button = self.ttk.Button(button_box, text="Cancel", style="Danger.TButton", command=self.close)
        self.stop_button.grid(row=2, column=0, sticky="ew")

        self.ttk.Label(
            sidebar,
            text="Press Cancel or close the window to stop the stream.",
            style="Muted.TLabel",
            wraplength=250,
        ).grid(row=8, column=0, sticky="w", padx=16, pady=(24, 16))

        self._set_idle_frame()

    def _camera_name(self, index: int) -> str:
        if index == self.camera_index:
            return f"Camera {index} (primary)"
        if index == self.alternate_camera_index:
            return f"Camera {index} (secondary)"
        return f"Camera {index}"

    def _set_status(self, status: str):
        self.status_value.configure(text=status)

    def _set_result(self, line: str):
        self.result_value.configure(text=line or "No prediction yet")

    def _set_status_async(self, status: str):
        self.root.after(0, lambda: self._set_status(status))

    def _set_result_async(self, line: str):
        self.root.after(0, lambda: self._set_result(line))

    def _set_idle_frame(self):
        canvas = self.Image.new("RGB", (self.preview_width, self.preview_height), color="#020617")
        self.photo = self.ImageTk.PhotoImage(canvas)
        self.video_label.configure(image=self.photo)

    def _fit_frame(self, frame):
        frame_height, frame_width = frame.shape[:2]
        scale = min(self.preview_width / frame_width, self.preview_height / frame_height)
        new_width = max(1, int(frame_width * scale))
        new_height = max(1, int(frame_height * scale))
        resized = self.cv2.resize(frame, (new_width, new_height), interpolation=self.cv2.INTER_AREA)

        canvas = self.Image.new("RGB", (self.preview_width, self.preview_height), color="#020617")
        image = self.Image.fromarray(self.cv2.cvtColor(resized, self.cv2.COLOR_BGR2RGB))
        paste_x = (self.preview_width - new_width) // 2
        paste_y = (self.preview_height - new_height) // 2
        canvas.paste(image, (paste_x, paste_y))
        return canvas

    def _open_capture(self):
        if self.capture is not None:
            self.capture.release()
        self.capture = self.cv2.VideoCapture(self.active_camera_index)
        if not self.capture.isOpened():
            self.capture = None
            raise RuntimeError(f"Could not open camera index {self.active_camera_index}.")

    def start(self):
        if self.running:
            return
        try:
            self._open_capture()
        except RuntimeError as exc:
            self._set_status(str(exc))
            return

        self.stop_event.clear()
        self.running = True
        self.last_publish = 0.0
        self._set_status(f"Running on {self._camera_name(self.active_camera_index)}")
        self.worker = threading.Thread(target=self._worker_loop, daemon=True)
        self.worker.start()
        self.root.after(30, self._refresh_view)

    def stop(self):
        self.stop_event.set()
        self.running = False
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def close(self):
        self.stop()
        self.root.after(50, self.root.destroy)

    def switch_camera(self):
        self.active_camera_index = (
            self.alternate_camera_index if self.active_camera_index == self.camera_index else self.camera_index
        )
        self.camera_value.configure(text=self._camera_name(self.active_camera_index))
        if self.running:
            self.stop()
            self.root.after(100, self.start)
        else:
            self._set_status(f"Selected {self._camera_name(self.active_camera_index)}")

    def _worker_loop(self):
        while not self.stop_event.is_set():
            if self.capture is None:
                break

            ok, frame = self.capture.read()
            if not ok:
                self._set_status_async("Camera read failed")
                break

            now = time.monotonic()
            if not self.latest_line or now - self.last_publish >= self.publish_interval:
                _, self.latest_status, self.latest_confidence = classify_camera_frame(
                    self.model,
                    frame,
                    self.class_names,
                )
                self.latest_line = format_output_line("Live", self.latest_status, self.latest_confidence)
                self._set_result_async(self.latest_line)
                if self.collection is not None:
                    self.collection.insert_one(build_document(self.latest_line, f"camera-{self.active_camera_index}"))
                if self.output_file is not None:
                    write_output_file(self.output_file, [self.latest_line])
                self.last_publish = now

            self.current_frame = annotate_frame(frame, self.latest_status, self.latest_confidence)
            time.sleep(0.02)

    def _refresh_view(self):
        if self.current_frame is not None:
            image = self._fit_frame(self.current_frame)
            self.photo = self.ImageTk.PhotoImage(image)
            self.video_label.configure(image=self.photo)

        if self.running and not self.stop_event.is_set():
            self.root.after(30, self._refresh_view)

    def run(self):
        self.root.mainloop()


def process_camera_once(
    model,
    camera_index: int,
    class_names: list[str] = CLASS_NAMES,
    collection=None,
    output_file: Path | None = None,
    show_window: bool = False,
) -> str:
    frame = capture_camera_frame(camera_index)
    _, status, confidence = classify_camera_frame(model, frame, class_names)
    line = format_output_line("Live", status, confidence)
    print(line)

    if collection is not None:
        collection.insert_one(build_document(line, "camera-frame"))

    if output_file is not None:
        write_output_file(output_file, [line])

    if show_window:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("OpenCV is required for camera mode. Install opencv-python.") from exc

        display = annotate_frame(frame, status, confidence)
        cv2.imshow("Plant disease detection", display)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    return line


def process_camera_stream(
    model,
    camera_index: int,
    class_names: list[str] = CLASS_NAMES,
    alternate_camera_index: int = 1,
    collection=None,
    output_file: Path | None = None,
    publish_interval: float = 5.0,
) -> None:
    app = CameraStreamApp(
        model=model,
        class_names=class_names,
        collection=collection,
        output_file=output_file,
        camera_index=camera_index,
        alternate_camera_index=alternate_camera_index,
        publish_interval=publish_interval,
    )
    app.run()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", action="store_true", help="Capture one frame from the USB camera and exit")
    parser.add_argument(
        "--camera-stream",
        action="store_true",
        help="Continuously classify frames from the USB camera until you press q",
    )
    parser.add_argument("--camera-index", type=int, default=0, help="USB camera index (default: 0)")
    parser.add_argument(
        "--alternate-camera-index",
        type=int,
        default=1,
        help="Secondary camera index used by the Switch Camera button (default: 1)",
    )
    parser.add_argument(
        "--publish-interval",
        type=float,
        default=5.0,
        help="Seconds between MongoDB writes in camera-stream mode (default: 5)",
    )
    parser.add_argument(
        "--images-dir",
        type=Path,
        default=DEFAULT_IMAGES_DIR,
        help="Folder of images to classify in batch mode",
    )
    parser.add_argument(
        "--output-file",
        type=Path,
        default=DEFAULT_OUTPUT_FILE,
        help="Text file to write the latest classification output",
    )
    parser.add_argument(
        "--model",
        type=Path,
        default=MODEL_PATH,
        help="Path to the trained .keras model",
    )
    parser.add_argument(
        "--keep-images",
        action="store_true",
        help="Keep processed images in batch mode instead of deleting them",
    )
    parser.add_argument("--mongo-uri", default=os.getenv("MONGODB_URI"), help="MongoDB connection string")
    parser.add_argument("--mongo-db", default=os.getenv("MONGODB_DB", DEFAULT_DB_NAME), help="MongoDB database name")
    parser.add_argument(
        "--mongo-collection",
        default=os.getenv("MONGODB_COLLECTION", DEFAULT_COLLECTION),
        help="MongoDB collection name for status records",
    )
    parser.add_argument(
        "--no-mongo",
        action="store_true",
        help="Skip MongoDB publishing and only print the result",
    )
    parser.add_argument(
        "--show-window",
        action="store_true",
        help="Show a single camera frame in a window after classifying it",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        from dotenv import load_dotenv
    except ImportError:
        load_dotenv = None

    if load_dotenv is not None:
        load_dotenv(BASE_DIR / ".env")

    args = parse_args(argv)

    if args.camera and args.camera_stream:
        print("Choose either --camera or --camera-stream, not both.", file=sys.stderr)
        return 2

    model_path = args.model
    if not model_path.exists():
        print(f"Model file not found: {model_path}", file=sys.stderr)
        return 1

    model = load_model(model_path)
    class_names = load_class_names(model_path)

    client = None
    collection = None
    if not args.no_mongo:
        if not args.mongo_uri:
            print("MONGODB_URI is not set. Add it to .env or pass --mongo-uri.", file=sys.stderr)
            return 1

        from pymongo import MongoClient

        client = MongoClient(args.mongo_uri)
        database = client[args.mongo_db]
        try:
            database.create_collection(
                args.mongo_collection,
                timeseries={"timeField": "timestamp"},
            )
        except Exception:
            pass
        collection = database[args.mongo_collection]

    try:
        if args.camera_stream:
            process_camera_stream(
                model,
                args.camera_index,
                class_names=class_names,
                alternate_camera_index=args.alternate_camera_index,
                collection=collection,
                output_file=args.output_file,
                publish_interval=args.publish_interval,
            )
        elif args.camera:
            process_camera_once(
                model,
                args.camera_index,
                class_names=class_names,
                collection=collection,
                output_file=args.output_file,
                show_window=args.show_window,
            )
        else:
            process_folder(
                model,
                args.images_dir,
                args.output_file,
                class_names=class_names,
                collection=collection,
                delete_processed=not args.keep_images,
            )
    finally:
        if client is not None:
            client.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
