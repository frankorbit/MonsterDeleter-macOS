import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import validate_target, trash_target


class SafetyTests(unittest.TestCase):
    def test_existing_file_and_folder(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / '中文 name.txt'
            p.write_text('test')
            self.assertEqual(validate_target(p), p.resolve())
            self.assertEqual(validate_target(d), Path(d).resolve())

    def test_missing(self):
        with self.assertRaises(ValueError):
            validate_target(Path(tempfile.gettempdir()) / 'naiwa-does-not-exist-12345')

    def test_packaged_install_directory_protected(self):
        with tempfile.TemporaryDirectory() as d:
            exe = Path(d) / 'NaiwaDeleter.exe'
            exe.touch()
            with patch.object(sys, 'frozen', True, create=True), patch.object(sys, 'executable', str(exe)):
                for p in (Path(d), exe):
                    with self.subTest(p=p), self.assertRaises(ValueError):
                        validate_target(p)

    def test_system_descendant_and_ancestor(self):
        with tempfile.TemporaryDirectory() as d:
            system = Path(d) / 'system'
            system.mkdir()
            child = system / 'file'
            child.touch()
            with patch.dict(os.environ, {'WINDIR': str(system)}):
                for p in (Path(d), system, child):
                    with self.subTest(p=p), self.assertRaises(ValueError):
                        validate_target(p)

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'target'
            target.touch()
            link = Path(d) / 'link'
            try:
                link.symlink_to(target)
            except OSError:
                self.skipTest('Windows symlink privilege unavailable')
            with self.assertRaises(ValueError):
                validate_target(link)

    def test_network_and_blank_rejected(self):
        for p in ('', r'\\server\share\file'):
            with self.subTest(p=p), self.assertRaises(ValueError):
                validate_target(p)

    def test_protected(self):
        for p in [Path.home(), Path(Path.home().anchor), Path(os.environ['WINDIR'])]:
            with self.subTest(p=p), self.assertRaises(ValueError):
                validate_target(p)

    def test_recycle_failure_propagates_without_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'keep.txt'
            p.write_text('keep')
            with patch('send2trash.win.modern.send2trash', side_effect=OSError('locked')):
                with self.assertRaises(OSError):
                    trash_target(p)
            self.assertTrue(p.exists())

    def test_revalidates_before_recycling(self):
        with patch('send2trash.win.modern.send2trash') as recycle:
            with self.assertRaises(ValueError):
                trash_target(Path.home())
            recycle.assert_not_called()


if __name__ == '__main__':
    unittest.main()
