from __future__ import annotations


def _gray_world_white_balance(frame):
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("OpenCV and NumPy are required for surface-area estimation.") from exc

    b, g, r = cv2.split(frame.astype(np.float32))
    eps = 1e-6
    mean_b = float(b.mean()) + eps
    mean_g = float(g.mean()) + eps
    mean_r = float(r.mean()) + eps
    mean_gray = (mean_b + mean_g + mean_r) / 3.0

    b = np.clip(b * (mean_gray / mean_b), 0, 255)
    g = np.clip(g * (mean_gray / mean_g), 0, 255)
    r = np.clip(r * (mean_gray / mean_r), 0, 255)
    return cv2.merge((b, g, r)).astype(np.uint8)


def estimate_surface_area(frame) -> float:
    """Estimate visible leaf surface area in pixels.

    This version is tuned for a white background and is more stable than the
    old edge-based contour method when leaves overlap or shadows are present.
    """

    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("OpenCV and NumPy are required for surface-area estimation.") from exc

    balanced = _gray_world_white_balance(frame)
    blurred = cv2.GaussianBlur(balanced, (5, 5), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    lower_green = np.array([20, 30, 15], dtype=np.uint8)
    upper_green = np.array([100, 255, 255], dtype=np.uint8)
    green_mask = cv2.inRange(hsv, lower_green, upper_green)

    b, g, r = cv2.split(blurred)
    excess_green = (2 * g.astype(np.int16)) - r.astype(np.int16) - b.astype(np.int16)
    excess_mask = np.where(excess_green > 15, 255, 0).astype(np.uint8)

    mask = cv2.bitwise_and(green_mask, excess_mask)

    kernel = np.ones((5, 5), dtype=np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=3)
    mask = cv2.GaussianBlur(mask, (3, 3), 0)
    _, mask = cv2.threshold(mask, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cleaned_mask = np.zeros_like(mask)
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < 300:
            continue
        cv2.drawContours(cleaned_mask, [contour], -1, 255, thickness=cv2.FILLED)

    return float(cv2.countNonZero(cleaned_mask))
