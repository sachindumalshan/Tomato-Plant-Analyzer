from __future__ import annotations

import time


class SingleAxisStepper:
    """Minimal 28BYJ-48/ULN2003-style stepper controller for one axis only."""

    step_sequence = (
        (1, 0, 0, 1),
        (1, 0, 0, 0),
        (1, 1, 0, 0),
        (0, 1, 0, 0),
        (0, 1, 1, 0),
        (0, 0, 1, 0),
        (0, 0, 1, 1),
        (0, 0, 0, 1),
    )

    def __init__(self, pins: tuple[int, int, int, int], step_delay_s: float, steps_per_slot: int, home_steps: int):
        self.pins = pins
        self.step_delay_s = step_delay_s
        self.steps_per_slot = steps_per_slot
        self.home_steps = home_steps
        self._gpio = None
        self._current_slot = 1
        self._setup_gpio()

    def _setup_gpio(self) -> None:
        try:
            import RPi.GPIO as GPIO
        except ImportError as exc:
            raise RuntimeError("RPi.GPIO is required on the Raspberry Pi.") from exc

        self._gpio = GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        for pin in self.pins:
            GPIO.setup(pin, GPIO.OUT)
            GPIO.output(pin, 0)

    def _step_motor(self, step_index: int) -> None:
        assert self._gpio is not None
        for pin_index, pin in enumerate(self.pins):
            self._gpio.output(pin, self.step_sequence[step_index][pin_index])

    def _rotate_steps(self, steps: int) -> None:
        if steps == 0:
            return

        step_range = range(8) if steps > 0 else range(7, -1, -1)
        for _ in range(abs(steps)):
            for step_index in step_range:
                self._step_motor(step_index)
                time.sleep(self.step_delay_s)

    def move_to_slot(self, target_slot: int) -> None:
        delta_slots = target_slot - self._current_slot
        self._rotate_steps(delta_slots * self.steps_per_slot)
        self._current_slot = target_slot

    def home(self) -> None:
        self._rotate_steps(-self.home_steps)
        self._current_slot = 1

    def cleanup(self) -> None:
        if self._gpio is not None:
            self._gpio.cleanup()
