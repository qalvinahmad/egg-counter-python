"""Puts detection, belt motion and counting together, one frame at a time."""
from .detector import EggDetector
from .tracker import DIRECTIONS, BeltMotion, PassCounter


class EggCounter:
    def __init__(self, direction="auto", line=0.5, sensitivity=0.6):
        if direction != "auto" and direction not in DIRECTIONS:
            raise ValueError("Unknown direction: {}".format(direction))
        if not 0 < line < 1:
            raise ValueError("The line must be between 0 and 1")
        self.detector = EggDetector(sensitivity)
        self.motion = BeltMotion()
        self.passes = PassCounter()
        self.line = line  # position along the travel direction, 0 = where eggs enter
        self._direction = direction
        self._waiting = []  # frames seen before the direction was known
        self.size = None  # (width, height) of the working frame

    @property
    def count(self):
        return self.passes.count

    @property
    def direction(self):
        return self.motion.direction if self._direction == "auto" else self._direction

    def feed(self, frame):
        """Process one BGR frame and return the running count."""
        centres, thickness = self.detector.detect(frame)
        shift = self.motion.update(thickness)
        self.size = thickness.shape[1], thickness.shape[0]
        if self._direction == "auto":
            self._waiting.append((centres, shift))
            if self.motion.direction is None:
                return self.count
            self._direction = self.motion.direction
            for earlier in self._waiting:
                self._track(*earlier)
            self._waiting = []
        else:
            self._track(centres, shift)
        return self.count

    def _track(self, centres, shift):
        reach = 0.9 * (self.detector.egg_radius or 1)
        self.passes.update(centres, shift, reach, self._is_past)

    def _is_past(self, x, y):
        dx, dy = DIRECTIONS[self._direction]
        position = (x / self.size[0] if dx else y / self.size[1])
        return position >= self.line if dx + dy > 0 else 1 - position >= self.line
