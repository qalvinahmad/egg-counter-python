"""A drawn conveyor belt with a known number of eggs, for trying the program and testing it."""
from collections import Counter

import cv2
import numpy as np

TURNS = {"down": None, "up": cv2.ROTATE_180, "right": cv2.ROTATE_90_COUNTERCLOCKWISE,
         "left": cv2.ROTATE_90_CLOCKWISE}

# What is drawn on the shells: (grade it should get, condition, how many eggs in 100, stain radius)
SHELLS = [("AAA", "clean", 70, 0), ("AA", "clean", 9, 1.7), ("A", "dirty", 9, 3.6),
          ("B", "dirty", 6, 6.5), ("B", "cracked", 6, 0)]
FINE = 4  # eggs are drawn this much larger and then scaled down


class DemoBelt:
    """Behaves like cv2.VideoCapture. Every egg passes completely through the picture."""

    width, height, speed = 640, 480, 4

    def __init__(self, eggs=60, direction="down", seed=7):
        self.total = eggs
        self.direction = direction
        self._random = np.random.default_rng(seed)
        self._eggs = self._place(eggs)
        # Drawn from a second generator, so that the shells do not change where the eggs lie.
        shells = np.random.default_rng(seed + 1000)
        shares = np.array([share for _, _, share, _ in SHELLS]) / 100
        kinds = [SHELLS[i] for i in shells.choice(len(SHELLS), eggs, p=shares)]
        self.grades = Counter(kind[0] for kind in kinds)
        self.conditions = Counter(kind[1] for kind in kinds)
        self._pictures = [_draw_egg(shells, kind, *egg[2:]) for kind, egg in zip(kinds, self._eggs)]
        self._frame = 0
        lowest = min(y for _, y, *_ in self._eggs)
        self._frames = int((self.height - lowest + 60) / self.speed)

    def _place(self, eggs):
        """Rows of eggs above the picture, close enough that many of them touch."""
        placed, y = [], -40.0
        while len(placed) < eggs:
            columns = self._random.permutation(6)[: self._random.integers(2, 6)]
            for column in columns[: eggs - len(placed)]:
                x = 115 + column * 82 + self._random.uniform(-4, 4)
                size = self._random.uniform(27, 30), self._random.uniform(34, 37)
                placed.append((x, y + self._random.uniform(-4, 4), size, self._random.uniform(0, 180),
                               int(self._random.integers(200, 235))))
            y -= self._random.uniform(82, 96)
        return placed

    def read(self):
        if self._frame >= self._frames:
            return False, None
        travelled = self._frame * self.speed
        frame = np.full((self.height, self.width, 3), (44, 50, 52), np.uint8)
        for y in range(travelled % 24 - 24, self.height, 24):
            cv2.rectangle(frame, (50, y), (590, y + 13), (62, 74, 78), -1)
        for x in (0, 600):
            cv2.rectangle(frame, (x, 0), (x + 40, self.height), (70, 70, 66), -1)
        for (x, y, size, angle, _), (picture, cover) in zip(self._eggs, self._pictures):
            centre = (int(x), int(y + travelled))
            axes = (int(size[0]), int(size[1]))
            cv2.ellipse(frame, (centre[0] + 4, centre[1] + 6), axes, angle, 0, 360, (30, 34, 36), -1, cv2.LINE_AA)
            _paste(frame, picture, cover, centre)
        self._frame += 1
        turn = TURNS[self.direction]
        return True, frame if turn is None else cv2.rotate(frame, turn)

    def release(self):
        pass


def _draw_egg(random, kind, size, angle, shade):
    """One egg as (picture, how much each pixel covers what is behind it)."""
    _, condition, _, stain = kind
    half = 42 * FINE
    y, x = np.mgrid[-half:half, -half:half].astype(np.float32) / FINE
    turn = np.deg2rad(angle)
    across = (x * np.cos(turn) + y * np.sin(turn)) / size[0]
    along = (y * np.cos(turn) - x * np.sin(turn)) / size[1]
    cover = (across ** 2 + along ** 2 <= 1).astype(np.float32)
    light = 16 - 26 * (((x + 6) / 34) ** 2 + ((y + 8) / 34) ** 2)  # brightest towards the lamp
    picture = np.stack([shade - 20 + light, shade - 7 + light, shade + light], axis=-1)

    middle = np.array([half, half]) + random.uniform(-7, 7, 2) * FINE
    if stain:
        around = np.linspace(0, 2 * np.pi, 20, endpoint=False)
        reach = stain * FINE * random.uniform(0.85, 1.15, 20)
        edge = middle + np.column_stack([np.cos(around), np.sin(around)]) * reach[:, None]
        cv2.fillPoly(picture, [np.round(edge).astype(np.int32)], (72, 104, 138))
    if condition == "cracked":
        heading = random.uniform(0, 2 * np.pi)
        steps = heading + random.normal(0, 0.5, 9)
        points = np.cumsum(np.column_stack([np.cos(steps), np.sin(steps)]) * 4.6 * FINE, axis=0)
        points += np.array([half, half]) - points.mean(axis=0)
        cv2.polylines(picture, [np.round(points).astype(np.int32)], False, (84, 92, 98), FINE + 1)

    small = (2 * half // FINE,) * 2
    return (cv2.resize(picture, small, interpolation=cv2.INTER_AREA),
            cv2.resize(cover, small, interpolation=cv2.INTER_AREA)[:, :, None])


def _paste(frame, picture, cover, centre):
    half = picture.shape[0] // 2
    left, top = centre[0] - half, centre[1] - half
    rows = slice(max(0, -top), min(2 * half, frame.shape[0] - top))
    columns = slice(max(0, -left), min(2 * half, frame.shape[1] - left))
    if rows.start >= rows.stop or columns.start >= columns.stop:
        return
    behind = frame[top + rows.start:top + rows.stop, left + columns.start:left + columns.stop]
    share = cover[rows, columns]
    behind[:] = np.clip(picture[rows, columns] * share + behind * (1 - share), 0, 255).astype(np.uint8)
