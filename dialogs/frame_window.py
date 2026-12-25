from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QLabel


class FrameWindow(QLabel):
    """Shows OpenCV frames. Used instead of cv2.imshow, whose bundled Qt clashes with PyQt5 on Linux."""

    def __init__(self, title):
        super().__init__()
        self.closed = False
        self.setWindowTitle(title)

    def showFrame(self, frame):
        height, width = frame.shape[:2]
        fmt = QImage.Format_BGR888 if frame.ndim == 3 else QImage.Format_Grayscale8
        image = QImage(frame.tobytes(), width, height, frame.strides[0], fmt)
        self.setPixmap(QPixmap.fromImage(image))
        self.setFixedSize(width, height)
        self.show()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.closed = True

    def closeEvent(self, event):
        self.closed = True
