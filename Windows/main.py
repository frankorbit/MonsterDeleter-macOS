"""Naiwa for Windows. Inspired by MonsterDeleter's Qt architecture.

Independent implementation using the repository's licensed Naiwa assets.
"""
import argparse
import sys
from pathlib import Path

from PyQt6.QtCore import (Qt, QPoint, QRect, QPropertyAnimation, QEasingCurve, QThread, QTimer,
                         pyqtSignal, QSequentialAnimationGroup, QParallelAnimationGroup, QPauseAnimation)
from PyQt6.QtGui import QColor, QPainter, QCursor, QIcon
from PyQt6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QFileDialog, QMessageBox, QSystemTrayIcon, QMenu, QFileIconProvider)
from PyQt6.QtCore import QFileInfo

from core import validate_target, trash_target
from sprites import Sprite, resource_dir
from shell_menu import set_context_menu
from effects import Poop
from location import locate_target, physical_to_logical


class Locator(QThread):
    result = pyqtSignal(object, object, str)

    def __init__(self, target, parent=None):
        super().__init__(parent)
        self.target = target

    def run(self):
        try:
            self.result.emit(self.target, locate_target(self.target), '')
        except Exception as exc:
            self.result.emit(self.target, None, str(exc))


class Recycler(QThread):
    result = pyqtSignal(str)

    def __init__(self, target, parent=None):
        super().__init__(parent)
        self.target = target

    def run(self):
        try:
            trash_target(self.target)
        except Exception as exc:
            self.result.emit(str(exc))
        else:
            self.result.emit('')


class Overlay(QWidget):
    completed = pyqtSignal()

    def __init__(self, target: Path, screen, target_rect=None, target_pixmap=None):
        super().__init__()
        self.target, self.phase = target, 'ready'
        self.worker = None
        self.trash_result_value = None
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGeometry(screen.geometry())
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.poop = Poop(self)
        self.poop_timer = QTimer(self)
        self.poop_timer.setSingleShot(True)
        self.poop_timer.timeout.connect(self.drop_poop)
        self.poop_animation = QPropertyAnimation(self.poop, b'pos', self)
        self.sprite = Sprite(self)
        self.sprite.finished.connect(self.animation_finished)
        self.icon = QLabel(self)
        self.icon.setPixmap(target_pixmap if target_pixmap is not None else QFileIconProvider().icon(QFileInfo(str(target))).pixmap(48, 48))
        self.icon.setScaledContents(True)
        self.icon.resize(48, 48)
        self.icon.hide()
        self.panel = QWidget(self)
        layout = QVBoxLayout(self.panel)
        self.caption = QLabel(f'正在召唤奶蛙…\n{target.name}\nEsc 取消')
        self.caption.setWordWrap(True)
        self.caption.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.caption)
        row = QHBoxLayout()
        self.confirm = QPushButton('吃掉它（移入回收站）')
        self.confirm.clicked.connect(self.eat)
        self.confirm.hide()
        self.cancel = QPushButton('取消')
        self.cancel.clicked.connect(self.close)
        row.addWidget(self.confirm)
        row.addWidget(self.cancel)
        layout.addLayout(row)
        self.panel.setStyleSheet('QWidget {background: #fff7e5; color: #24332b; font-size: 15px;} QPushButton {padding: 10px;}')
        self.panel.setFixedWidth(min(450, self.width()))
        self.panel.adjustSize()
        self.panel.move(max(0, (self.width() - self.panel.width()) // 2), 30)
        self.movement = QPropertyAnimation(self.sprite, b'pos', self)
        self.movement.finished.connect(self.arrived)
        self.swallow_animation = QSequentialAnimationGroup(self)
        pause = QPauseAnimation(250, self.swallow_animation)
        self.swallow_animation.addAnimation(pause)
        self.swallow_motion = QPropertyAnimation(self.icon, b'geometry')
        self.swallow_motion.setDuration(250)
        self.swallow_motion.setEasingCurve(QEasingCurve.Type.InQuad)
        self.swallow_animation.addAnimation(self.swallow_motion)
        pause.finished.connect(self.start_commit)
        self.swallow_animation.finished.connect(self.icon.hide)
        self.source_rect = target_rect.translated(-self.x(), -self.y()) if target_rect is not None else QRect(self.width()//2,self.height()//2,48,48)
        point = self.source_rect.center()
        self.begin_walk(point)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 1))

    def begin_walk(self, point):
        self.phase = 'walking'
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.caption.setText(f'奶蛙正在走来…\n{self.target.name}')
        self.sprite.play('walk', True)
        self.icon.setGeometry(self.source_rect)
        self.icon.hide()  # The actual Shell icon stays visible until swallowing.
        self.destination = QPoint(max(0, min(point.x() - 180, self.width() - self.sprite.width())),
                                  max(0, min(point.y() - 35, self.height() - self.sprite.height())))
        self.movement.setDuration(2400)
        self.movement.setStartValue(QPoint(-self.sprite.width(), self.destination.y()))
        self.movement.setEndValue(self.destination)
        self.movement.setEasingCurve(QEasingCurve.Type.OutQuad)
        self.movement.start()
        self.update()

    def arrived(self):
        if self.phase == 'walking':
            self.await_confirmation()
        elif self.phase == 'running':
            self.close()

    def await_confirmation(self):
        self.phase = 'confirm'
        self.sprite.play('look-around')
        self.caption.setText(f'让奶蛙吃掉这个目标？\n{self.target}\n目标会移入回收站。')
        self.confirm.show()
        self.panel.adjustSize()

    def eat(self):
        if self.phase != 'confirm':
            return
        self.phase = 'eating'
        self.confirm.hide()
        self.cancel.setEnabled(False)
        self.caption.setText('奶蛙开吃了…')
        self.sprite.play('eat')
        mouth = self.sprite.pos() + QPoint(65,35)
        self.swallow_motion.setStartValue(self.source_rect)
        self.swallow_motion.setEndValue(QRect(mouth.x()-2,mouth.y()-2,4,4))
        self.worker = Recycler(self.target, self)
        self.worker.result.connect(self.trash_finished)
        self.swallow_animation.start()

    def start_commit(self):
        if self.phase != 'eating':
            return
        self.icon.show()
        self.icon.raise_()
        self.worker.start()

    def trash_finished(self, error):
        self.trash_result_value = error
        if self.phase == 'recycling':
            self.recycle_done(error)

    def animation_finished(self):
        if self.phase == 'eating':
            self.phase = 'recycling'
            self.caption.setText('正在移入回收站，请稍候…')
            self.sprite.play('idle', True)
            if self.trash_result_value is not None:
                self.recycle_done(self.trash_result_value)
        elif self.phase == 'squatting':
            self.phase = 'laughing'
            self.sprite.play('laugh')
        elif self.phase == 'laughing':
            self.phase = 'running'
            self.sprite.play('run', True)
            destination_x = -self.sprite.width()
            self.movement.setDuration(max(1, min(1400, round(abs(self.sprite.x() - destination_x) / 650 * 1000))))
            self.movement.setStartValue(self.sprite.pos())
            self.movement.setEndValue(QPoint(destination_x, self.sprite.y()))
            self.movement.start()

    def recycle_done(self, error):
        self.cancel.setEnabled(True)
        self.cancel.setText('关闭')
        if error:
            self.phase = 'failed'
            self.sprite.play('idle', True)
            self.caption.setText(f'未能移入回收站：\n{error}')
        else:
            self.phase = 'squatting'
            self.icon.hide()
            self.caption.setText(f'已移入回收站：{self.target.name}')
            self.sprite.play('squat')
            self.poop_timer.start(750)
        self.panel.adjustSize()

    def drop_poop(self):
        if self.phase != 'squatting':
            return
        # Match the Mac drop position relative to the sprite's rear.
        start = QPoint(self.sprite.x() + round(self.sprite.width() * 0.87) - self.poop.width() // 2,
                       self.sprite.y() + round(self.sprite.height() * 0.77) - self.poop.height() // 2)
        end = QPoint(self.sprite.x() + round(self.sprite.width() * 0.97) - self.poop.width() // 2,
                     self.sprite.y() + round(self.sprite.height() * 0.93) - self.poop.height() // 2)
        self.poop.move(start)
        self.poop.show()
        self.poop.raise_()
        self.poop_animation.setDuration(320)
        self.poop_animation.setStartValue(start)
        self.poop_animation.setEndValue(end)
        self.poop_animation.setEasingCurve(QEasingCurve.Type.InQuad)
        self.poop_animation.start()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()

    def closeEvent(self, event):
        if self.phase in ('eating', 'recycling') or (self.worker and self.worker.isRunning()):
            event.ignore()
            return
        self.sprite.timer.stop()
        self.movement.stop()
        self.poop_timer.stop()
        self.poop_animation.stop()
        self.swallow_animation.stop()
        self.completed.emit()
        event.accept()


class Landing(QWidget):
    def __init__(self):
        super().__init__()
        self.overlay = None
        self.locator = None
        self.locating = False
        self.tray = None
        self.setWindowTitle('奶蛙吃文件 · Windows')
        self.setMinimumSize(490, 420)
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        title = QLabel('奶蛙吃文件')
        title.setStyleSheet('font-size: 28px; font-weight: bold; color: #355f43;')
        layout.addWidget(title)
        self.preview = Sprite()
        self.preview.play('idle', True)
        layout.addWidget(self.preview, alignment=Qt.AlignmentFlag.AlignCenter)
        self.status = QLabel('选择或拖入一个文件 / 文件夹，召唤奶蛙。\n确认后只移入回收站。')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        for text, action in [('选择文件', self.choose_file), ('选择文件夹', self.choose_folder),
                             ('安装右键菜单', lambda: self.menu(True)),
                             ('移除右键菜单', lambda: self.menu(False)), ('退出', self.quit_app)]:
            button = QPushButton(text)
            button.clicked.connect(action)
            layout.addWidget(button)
        self.setStyleSheet('QWidget {font-family: "Microsoft YaHei"; font-size: 14px;} QPushButton {padding: 8px;}')

    def setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(QIcon(str(resource_dir().parent / 'NaiwaStatus.png')), self)
        menu = QMenu(self)
        menu.addAction('打开奶蛙', self.showNormal)
        menu.addAction('退出', self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.setToolTip('奶蛙吃文件')
        self.tray.activated.connect(lambda reason: self.showNormal() if reason == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()

    def menu(self, enabled):
        try:
            set_context_menu(enabled)
        except OSError as exc:
            QMessageBox.warning(self, '右键菜单操作失败', str(exc))
        else:
            self.status.setText('右键菜单已安装；Windows 11 中可在“显示更多选项”里找到。' if enabled else '右键菜单已移除。')

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择一个文件')
        if path:
            self.accept_paths([path])

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self, '选择一个文件夹')
        if path:
            self.accept_paths([path])

    def accept_paths(self, paths):
        if len(paths) != 1:
            self.status.setText('每次请选择一个文件或文件夹。')
            return False
        if self.overlay is not None or self.locating or (self.locator and self.locator.isRunning()):
            self.status.setText('请先完成或取消当前操作。')
            return False
        try:
            target = validate_target(paths[0])
        except (OSError, ValueError) as exc:
            self.status.setText(str(exc))
            return False
        self.status.setText('正在定位目标的实际图标…')
        self.locator = Locator(target, self)
        self.locating = True
        self.locator.result.connect(self.location_ready)
        self.hide()
        self.locator.start()
        return True

    def location_ready(self, target, physical_rect, error):
        self.locating = False
        if error:
            self.status.setText(error)
            self.showNormal()
            return
        import win32api
        try:
            x,y,r,b = physical_rect
            info = win32api.GetMonitorInfo(win32api.MonitorFromPoint(((x+r)//2,(y+b)//2)))
            screen = next((s for s in QApplication.screens() if s.name().casefold() == info['Device'].casefold()), None)
            if screen is None:
                raise RuntimeError('无法确定目标所在屏幕。')
            geo = screen.geometry()
            rect = QRect(*physical_to_logical(physical_rect, info['Monitor'], (geo.x(),geo.y(),geo.width(),geo.height())))
            desktop = screen.grabWindow(0)
            ratio = desktop.devicePixelRatio()
            crop = QRect(round((rect.x()-geo.x())*ratio),round((rect.y()-geo.y())*ratio),
                         round(rect.width()*ratio),round(rect.height()*ratio))
            snapshot = desktop.copy(crop)
            if snapshot.isNull():
                raise RuntimeError('无法读取目标图标画面。')
            self.overlay = Overlay(target, screen, rect, snapshot)
        except Exception as exc:
            self.status.setText(str(exc))
            self.showNormal()
            return
        self.overlay.completed.connect(self.overlay_closed)
        self.overlay.show()
        self.overlay.activateWindow()

    def overlay_closed(self):
        old = self.overlay
        self.overlay = None
        if old:
            old.deleteLater()
        self.showNormal()

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].isLocalFile():
            self.accept_paths([urls[0].toLocalFile()])
            event.acceptProposedAction()

    def quit_app(self):
        if self.locating or (self.locator and self.locator.isRunning()):
            self.status.setText('正在定位目标，请稍候再退出。')
            self.showNormal()
            return False
        if self.overlay:
            self.overlay.close()
            if self.overlay is not None:
                return False
        QApplication.quit()
        return True

    def closeEvent(self, event):
        if self.tray:
            self.hide()
            event.ignore()
        else:
            if self.quit_app():
                event.accept()
            else:
                event.ignore()


def main():
    parser = argparse.ArgumentParser(description='奶蛙吃文件 Windows 客户端')
    parser.add_argument('target', nargs='?')
    parser.add_argument('--smoke-test', action='store_true', help='Load all sprite resources and exit without changing files or registry')
    args = parser.parse_args()
    app = QApplication(sys.argv[:1])
    app.setApplicationName('NaiwaDeleter')
    app.setWindowIcon(QIcon(str(resource_dir().parent / 'Naiwa.ico')))
    window = Landing()
    if args.smoke_test:
        import comtypes.client
        from comtypes.gen import UIAutomationClient
        comtypes.client.CreateObject(UIAutomationClient.CUIAutomation, interface=UIAutomationClient.IUIAutomation)
        from send2trash.win.modern import send2trash
        from shell_menu import launch_command
        launch_command()
        for name in ('walk', 'idle', 'look-around', 'eat', 'squat', 'laugh', 'run'):
            window.preview.play(name)
        window.preview.timer.stop()
        return 0
    window.setup_tray()
    window.show()
    if args.target:
        window.accept_paths([args.target])
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
