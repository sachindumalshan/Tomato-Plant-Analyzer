from __future__ import annotations

import time


class SoilMoistureReader:
    """Reads a row of soil-moisture values from an ESP32 over serial."""

    def __init__(self, baud_rate: int = 115200, timeout: int = 1, port: str | None = None):
        self.baud_rate = baud_rate
        self.timeout = timeout
        self.port = port

    def _detect_serial_port(self):
        import serial
        import serial.tools.list_ports

        if self.port:
            return serial.Serial(self.port, self.baud_rate, timeout=self.timeout)

        for candidate in serial.tools.list_ports.comports():
            try:
                return serial.Serial(candidate.device, self.baud_rate, timeout=self.timeout)
            except serial.SerialException:
                continue
        return None

    def read_row(self, expected_count: int = 3) -> list[float]:
        ser = None
        while ser is None:
            ser = self._detect_serial_port()
            if ser is None:
                time.sleep(2)

        try:
            ser.write(b"S")
            raw = ser.readline().decode("utf-8", errors="ignore").strip()
        finally:
            ser.close()

        if not raw:
            return [0.0] * expected_count

        values = [float(value) for value in raw.split(",") if value.strip()]
        while len(values) < expected_count:
            values.append(values[-1] if values else 0.0)
        return values[:expected_count]
