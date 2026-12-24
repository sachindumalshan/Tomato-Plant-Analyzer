from __future__ import annotations


class LaserDistanceSensor:
    """Reads distance from a ToF laser sensor such as VL53L1X.

    The implementation is intentionally lazy-loaded so the file can be
    imported on non-Raspberry Pi systems without failing immediately.
    """

    def __init__(self, offset_cm: float = 0.0):
        self.offset_cm = offset_cm
        self._sensor = None

    def _ensure_sensor(self) -> None:
        if self._sensor is not None:
            return

        try:
            import board
            import busio
            import adafruit_vl53l1x
        except ImportError as exc:
            raise RuntimeError(
                "Install adafruit-circuitpython-vl53l1x and run on the Raspberry Pi with I2C enabled."
            ) from exc

        i2c = busio.I2C(board.SCL, board.SDA)
        sensor = adafruit_vl53l1x.VL53L1X(i2c)
        sensor.start_ranging()
        self._sensor = sensor

    def read_distance_cm(self) -> float:
        self._ensure_sensor()
        raw_mm = float(self._sensor.distance)
        return max(0.0, (raw_mm / 10.0) + self.offset_cm)
