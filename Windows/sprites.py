"""Sprite sheets supplied by this repository; Qt coordinates are logical pixels."""
import sys
from pathlib import Path
from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QLabel

LAYOUTS = {'walk': (8, 1), 'idle': (3, 1), 'look-around': (1, 1),
           'eat': (5, 1), 'squat': (8, 1), 'laugh': (5, 5), 'run': (8, 1)}
FRAME_SEQUENCES = {'eat': [0, 1, 2, 2, 0, 0],
                   'squat': [0, 1, 2, 3, 4, 5, 5, 5, 5, 5, 6, 7]}
FRAME_INTERVALS = {'laugh': 90, 'run': 100}


def resource_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS) / 'Resources' / 'Naiwa'
    return Path(__file__).resolve().parents[1] / 'Resources' / 'Naiwa'


class Sprite(QLabel):
    finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.frames = []
        self.index = 0

    def play(self, name: str, loop: bool = False):
        self.timer.stop()
        cols, rows = LAYOUTS[name]
        sheet = QPixmap(str(resource_dir() / f'naiwa-{name}.png'))
        if sheet.isNull():
            raise RuntimeError(f'无法加载奶蛙素材：{name}')
        w, h = sheet.width() // cols, sheet.height() // rows
        self.frames = [sheet.copy(c * w, r * h, w, h) for r in range(rows) for c in range(cols)]
        if name in FRAME_SEQUENCES:
            self.frames = [self.frames[i] for i in FRAME_SEQUENCES[name]]
        self.index, self.loop = 0, loop
        self.setPixmap(self.frames[0])
        self.resize(w, h)
        self.show()
        self.timer.start(FRAME_INTERVALS.get(name, 125))

    def advance(self):
        self.index += 1
        if self.index == len(self.frames):
            if not self.loop:
                self.timer.stop()
                self.index -= 1
                self.finished.emit()
                return
            self.index = 0
        self.setPixmap(self.frames[self.index])
