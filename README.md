# 快乐截图 (Screenshot Pinner)

截图 → 无边框置顶贴图，标注按需编辑，右键可提取文字（类似 Snipaste）。

## 使用流程

```
Ctrl+Alt+A 拖拽框选 → 松开鼠标 → 贴图立即悬浮
想标注: 右键贴图 →「编辑此贴图」→ 标注 →「完成」/ Enter → 贴图原地更新
想取字: 右键贴图 →「提取文字」→ 结果自动复制, 可直接粘贴
```

### 框选
- 拖拽画出选区（带实时尺寸标签），**松开鼠标立即截图悬浮**——无需任何确认
- `Esc` / 右键取消；框太小（<10px）自动忽略

### 编辑器（右键贴图 →「编辑此贴图」）
- 工具：**画笔**（涂鸦）/ **矩形** / **椭圆**（画圈）/ **箭头** / **文字**（点击位置直接输入）
- 5 色色板：红 / 橙 / 蓝 / 绿 / 黑；标注粗细 3px，文字 16px
- `Ctrl+Z` /「撤销」回退一步，「清空」移除全部标注
- `Enter` /「完成」应用，`Esc` 取消
- 工具条宽度运行时实测（`winfo_reqwidth`），窗口宽取 max(截图宽, 工具条宽)，窄截图下画布居中、工具条始终完整

### 贴图
- 左键拖动移动；滚轮缩放（10%~800%），**窗口随图片一起变大变小**，突破原截图区域，不是只在框内缩放
- 缩放以**鼠标位置为锚点**：鼠标下的那个点保持不动（Snipaste 手感）
- 右键菜单：编辑此贴图 / 提取文字 / 恢复原始大小(100%) / 保存 PNG / 复制到剪贴板 / 关闭
- 双击或 `Esc` 关闭；支持多张贴图并存

### 提取文字（OCR）
右键贴图 →「提取文字」，结果窗口会**自动全选并写入剪贴板**，可以直接 Ctrl+V 粘贴；识别有误可在窗口里直接改。

- **零额外体积**：使用 Windows 自带的 OCR 引擎（`Windows.Media.Ocr`），不下载模型、不联网、不需要密钥
- **速度**：本地实测约 150~300ms
- **预处理**：小图自动放大 2~3 倍；Windows OCR 会把中文逐字加空格，这里统一清理
- **准确率**：中文约 90~95%。小字号（13px 以下）、粗体标题、数字与字母混排容易出错，建议识别后扫一眼
- **依赖系统语言包**：中文系统的 Win10/11 通常自带；若提示缺少识别包，按窗口里的引导安装即可
  （设置 → 时间和语言 → 语言和区域 → 中文(简体) → 语言选项 → 可选功能 → 光学字符识别）

> 为什么不用 PaddleOCR/RapidOCR：onnxruntime + opencv + numpy 打进来会让 exe 从 31MB 涨到 200MB，
> 且 onefile 每次启动都要解压 200MB，启动慢 5 秒以上。系统引擎几乎不增加体积。
> 引擎层是接口化的（`ocr_engine.py`），想要更高精度可以再接入独立引擎，UI 不用改。

## 快速开始

双击 `dist\快乐截图.exe`（无需 Python）。托盘蓝色相机图标：左键截图，右键菜单（截图/设置/开机自启/退出）。首次运行自动注册开机自启。

## 发给别人用：两个版本

| 版本 | 文件 | 适用场景 |
|---|---|---|
| 单文件版 | `快乐截图.exe`（29.6MB） | 自己用最方便；但每次启动要把自己解压到 `%TEMP%`，**部分杀毒软件会拦这一步** |
| 免解压版 | `快乐截图-免解压版.zip`（29.7MB） | 解压后直接运行 `快乐截图\快乐截图.exe`，不写临时目录，**对方电脑打不开时优先给这个** |

对方电脑打不开时，按顺序排查：

1. 换**免解压版**再试（最常见的原因就是 onefile 自解压被拦）
2. 让对方运行 `快乐截图.exe --diag`，会生成 `%APPDATA%\ScreenshotFloat\diag.txt` 并自动打开，
   里面有系统版本、OCR 语言包、依赖检查、识别自测结果，把这个文件发回来即可定位
3. 系统要求：**Windows 10 1809 及以上、64 位**（Python 3.12 不支持 Win7/8）

程序启动失败时会直接弹窗显示异常堆栈（不再静默写日志），截图发回即可。

## 设置窗口

托盘右键 →「设置...」：

- **截图快捷键 / 退出快捷键**：点击「修改」后**直接按下想要的组合键**即可录入（Esc 取消），自动检测与另一个快捷键的冲突
- **开机自启**：勾选框开关
- 配置保存在 `%APPDATA%\ScreenshotFloat\config.json`，每次启动自动与注册表同步

## 从源码运行 / 开发

```
py -3.12 screenshot_float.py        # 需要 pillow keyboard pystray winrt-*
```

> 系统默认 `python`(3.13) 缺 tkinter，必须用 `py -3.12`。
> OCR 依赖（可选，缺了只是「提取文字」不可用）：
> `py -3.12 -m pip install winrt-runtime winrt-Windows.Media.Ocr winrt-Windows.Graphics.Imaging winrt-Windows.Storage.Streams winrt-Windows.Globalization`

## 重新打包 exe

```
py -3.12 -m PyInstaller --noconsole --onefile --icon icon.ico --name 快乐截图 ^
  --hidden-import winrt.windows.media.ocr ^
  --hidden-import winrt.windows.graphics.imaging ^
  --hidden-import winrt.windows.storage.streams ^
  --hidden-import winrt.windows.globalization ^
  --hidden-import winrt.windows.foundation ^
  --hidden-import winrt.windows.storage ^
  --hidden-import winrt.runtime ^
  screenshot_float.py
```

产物：`dist\快乐截图.exe`（单文件、无控制台、带图标，约 31MB）。

> `winrt` 是延迟导入的，PyInstaller 静态分析看不到，必须用上面的 `--hidden-import` 显式声明，
> 否则打出来的 exe 一切正常、只有「提取文字」报组件缺失。
> 打包前需先退出正在运行的 `快乐截图.exe`，否则文件被占用无法覆盖。

## 技术实现

- **Python 3.12 + tkinter + Pillow + pystray + keyboard + winrt**，主程序约 1540 行 + OCR 引擎 180 行
- 悬浮窗 `overrideredirect(True) + topmost`，彻底无窗口装饰
- `SetProcessDpiAwareness(2)` 保证高 DPI 屏幕截取 1:1 像素
- 全局热键使用 **Windows 原生 RegisterHotKey API**（独立线程消息循环），注册失败即提示快捷键被占用，不受其他软件的键盘钩子干扰
- OCR 走 **WinRT `Windows.Media.Ocr`**：PIL 图像 → BGRA → `SoftwareBitmap` → 异步识别；
  识别在后台线程跑，结果通过 `queue` + `after` 轮询回主线程，避免 tkinter 跨线程崩溃
- 单实例：命名互斥体（`use_last_error=True` 修正 ctypes 错误码读取）；`--selftest` 用独立互斥体名，可与正式实例并存
- 开机自启：`winreg` 写 `HKCU\...\CurrentVersion\Run`，托盘/设置/启动三处状态一致
- 崩溃日志：`%APPDATA%\ScreenshotFloat\error.log`

## 已知限制

- 框选遮罩只覆盖主显示器（多显示器支持待做）
- 「复制到剪贴板」依赖 pywin32（exe 内已包含；源码运行需 `py -3.12 -m pip install pywin32`）
- 快捷键被其他软件占用时无法自动检测冲突（Windows API 不提供查询）
- **OCR 中文准确率约 90~95%**，小字号与中英混排易错；追求更高精度需要额外引擎（见上）
- OCR 依赖系统中文识别包；语言包缺失时功能不可用（窗口内会给出安装引导）
- 框选中途按 `Esc` 或右键可取消截图（v2.1 修复：取消后不再卡死后续截图）
