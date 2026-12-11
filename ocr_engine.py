# -*- coding: utf-8 -*-
"""文字提取引擎 —— 基于 Windows 系统自带 OCR (Windows.Media.Ocr)。

为什么用系统引擎而不是打包 PaddleOCR/RapidOCR：
  · 体积: winrt 绑定仅 1.3MB，识别模型由系统提供，exe 体积基本不变；
    而 onnxruntime + cv2 + numpy 打包进来会让 exe 从 30MB 涨到 200MB。
  · 速度: 本地实测同一张图 300ms 出结果，RapidOCR 需 2~3 秒。
  · 离线: 纯本地推理，不联网、不需要任何密钥。

代价与对策：
  · 中文准确率约 90~95%，低于 PaddleOCR。逐字加空格、小字号易错，
    这里用「小图放大 2~3 倍 + 清理 CJK 之间的空格」把可用度拉上来。
  · 依赖系统装了 OCR 语言包。没有时抛出 OcrUnavailable，
    message 已是可直接展示给用户的中文引导，不需要再翻译。

对外接口（新增引擎只要实现同样四个）：
    available()               -> bool
    languages()               -> list[str]
    recognize(img, lang=None) -> list[str]     每个元素是一行文本
    OcrUnavailable
"""

import asyncio
import re
import threading

from PIL import Image

# 中日韩文字 + 全角标点区间，用于判断"中文空格"该不该删
CJK = "\u3000-\u303f\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uff00-\uffef"
# 这些标点前面不该留空格
_TAIL_PUNCT = "，。！？、；：）】」』”’%"
# 这些标点后面不该留空格
_HEAD_PUNCT = "（【「『“‘"

# Windows OCR 单边像素上限较宽松，但放大后要留余量
_UPSCALE_TARGET = 900      # 短边不足该值时放大
_MAX_UPSCALE = 3           # 最多放大 3 倍，再大反而变糊

NO_PACK_MSG = (
    "这台电脑没有安装中文 OCR 识别包，无法提取文字。\n\n"
    "安装方法（只需一次）：\n"
    "  设置 → 时间和语言 → 语言和区域 → 中文(简体) → 语言选项\n"
    "  → 可选功能 → 找到「光学字符识别」→ 安装\n\n"
    "安装后无需重启本程序，直接再试一次即可。"
)

_MODS = {}
_LOADED = False
_LOCK = threading.Lock()
_TLS = threading.local()


class OcrUnavailable(RuntimeError):
    """OCR 引擎不可用；message 可直接显示给用户。"""


def _load():
    """懒加载 winrt 模块，避免程序启动时就去碰 WinRT。"""
    global _LOADED
    if _LOADED:
        return _MODS
    with _LOCK:
        if _LOADED:
            return _MODS
        try:
            from winrt.windows.media.ocr import OcrEngine
            from winrt.windows.graphics.imaging import (
                SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode)
            from winrt.windows.storage.streams import DataWriter
            from winrt.windows.globalization import Language
        except Exception as exc:                      # noqa: BLE001
            raise OcrUnavailable(
                "系统 OCR 组件缺失（winrt 未安装），请重新下载完整版本。\n"
                f"错误详情：{exc}") from exc
        _MODS.update(engine=OcrEngine, sb=SoftwareBitmap, fmt=BitmapPixelFormat,
                     alpha=BitmapAlphaMode, writer=DataWriter, lang=Language)
        _LOADED = True
    return _MODS


def _init_apartment():
    """WinRT 要求线程初始化 COM 单元；同一线程重复调用会报错，直接忽略。"""
    if getattr(_TLS, "ready", False):
        return
    try:
        from winrt.runtime import init_apartment
        init_apartment()
    except Exception:                                  # noqa: BLE001
        pass
    _TLS.ready = True


def available() -> bool:
    try:
        return bool(languages())
    except OcrUnavailable:
        return False


def languages():
    """返回系统已安装的 OCR 语言标签，如 ['zh-Hans-CN']。"""
    m = _load()
    return [lng.language_tag for lng in m["engine"].available_recognizer_languages]


def _pick_language(tags):
    """优先简体中文，其次繁体，再其次任意中文，最后取第一个。"""
    for tag in tags:
        if tag.lower().startswith(("zh-hans", "zh-cn")):
            return tag
    for tag in tags:
        if tag.lower().startswith("zh"):
            return tag
    return tags[0]


def tidy(text: str) -> str:
    """清理 Windows OCR 的产物：中文被逐字加空格、标点前后多空格。"""
    t = text.replace("\u00a0", " ").replace("\u200b", "")
    t = re.sub(rf"(?<=[{CJK}]) +(?=[{CJK}])", "", t)          # 中 文 -> 中文
    t = re.sub(rf"(?<=[{CJK}]) +(?=[0-9A-Za-z])", "", t)      # 中文 123 -> 中文123
    t = re.sub(rf"(?<=[0-9A-Za-z%]) +(?=[{CJK}])", "", t)     # 123 中文 -> 123中文
    t = re.sub(rf" +(?=[{_TAIL_PUNCT}])", "", t)              # 标点前
    t = re.sub(rf"(?<=[{_HEAD_PUNCT}]) +", "", t)             # 标点后
    t = re.sub(r"[ \t]{2,}", " ", t)                          # 折叠连续空格
    return t.strip()


def _prepare(img: Image.Image, max_dim: int) -> Image.Image:
    """小图放大：Windows OCR 对 12~15px 的小字识别很差。"""
    w, h = img.size
    k = 1
    while (k < _MAX_UPSCALE
           and min(w, h) * (k + 1) <= _UPSCALE_TARGET
           and max(w, h) * (k + 1) <= max_dim):
        k += 1
    if k > 1:
        img = img.resize((w * k, h * k), Image.LANCZOS)
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    return img


def _to_bitmap(img: Image.Image):
    m = _MODS
    w, h = img.size
    writer = m["writer"]()
    writer.write_bytes(img.tobytes("raw", "BGRA"))
    return m["sb"].create_copy_from_buffer(
        writer.detach_buffer(), m["fmt"].BGRA8, w, h, m["alpha"].PREMULTIPLIED)


async def _recognize_async(engine, bitmap):
    return await engine.recognize_async(bitmap)


def recognize(img: Image.Image, lang: str = None):
    """识别图像，返回按行切分的文本列表。可在任意线程调用。"""
    m = _load()
    tags = languages()
    if not tags:
        raise OcrUnavailable(NO_PACK_MSG)

    tag = lang or _pick_language(tags)
    try:
        engine = m["engine"].try_create_from_language(m["lang"](tag))
    except Exception:                                  # noqa: BLE001
        engine = None
    if engine is None:
        engine = m["engine"].try_create_from_user_profile_languages()
    if engine is None:
        raise OcrUnavailable(NO_PACK_MSG)

    _init_apartment()
    max_dim = getattr(engine, "max_image_dimension", 10000) or 10000
    bitmap = _to_bitmap(_prepare(img, max_dim))
    result = asyncio.run(_recognize_async(engine, bitmap))

    lines = [tidy(line.text) for line in result.lines]
    return [ln for ln in lines if ln]
