"""Windows target validation; never fall back to permanent deletion."""
import os
import stat
import sys
from pathlib import Path


def validate_target(value: str | Path) -> Path:
    if not str(value).strip():
        raise ValueError('请选择一个文件或文件夹。')
    raw = Path(os.path.abspath(value))
    if str(raw).startswith(('\\\\', '//')):
        raise ValueError('仅支持本地磁盘上的目标。')
    # Reject junctions and symlinks, including those in parent components.
    for part in (raw, *raw.parents):
        try:
            info = part.lstat()
        except OSError as exc:
            raise ValueError('目标不存在或无法访问。') from exc
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError('不支持符号链接、目录联接或其他重解析点。')
    path = raw.resolve(strict=True)
    protected = [Path.home(), Path(__file__).resolve().parent]
    if getattr(sys, 'frozen', False):
        protected.append(Path(sys.executable).resolve().parent)
    for name in ('WINDIR', 'SystemRoot', 'ProgramFiles', 'ProgramFiles(x86)', 'ProgramData'):
        if os.environ.get(name):
            protected.append(Path(os.environ[name]).resolve())
    if path == Path(path.anchor):
        raise ValueError('不能删除磁盘根目录。')
    for location in protected:
        if path == location or path in location.parents:
            raise ValueError('不能删除受保护的位置或其父目录。')
        if location != Path.home() and location in path.parents:
            raise ValueError('不能删除系统目录或程序文件。')
    if any(p.name.casefold() in ('$recycle.bin', 'system volume information') for p in (path, *path.parents)):
        raise ValueError('不能删除系统回收站或卷信息。')
    return path


def trash_target(value: str | Path) -> None:
    # Require IFileOperation; never silently use legacy SHFileOperation.
    from send2trash.win.modern import send2trash
    send2trash(str(validate_target(value)))
