import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtCore import QPoint, QRect
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication
from PyQt6.QtTest import QTest
from PyQt6.QtGui import QCloseEvent
from unittest.mock import Mock
from sprites import Sprite, LAYOUTS
from main import Overlay, Landing

app = QApplication.instance() or QApplication([])


class UITests(unittest.TestCase):
    def test_close_during_location_is_ignored_without_tray(self):
        window = Landing()
        window.locator = Mock()
        window.locator.isRunning.return_value = True
        event = QCloseEvent()
        window.closeEvent(event)
        self.assertFalse(event.isAccepted())
        window.locator = None

    def test_queued_locator_result_keeps_request_busy(self):
        window = Landing()
        window.locating = True
        with patch('main.validate_target') as validate:
            self.assertFalse(window.accept_paths(['different-target']))
            validate.assert_not_called()
        window.locating = False

    def test_starts_walking_without_position_click(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Overlay(Path(d), app.primaryScreen())
            self.assertEqual(overlay.phase, 'walking')
            self.assertTrue(overlay.movement.state().value != 0)
            self.assertNotIn('点击文件图标', overlay.caption.text())
            overlay.close()

    def test_original_icon_hidden_until_swallow_and_moves_to_mouth(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Overlay(Path(d), app.primaryScreen(), target_rect=QRect(300,300,48,48))
            self.assertTrue(overlay.icon.isHidden())
            overlay.movement.stop()
            overlay.sprite.move(120,250)
            overlay.await_confirmation()
            with patch('main.Recycler.start'):
                overlay.eat()
                overlay.swallow_animation.setCurrentTime(250)
                self.assertFalse(overlay.icon.isHidden())
                overlay.swallow_animation.setCurrentTime(500)
                self.assertLess(overlay.icon.width(), 8)
                self.assertLess(abs(overlay.icon.geometry().center().x() - 185), 4)
                self.assertLess(abs(overlay.icon.geometry().center().y() - 285), 4)
                overlay.phase = 'failed'
                overlay.close()

    def test_poop_drops_after_success_and_stops_on_close(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Overlay(Path(d), app.primaryScreen())
            overlay.movement.stop()
            overlay.sprite.move(250, 200)
            overlay.recycle_done('')
            self.assertTrue(overlay.poop.isHidden())
            QTest.qWait(850)
            self.assertFalse(overlay.poop.isHidden())
            self.assertEqual(overlay.poop_animation.duration(), 320)
            self.assertGreater(overlay.poop_animation.endValue().y(), overlay.poop_animation.startValue().y())
            overlay.close()
            self.assertFalse(overlay.poop_timer.isActive())
            self.assertEqual(overlay.poop_animation.state().value, 0)

    def test_failure_does_not_produce_poop(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Overlay(Path(d), app.primaryScreen())
            overlay.movement.stop()
            overlay.recycle_done('locked')
            self.assertTrue(overlay.poop.isHidden())
            self.assertFalse(overlay.poop_timer.isActive())
            overlay.close()

    def test_all_sheets_and_finish(self):
        sprite = Sprite()
        for name, (cols, rows) in LAYOUTS.items():
            sprite.play(name)
            expected = {'eat': 6, 'squat': 12}.get(name, cols * rows)
            self.assertEqual(len(sprite.frames), expected)
            self.assertFalse(sprite.pixmap().isNull())
            for _ in range(expected):
                sprite.advance()
            self.assertFalse(sprite.timer.isActive())
        sprite.close()

    def test_mac_animation_cadence(self):
        sprite = Sprite()
        for name, interval in [('walk', 125), ('eat', 125), ('squat', 125), ('laugh', 90), ('run', 100)]:
            sprite.play(name)
            self.assertEqual(sprite.timer.interval(), interval)
        sprite.play('eat')
        self.assertEqual(sprite.frames[2].toImage(), sprite.frames[3].toImage())
        self.assertEqual(sprite.frames[0].toImage(), sprite.frames[-1].toImage())
        sprite.close()

    def test_cancel_stops_animation(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Overlay(Path(d), app.primaryScreen())
            overlay.begin_walk(QPoint(300, 300))
            overlay.close()
            self.assertFalse(overlay.sprite.timer.isActive())
            self.assertEqual(overlay.movement.state().value, 0)

    def test_run_leaves_to_left_like_mac(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Overlay(Path(d), app.primaryScreen())
            overlay.phase = 'laughing'
            overlay.animation_finished()
            self.assertLess(overlay.movement.endValue().x(), 0)
            overlay.close()

    def test_confirmation_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            overlay = Overlay(Path(d), app.primaryScreen())
            overlay.begin_walk(QPoint(300, 300))
            overlay.movement.stop()
            overlay.await_confirmation()
            self.assertEqual(overlay.phase, 'confirm')
            overlay.recycle_done('locked')
            self.assertEqual(overlay.phase, 'failed')
            self.assertIn('locked', overlay.caption.text())
            self.assertTrue(Path(d).exists())
            overlay.close()

    def test_reject_multiple_drop_urls(self):
        window = Landing()
        self.assertFalse(window.accept_paths(['a', 'b']))
        self.assertIsNone(window.overlay)
        window.close()
