"""GPIO lines requested by name through libgpiod, board-agnostic.

A pin is a line name from the device tree (``gpio-line-names``): ``GPIO17`` on the
Raspberry Pi, the shield net names (``LED_R``...) on the Orange Pi. A bare number
is taken as a Pi BCM number, so existing ``PLANNER_*_PIN=17`` settings still work.
"""

import threading
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import gpiod
from colorzero import Color
from gpiod.line import Bias, Direction, Edge, Value

CONSUMER = "cogip-planner"


def find_line(pin: str) -> tuple[Path, int]:
    """Return the gpiochip path and offset of the line named ``pin``."""
    name = f"GPIO{pin}" if pin.isdigit() else pin
    for path in sorted(Path("/dev").glob("gpiochip*")):
        try:
            with gpiod.Chip(str(path)) as chip:
                return path, chip.line_offset_from_id(name)
        except OSError:
            continue
    raise ValueError(f"GPIO line '{name}' not found on any gpiochip")


class OutputLine:
    """Single output line, same on()/off() interface as gpiozero.OutputDevice."""

    def __init__(self, pin: str, initial: bool = False):
        path, self._offset = find_line(pin)
        self._request = gpiod.request_lines(
            str(path),
            consumer=CONSUMER,
            config={self._offset: gpiod.LineSettings(direction=Direction.OUTPUT, output_value=Value(initial))},
        )

    @property
    def value(self) -> bool:
        return self._request.get_value(self._offset) == Value.ACTIVE

    @value.setter
    def value(self, on: bool):
        self._request.set_value(self._offset, Value(bool(on)))

    def on(self):
        self.value = True

    def off(self):
        self.value = False

    def close(self):
        self._request.release()


class RGBLine:
    """RGB LED on three output lines. No PWM: the dominant channels are lit."""

    def __init__(self, red: str, green: str, blue: str, initial_value: tuple[float, float, float] = (0, 0, 0)):
        self._lines = [OutputLine(red), OutputLine(green), OutputLine(blue)]
        self.color = initial_value

    @property
    def color(self) -> Color:
        return Color(*(float(line.value) for line in self._lines))

    @color.setter
    def color(self, value: Color | tuple[float, float, float]):
        # Relative threshold so dim named colors keep their hue (green is 0.5, lightblue -> cyan)
        peak = max(value)
        for line, channel in zip(self._lines, value):
            line.value = peak > 0 and channel >= 0.8 * peak

    def off(self):
        self.color = (0, 0, 0)

    def close(self):
        for line in self._lines:
            line.close()


class InputLine:
    """Input line with edge callbacks, same interface as the gpiozero.Button we used."""

    def __init__(self, pin: str, pull_up: bool = False):
        path, self._offset = find_line(pin)
        self._request = gpiod.request_lines(
            str(path),
            consumer=CONSUMER,
            config={
                self._offset: gpiod.LineSettings(
                    direction=Direction.INPUT,
                    edge_detection=Edge.BOTH,
                    bias=Bias.PULL_UP if pull_up else Bias.PULL_DOWN,
                    active_low=pull_up,
                )
            },
        )
        self.when_activated: Callable[[], None] | None = None
        self.when_deactivated: Callable[[], None] | None = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._watch, name=f"gpio-{pin}", daemon=True)
        self._thread.start()

    @property
    def is_pressed(self) -> bool:
        return self._request.get_value(self._offset) == Value.ACTIVE

    def _watch(self):
        while not self._stop.is_set():
            if not self._request.wait_edge_events(timedelta(seconds=0.5)):
                continue
            for event in self._request.read_edge_events():
                callback = (
                    self.when_activated
                    if event.event_type == gpiod.EdgeEvent.Type.RISING_EDGE
                    else self.when_deactivated
                )
                if callback:
                    callback()

    def close(self):
        self._stop.set()
        self._thread.join()
        self._request.release()


class MockInputLine:
    """Stand-in when no starter is wired; the simulation drives it with set_pressed()."""

    def __init__(self):
        self.when_activated: Callable[[], None] | None = None
        self.when_deactivated: Callable[[], None] | None = None
        self._pressed = False

    @property
    def is_pressed(self) -> bool:
        return self._pressed

    def set_pressed(self, pressed: bool):
        if pressed == self._pressed:
            return
        self._pressed = pressed
        callback = self.when_activated if pressed else self.when_deactivated
        if callback:
            callback()

    def close(self):
        pass
