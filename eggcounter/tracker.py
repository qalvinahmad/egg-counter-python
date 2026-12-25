"""Follows eggs along the belt and counts the ones that pass the line."""
from dataclasses import dataclass, field

import cv2
import numpy as np

DIRECTIONS = {"down": (0, 1), "up": (0, -1), "right": (1, 0), "left": (-1, 0)}


@dataclass
class Egg:
    x: float
    y: float
    passed: bool  # already beyond the line
    unseen: int = 0
    looks: list = field(default_factory=list)  # what the shell looked like so far
    looked_at: tuple = None  # where the egg was at the last look
    verdict: object = None  # set when the egg is counted


class BeltMotion:
    """Measures how far the whole belt moved between two frames."""

    def __init__(self):
        self._previous = None
        self._total = np.zeros(2)

    def update(self, thickness):
        current = thickness.astype(np.float32)
        shift = np.zeros(2)
        if self._previous is not None:
            window = cv2.createHanningWindow(current.shape[::-1], cv2.CV_32F)
            (dx, dy), confidence = cv2.phaseCorrelate(self._previous, current, window)
            if confidence > 0.1:
                shift = np.array([dx, dy])
        self._previous = current
        self._total += shift
        return shift

    @property
    def direction(self):
        """Name of the main direction so far, or None while the belt has barely moved."""
        x, y = self._total
        if max(abs(x), abs(y)) < 5:
            return None
        if abs(x) > abs(y):
            return "right" if x > 0 else "left"
        return "down" if y > 0 else "up"


class PassCounter:
    def __init__(self, patience=6):
        self.patience = patience  # frames an egg may go undetected before it is dropped
        self.eggs = []
        self.count = 0

    def update(self, centres, shift, reach, is_past):
        """
        centres: detected (x, y) positions; shift: belt movement since the last frame;
        reach: how far from its expected place an egg may be; is_past: (x, y) -> bool.
        Returns the eggs that passed the line in this frame.
        """
        expected = [(egg.x + shift[0], egg.y + shift[1]) for egg in self.eggs]
        candidates = []
        for e, (ex, ey) in enumerate(expected):
            for c, (cx, cy) in enumerate(centres):
                gap = np.hypot(cx - ex, cy - ey)
                if gap <= reach:
                    candidates.append((gap, e, c))

        crossed = []
        free_eggs, free_centres = set(range(len(self.eggs))), set(range(len(centres)))
        for _, e, c in sorted(candidates):
            if e in free_eggs and c in free_centres:
                free_eggs.remove(e)
                free_centres.remove(c)
                egg = self.eggs[e]
                egg.x, egg.y = centres[c]
                egg.unseen = 0
                if not egg.passed and is_past(egg.x, egg.y):
                    egg.passed = True
                    self.count += 1
                    crossed.append(egg)

        for e in free_eggs:
            egg = self.eggs[e]
            egg.x, egg.y = expected[e]
            egg.unseen += 1
        self.eggs = [egg for egg in self.eggs if egg.unseen <= self.patience]
        self.eggs += [Egg(*centres[c], passed=is_past(*centres[c])) for c in sorted(free_centres)]
        return crossed
