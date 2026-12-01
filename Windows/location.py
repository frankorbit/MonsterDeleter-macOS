"""Resolve actual Shell item bounds through Windows UI Automation, never guess."""
import os
import subprocess
import time
from pathlib import Path


def physical_to_logical(rect, monitor, screen):
    x,y,r,b = rect
    mx,my,mr,mb = monitor
    sx,sy,sw,sh = screen
    scale_x, scale_y = sw/(mr-mx), sh/(mb-my)
    return (round(sx+(x-mx)*scale_x), round(sy+(y-my)*scale_y),
            max(1,round((r-x)*scale_x)), max(1,round((b-y)*scale_y)))


def icon_rect(rect, name_cell=None):
    x,y,r,b = rect
    w,h = r-x,b-y
    if w > h*3:  # Explorer details row: icon at leading edge.
        if name_cell:
            side = max(12,round(h*2/3))
            left = name_cell[0]-side-2
            top = y+(h-side)//2
            return left,top,left+side,top+side
        return x+2,y,x+2+min(h,32),y+min(h,32)
    side = min(w,h,64)
    return x+(w-side)//2,y,x+(w+side)//2,y+side


def locate_target(target: Path, timeout=10):
    import pythoncom
    import win32gui
    import win32com.client
    from win32com.shell import shell, shellcon
    import comtypes.client
    pythoncom.CoInitialize()
    try:
        from comtypes.gen import UIAutomationClient as module
        automation = comtypes.client.CreateObject(module.CUIAutomation, interface=module.IUIAutomation)
        shell_app = win32com.client.Dispatch('Shell.Application')
        target = target.resolve()

        def bounds(hwnd, folder):
            entry = folder.ParseName(target.name)
            if entry is None or os.path.normcase(str(entry.Path)) != os.path.normcase(str(target)):
                return None
            display_name = str(entry.Name)
            names = {target.name, display_name}
            root = automation.ElementFromHandle(hwnd)
            condition = automation.CreateOrCondition(
                automation.CreatePropertyCondition(30003,50007),
                automation.CreatePropertyCondition(30003,50029))
            elements = root.FindAll(4, condition)
            matches = [elements.GetElement(i) for i in range(elements.Length)
                       if elements.GetElement(i).CurrentName in names]
            if len(matches) != 1:
                return None
            item = matches[0]
            try:
                item.GetCurrentPattern(10017).QueryInterface(module.IUIAutomationScrollItemPattern).ScrollIntoView()
            except Exception:
                pass
            rect = item.CurrentBoundingRectangle
            result = (rect.left,rect.top,rect.right,rect.bottom)
            if item.CurrentIsOffscreen or rect.right <= rect.left or rect.bottom <= rect.top:
                return None
            center = ((rect.left+rect.right)//2,(rect.top+rect.bottom)//2)
            hit = win32gui.WindowFromPoint(center)
            if win32gui.GetAncestor(hit,2) != win32gui.GetAncestor(hwnd,2):
                return None  # Item is covered by another window.
            name_cell = None
            if rect.right-rect.left > (rect.bottom-rect.top)*3:
                children = item.FindAll(2,automation.CreateTrueCondition())
                cells = []
                for i in range(children.Length):
                    child = children.GetElement(i)
                    box = child.CurrentBoundingRectangle
                    if child.CurrentClassName == 'UIProperty' and box.right > box.left:
                        cells.append((box.left,box.top,box.right,box.bottom))
                if cells:
                    name_cell = min(cells)
            return icon_rect(result,name_cell)

        desktop_paths = [Path(shell.SHGetFolderPath(0,c,None,0)).resolve()
                         for c in (shellcon.CSIDL_DESKTOPDIRECTORY,shellcon.CSIDL_COMMON_DESKTOPDIRECTORY)]
        if target.parent in desktop_paths:
            handles=[]
            win32gui.EnumWindows(lambda hwnd,_: handles.append(hwnd), None)
            for hwnd in handles:
                view = win32gui.FindWindowEx(hwnd,0,'SHELLDLL_DefView',None)
                if view:
                    result = bounds(view, shell_app.NameSpace(0))
                    if result:
                        return result

        opened = False
        deadline = time.monotonic()+timeout
        while time.monotonic() < deadline:
            for window in shell_app.Windows():
                try:
                    folder = window.Document.Folder
                    if os.path.normcase(str(folder.Self.Path)) != os.path.normcase(str(target.parent)):
                        continue
                    hwnd = int(window.HWND)
                    if win32gui.IsIconic(hwnd):
                        win32gui.ShowWindow(hwnd,9)
                    try:
                        win32gui.SetForegroundWindow(hwnd)
                    except Exception:
                        pass
                    result = bounds(hwnd,folder)
                    if result:
                        return result
                except Exception:
                    continue
            if not opened:
                subprocess.Popen(['explorer.exe','/select,',str(target)])
                opened = True
            time.sleep(0.2)
        raise RuntimeError('无法定位目标的实际图标。请确保资源管理器可显示该目标后重试。')
    finally:
        pythoncom.CoUninitialize()
