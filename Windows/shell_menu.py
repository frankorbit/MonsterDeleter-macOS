"""Explicit, current-user Explorer integration. No administrator required."""
import subprocess
import sys
from pathlib import Path

MENU = 'NaiwaDeleter'


def launch_command() -> str:
    args = [sys.executable]
    if not getattr(sys, 'frozen', False):
        args.append(str(Path(__file__).with_name('main.py').resolve()))
    return subprocess.list2cmdline(args) + ' "%1"'


def set_context_menu(enabled: bool) -> None:
    import winreg
    for kind in ('*', 'Directory'):
        path = rf'Software\Classes\{kind}\shell\{MENU}'
        if enabled:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as key:
                winreg.SetValueEx(key, '', 0, winreg.REG_SZ, '让奶蛙吃掉它')
                winreg.SetValueEx(key, 'MultiSelectModel', 0, winreg.REG_SZ, 'Single')
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path + r'\command') as key:
                winreg.SetValueEx(key, '', 0, winreg.REG_SZ, launch_command())
        else:
            for suffix in (r'\command', ''):
                try:
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path + suffix)
                except FileNotFoundError:
                    pass
