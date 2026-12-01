# 奶蛙吃文件 · Windows

Windows 10/11，Python 3.11 或更新版本（64 位）。独立客户端使用 Python + PyQt6，
参考 [MonsterDeleter](https://github.com/531149627/MonsterDeleter) 的 Windows 技术路线。
未复制其源码或分发原版音频；使用本仓库的奶蛙精灵图。

## 启动

在仓库根目录的 PowerShell 中运行：

```powershell
.\Windows\run.ps1
# 也可直接传入单个文件/目录
.\Windows\run.ps1 'C:\Users\你的用户名\Desktop\示例.txt'
```

首次运行会创建 Windows/.venv 并安装依赖。如系统不允许执行 PowerShell 脚本，
可以使用以下等价命令：

```powershell
python -m venv Windows/.venv
Windows/.venv/Scripts/python.exe -m pip install -r Windows/requirements.txt
Windows/.venv/Scripts/python.exe Windows/main.py
```

选择文件、文件夹或拖入一个目标后，程序会读取桌面或资源管理器中目标项的实际位置。
若目标不可见，会自动打开资源管理器并选中它；定位失败会显示原因，不使用预设位置代替。
无需点击文件位置。奶蛙走近后显示完整路径，点击“吃掉它”确认。
成功移入回收站后播放蹲下、便便落下、大笑、跑开的动画。
确认阶段使用共用的张望图片（原始“张望-02”，不镜像）。动画分帧顺序与 macOS 一致：
吃下 6 个播放帧，蹲下 12 个播放帧，大笑每帧 90ms，跑步每帧 100ms。
托盘共用 NaiwaStatus.png，exe 图标由现有 macOS 图标无损转封装。
走近阶段不生成额外图标。确认后，捕获的原位置图标画面会在嘴部张开时移动、缩小进入嘴里，
同时提交回收站操作；文件操作完成后再继续后续动画。定位支持 Windows 资源管理器和桌面，
第三方文件管理器会自动转到系统资源管理器进行定位。
便便使用内置矢量绘制，不依赖 Windows 的彩色 emoji 字体，也无需额外下载素材。
确认之前按 Esc 或点击取消退出；已提交回收站操作时会等待完成，避免中断文件操作。
关闭主窗口会收起到托盘，托盘单击重新打开，菜单可以退出。

## 右键菜单

主窗口点击“安装右键菜单”，为当前用户的文件与文件夹注册“让奶蛙吃掉它”。
Windows 11 中通常位于“显示更多选项”。不需要管理员权限，不会自动修改注册表。
源码模式菜单绑定当前虚拟环境和源码路径；打包模式绑定 exe 路径。
移动程序前点击“移除右键菜单”，移到新位置后重新安装。

## 打包

```powershell
.\Windows\build.ps1
# 若旧程序正在运行，可输出到独立目录
.\Windows\build.ps1 -DistDirectory dist-updated
```

产物：`Windows/dist/NaiwaDeleter.exe`，包含奶蛙精灵图及素材许可，目标机器无需 Python。
应在 Windows 本机打包。PyQt6 按 GPL v3 或商业许可提供，分发前请按所用许可履行义务；
本项目 MIT 许可不替代依赖许可。素材来源见仓库 THIRD_PARTY_NOTICES.md。

## 验证

```powershell
Windows/.venv/Scripts/python.exe -m unittest discover -s Windows/tests -v
Windows/.venv/Scripts/python.exe Windows/main.py --smoke-test
Windows/dist/NaiwaDeleter.exe --smoke-test
```

自动测试不回收用户文件，也不修改真实注册表。界面测试使用 Qt 离屏模式。
真实双屏混合缩放、资源管理器右键入口与回收站恢复可按以下步骤手动验收：

1. 新建一个测试文件及一个测试文件夹，分别用拖放和右键入口启动。
2. 确认奶蛙自动走到真实目标项旁边，核对完整路径；先取消，确认文件仍存在。
3. 再次启动并确认，检查动画结束和回收站中的目标，随后从回收站还原。
4. 验证托盘打开/退出及右键菜单移除。

只调用 Send2Trash，失败会显示错误，绝不回退为永久删除。拒绝根目录、系统目录、
用户主目录及受保护位置的祖先、网络路径、重解析点（含 OneDrive 占位文件）。
与所有基于路径的文件操作一样，确认期间请勿由其他程序替换目标。
