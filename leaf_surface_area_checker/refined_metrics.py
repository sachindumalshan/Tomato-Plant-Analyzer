from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class SurfaceAreaResult:
    area_px: float
    contour_count: int
    coverage_pct: float
    mask: object | None = None
    annotated_frame: object | None = None


def _gray_world_white_balance(frame):
    """Normalize color balance so the leaf mask is less sensitive to lighting."""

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


def estimate_leaf_surface_area(frame, min_contour_area: int = 300) -> SurfaceAreaResult:
    """Estimate total visible leaf surface area from a webcam frame.

    The implementation uses lighting normalization, HSV green masking,
    morphology, and contour filtering so the result is more stable than a
    single-edge contour pass.
    """

    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("OpenCV and NumPy are required for surface-area estimation.") from exc

    balanced = _gray_world_white_balance(frame)
    blurred = cv2.GaussianBlur(balanced, (5, 5), 0)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    # Green-leaf mask tuned for leaves on a white or lightly shadowed background.
    lower_green = np.array([20, 30, 15], dtype=np.uint8)
    upper_green = np.array([100, 255, 255], dtype=np.uint8)
    green_mask = cv2.inRange(hsv, lower_green, upper_green)

    # Keep only reasonably green pixels, but let shadows on the leaf remain.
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
    annotated = frame.copy()
    cleaned_mask = np.zeros_like(mask)
    kept_contours = 0

    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area < min_contour_area:
            continue
        kept_contours += 1
        cv2.drawContours(annotated, [contour], -1, (0, 255, 0), 2)
        cv2.drawContours(cleaned_mask, [contour], -1, 255, thickness=cv2.FILLED)

    area_px = float(cv2.countNonZero(cleaned_mask))
    coverage_pct = float((area_px / cleaned_mask.size) * 100.0) if cleaned_mask.size else 0.0

    return SurfaceAreaResult(
        area_px=area_px,
        contour_count=kept_contours,
        coverage_pct=coverage_pct,
        mask=cleaned_mask,
        annotated_frame=annotated,
    )
