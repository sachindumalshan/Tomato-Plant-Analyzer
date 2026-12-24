from __future__ import annotations


def estimate_surface_area(frame) -> float:
    """Legacy contour-based leaf surface area estimator copied from raspberry_pi_edge.

    This version is kept as a reference copy while the refined implementation is
    developed alongside it.
    """

    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("OpenCV and NumPy are required for surface-area estimation.") from exc

    blurred = cv2.GaussianBlur(frame, (7, 7), 1)
    gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    kernel = np.ones((5, 5), dtype=np.uint8)
    dilated = cv2.dilate(edges, kernel, iterations=1)

    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    surface_area = 0.0
    for contour in contours:
        area = float(cv2.contourArea(contour))
        if area > surface_area:
            surface_area = area
    return surface_area
