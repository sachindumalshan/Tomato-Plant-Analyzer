from __future__ import annotations


class TemperatureHumiditySensor:
    """Reads ambient temperature and humidity from a DHT sensor."""

    def __init__(self, pin: int, sensor_type: str = "DHT11"):
        self.pin = pin
        self.sensor_type = sensor_type

    def read(self) -> tuple[float | None, float | None]:
        try:
            import Adafruit_DHT
        except ImportError as exc:
            raise RuntimeError("Install Adafruit_DHT on the Raspberry Pi.") from exc

        sensor = getattr(Adafruit_DHT, self.sensor_type, Adafruit_DHT.DHT11)
        humidity, temperature = Adafruit_DHT.read_retry(sensor, self.pin)
        return (
            round(float(temperature), 1) if temperature is not None else None,
            round(float(humidity), 1) if humidity is not None else None,
        )
