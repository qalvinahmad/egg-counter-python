"""Desktop window: the video with its marks, and the running count and grades beside it."""
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QLabel, QMainWindow, QPushButton, QSlider,
                               QVBoxLayout, QWidget)

from .grading import CONDITIONS, GRADES, RADIUS, judge
from .tracker import DIRECTIONS

WAITING, COUNTED = QColor("#f2b134"), QColor("#3fae5a")
CONDITION_COLOURS = {"clean": QColor("#3fae5a"), "dirty": QColor("#d9822b"), "cracked": QColor("#d64545")}
PICTURE = 150  # side of the picture of the last marked egg


class VideoView(QWidget):
    def __init__(self, counter):
        super().__init__()
        self.counter = counter
        self.image = None
        self.setMinimumSize(640, 480)

    def show_frame(self, frame):
        height, width = frame.shape[:2]
        self.image = QImage(frame.data, width, height, frame.strides[0], QImage.Format.Format_BGR888).copy()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#1b2421"))
        if self.image is None:
            return
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fitted = self.image.size().scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatio)
        painter.translate((self.width() - fitted.width()) / 2, (self.height() - fitted.height()) / 2)
        painter.drawImage(0, 0, self.image.scaled(fitted, Qt.AspectRatioMode.KeepAspectRatio,
                                                  Qt.TransformationMode.SmoothTransformation))
        self._draw_marks(painter, fitted.width(), fitted.height())

    def _draw_marks(self, painter, width, height):
        counter = self.counter
        if counter.direction is None:
            return
        dx, dy = DIRECTIONS[counter.direction]
        along = counter.line if dx + dy > 0 else 1 - counter.line
        painter.setPen(QPen(COUNTED, 3, Qt.PenStyle.DashLine))
        if dx:
            painter.drawLine(QPointF(along * width, 0), QPointF(along * width, height))
        else:
            painter.drawLine(QPointF(0, along * height), QPointF(width, along * height))

        scale = width / counter.size[0]
        if counter.grading:
            self._draw_grades(painter, scale)
            return
        dot = 0.3 * (counter.detector.egg_radius or 0) * scale
        painter.setPen(QPen(QColor("#1b2421"), 1.5))
        for egg in counter.passes.eggs:
            if egg.unseen == 0:
                painter.setBrush(COUNTED if egg.passed else WAITING)
                painter.drawEllipse(QPointF(egg.x * scale, egg.y * scale), dot, dot)

    def _draw_grades(self, painter, scale):
        """A coloured ring and the grade on every egg; dashed until the egg is counted."""
        radius = (self.counter.detector.egg_radius or 0) * scale
        font = QFont(self.font().family())
        font.setPixelSize(max(9, round(0.42 * radius)))
        font.setBold(True)
        painter.setFont(font)
        graded = [(egg, egg.verdict or judge(egg.looks)) for egg in self.counter.passes.eggs if not egg.unseen]
        graded = [(egg, verdict, egg.x * scale, egg.y * scale) for egg, verdict in graded if verdict]
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for egg, verdict, x, y in graded:
            colour = CONDITION_COLOURS[verdict.condition]
            painter.setPen(QPen(colour, 2.5, Qt.PenStyle.SolidLine if egg.verdict else Qt.PenStyle.DashLine))
            painter.drawEllipse(QPointF(x, y), 1.3 * radius, 1.3 * radius)
        for _, verdict, x, y in graded:  # after all rings, so that none runs through a label
            label = QRectF(x - 0.55 * radius, y - 1.62 * radius, 1.1 * radius, 0.62 * radius)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(CONDITION_COLOURS[verdict.condition])
            painter.drawRoundedRect(label, 3, 3)
            painter.setPen(QColor("white"))
            painter.drawText(label, Qt.AlignmentFlag.AlignCenter, verdict.grade)


class MainWindow(QMainWindow):
    def __init__(self, counter, source, name):
        super().__init__()
        self.counter, self.source = counter, source
        self.setWindowTitle("Egg Counter - {}".format(name))

        self._shown = None  # the verdict whose picture is in the side panel
        self.view = VideoView(counter)
        self.number = QLabel("0")
        self.number.setFont(QFont(self.font().family(), 56, QFont.Weight.Bold))
        self.state = QLabel("Finding the belt direction")
        self.state.setWordWrap(True)

        self.line = QSlider(Qt.Orientation.Horizontal, minimum=10, maximum=90, value=round(counter.line * 100))
        self.line.valueChanged.connect(self._move_line)
        self.sensitivity = QSlider(Qt.Orientation.Horizontal, minimum=30, maximum=90,
                                   value=round(counter.detector.sensitivity * 100))
        self.sensitivity.valueChanged.connect(self._set_sensitivity)
        self.pause = QPushButton("Pause")
        self.pause.clicked.connect(self._toggle)

        side = QVBoxLayout()
        side.addWidget(QLabel("Eggs counted"))
        side.addWidget(self.number)
        side.addWidget(self.state)
        side.addSpacing(16)
        if counter.grading:
            side.addLayout(self._result_table())
            side.addSpacing(16)
        side.addWidget(QLabel("Counting line"))
        side.addWidget(self.line)
        side.addWidget(QLabel("Smallest egg accepted"))
        side.addWidget(self.sensitivity)
        side.addStretch()
        side.addWidget(self.pause)
        panel = QWidget()
        panel.setFixedWidth(230)
        panel.setLayout(side)

        body = QWidget()
        layout = QHBoxLayout(body)
        layout.addWidget(self.view, 1)
        layout.addWidget(panel)
        self.setCentralWidget(body)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._next)
        self.timer.start(15)

    def _result_table(self):
        table = QGridLayout()
        self.results = {}
        for column, names in enumerate((GRADES, CONDITIONS)):
            for row, name in enumerate(names):
                number = QLabel("0")
                number.setAlignment(Qt.AlignmentFlag.AlignRight)
                label = QLabel(name if name in GRADES else name.capitalize())
                if name in CONDITIONS:
                    label.setStyleSheet("color: {}; font-weight: bold".format(CONDITION_COLOURS[name].name()))
                table.addWidget(label, row, 3 * column)
                table.addWidget(number, row, 3 * column + 1)
                self.results[name] = number
        table.setColumnMinimumWidth(2, 16)
        self.flagged = QLabel("No dirty or cracked egg yet")
        self.flagged.setWordWrap(True)
        self.flagged_picture = QLabel()
        table.addWidget(self.flagged, 4, 0, 1, 5)
        table.addWidget(self.flagged_picture, 5, 0, 1, 5)
        return table

    def _show_results(self):
        for name, label in self.results.items():
            label.setText(str(self.counter.grades[name] + self.counter.conditions[name]))
        verdict = self.counter.last_flagged
        if verdict is self._shown:
            return
        self._shown = verdict
        middle, reach = verdict.picture.shape[0] // 2, int(1.6 * RADIUS)
        picture = verdict.picture[middle - reach:middle + reach, middle - reach:middle + reach].copy()
        image = QImage(picture.data, 2 * reach, 2 * reach, picture.strides[0], QImage.Format.Format_BGR888)
        self.flagged_picture.setPixmap(QPixmap.fromImage(image).scaled(
            PICTURE, PICTURE, mode=Qt.TransformationMode.SmoothTransformation))
        self.flagged.setText("Last marked egg: {}, {}".format(verdict.grade, verdict.condition))

    def _next(self):
        ok, frame = self.source.read()
        if not ok:
            self.timer.stop()
            self.pause.setEnabled(False)
            self.state.setText("Finished")
            return
        self.counter.feed(frame)
        self.number.setText(str(self.counter.count))
        if self.counter.grading:
            self._show_results()
        if self.counter.direction:
            self.state.setText("Belt moves {}".format(self.counter.direction))
        self.view.show_frame(frame)

    def _move_line(self, value):
        self.counter.line = value / 100
        self.view.update()

    def _set_sensitivity(self, value):
        self.counter.detector.sensitivity = value / 100

    def _toggle(self):
        if self.timer.isActive():
            self.timer.stop()
            self.pause.setText("Continue")
        else:
            self.timer.start(15)
            self.pause.setText("Pause")

    def closeEvent(self, event):
        self.timer.stop()
        self.source.release()


def show(counter, source, name):
    app = QApplication.instance() or QApplication([])
    window = MainWindow(counter, source, name)
    window.show()
    app.exec()
