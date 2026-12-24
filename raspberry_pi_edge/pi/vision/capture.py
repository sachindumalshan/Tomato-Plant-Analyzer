from __future__ import annotations

from pathlib import Path


def capture_frame(camera_index: int = 0, width: int = 1280, height: int = 720):
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required for webcam capture.") from exc

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open camera index {camera_index}.")

    try:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        ok, frame = cap.read()
        if not ok or frame is None:
            raise RuntimeError("Failed to capture frame from webcam.")
        return frame
    finally:
        cap.release()


def save_frame(frame, output_path: Path) -> bytes:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required for webcam capture.") from exc

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_path), frame)
    success, encoded = cv2.imencode(".jpg", frame)
    if not success:
        raise RuntimeError("Could not encode captured frame.")
    return encoded.tobytes()


def encode_frame_bytes(frame) -> bytes:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required for webcam capture.") from exc

    success, encoded = cv2.imencode(".jpg", frame)
    if not success:
        raise RuntimeError("Could not encode captured frame.")
    return encoded.tobytes()
