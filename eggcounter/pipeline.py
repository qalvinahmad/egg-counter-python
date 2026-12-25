"""Puts detection, belt motion, counting and grading together, one frame at a time."""
from collections import Counter

from .detector import EggDetector
from .grading import inspect, judge
from .tracker import DIRECTIONS, BeltMotion, PassCounter


class EggCounter:
    def __init__(self, direction="auto", line=0.5, sensitivity=0.6, grading=True):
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
        self.grading = grading
        self.grades, self.conditions = Counter(), Counter()  # of the eggs counted so far
        self.ungraded = 0  # counted, but never fully visible or too small to judge
        self.last_flagged = None  # verdict on the latest egg that was dirty or cracked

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
            crossed = [egg for earlier in self._waiting for egg in self._track(*earlier)]
            self._waiting = []
        else:
            crossed = self._track(centres, shift)
        if self.grading:
            self._inspect(frame)
            for egg in crossed:
                self._settle(egg)
        return self.count

    def _inspect(self, frame):
        """Look at every egg before the line again each time it has moved on a little."""
        radius = self.detector.egg_radius or 0
        due = [egg for egg in self.passes.eggs if egg.unseen == 0 and egg.verdict is None
               and not (egg.passed and egg.looks)
               and (egg.looked_at is None or
                    abs(egg.x - egg.looked_at[0]) + abs(egg.y - egg.looked_at[1]) > 0.7 * radius)]
        shells = inspect(frame, [(egg.x, egg.y) for egg in due], radius, frame.shape[1] / self.size[0])
        for egg, shell in zip(due, shells):
            egg.looked_at = egg.x, egg.y
            if shell is not None:
                egg.looks.append(shell)

    def _settle(self, egg):
        egg.verdict = judge(egg.looks)
        egg.looks = []
        if egg.verdict is None:
            self.ungraded += 1
            return
        self.grades[egg.verdict.grade] += 1
        self.conditions[egg.verdict.condition] += 1
        if egg.verdict.condition != "clean":
            self.last_flagged = egg.verdict

    def _track(self, centres, shift):
        reach = 0.9 * (self.detector.egg_radius or 1)
        return self.passes.update(centres, shift, reach, self._is_past)

    def _is_past(self, x, y):
        dx, dy = DIRECTIONS[self._direction]
        position = (x / self.size[0] if dx else y / self.size[1])
        return position >= self.line if dx + dy > 0 else 1 - position >= self.line
