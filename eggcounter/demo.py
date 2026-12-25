"""A drawn conveyor belt with a known number of eggs, for trying the program and testing it."""
import cv2
import numpy as np

TURNS = {"down": None, "up": cv2.ROTATE_180, "right": cv2.ROTATE_90_COUNTERCLOCKWISE,
         "left": cv2.ROTATE_90_CLOCKWISE}


class DemoBelt:
    """Behaves like cv2.VideoCapture. Every egg passes completely through the picture."""

    width, height, speed = 640, 480, 4

    def __init__(self, eggs=60, direction="down", seed=7):
        self.total = eggs
        self.direction = direction
        self._random = np.random.default_rng(seed)
        self._eggs = self._place(eggs)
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
        for x, y, size, angle, shade in self._eggs:
            centre = (int(x), int(y + travelled))
            axes = (int(size[0]), int(size[1]))
            cv2.ellipse(frame, (centre[0] + 4, centre[1] + 6), axes, angle, 0, 360, (30, 34, 36), -1, cv2.LINE_AA)
            cv2.ellipse(frame, centre, axes, angle, 0, 360, (shade - 22, shade - 8, shade), -1, cv2.LINE_AA)
            cv2.ellipse(frame, (centre[0] - 5, centre[1] - 6), (axes[0] // 2, axes[1] // 2), angle, 0, 360,
                        (shade - 6, shade + 6, shade + 12), -1, cv2.LINE_AA)
        self._frame += 1
        turn = TURNS[self.direction]
        return True, frame if turn is None else cv2.rotate(frame, turn)

    def release(self):
        pass
