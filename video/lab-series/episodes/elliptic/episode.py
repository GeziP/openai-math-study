#!/usr/bin/env python3
"""Preproduction renderer for the elliptic-curve episode.

The shared factory and template are absent in this branch, so the drawing
primitives are local to this episode. Importing the module only builds metadata.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 84.0
SEED = 82
A, B = -1, 0
BG = (9, 14, 34)
PANEL = (15, 23, 52)
GRID = (28, 40, 76)
INK = (244, 247, 255)
MUTED = (153, 170, 204)
BLUE = (94, 154, 255)
ORANGE = (255, 160, 86)
GOLD = (255, 211, 108)
GREEN = (77, 224, 174)
CORAL = (255, 111, 132)
VIEW = (-1.8, 2.8, -3.3, 3.3)
PLOT = (100, 130, 1190, 865)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")


@lru_cache(maxsize=None)
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), size)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def text(draw: ImageDraw.ImageDraw, xy, value: str, size: int = 34, fill=INK, bold: bool = False, anchor: str = "la") -> None:
    draw.text(xy, value, font=font(size, bold), fill=fill, anchor=anchor)


def background(section: str) -> Image.Image:
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID)
    text(draw, (70, 34), "数学小白导览", 28, MUTED)
    text(draw, (W - 70, 34), section, 28, MUTED, anchor="ra")
    return image


def subtitle(image: Image.Image, value: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(5, 8, 23))
    draw.line((70, 930, W - 70, 930), fill=(47, 62, 100), width=3)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=GREEN, width=5)
    text(draw, (W // 2, 1005), value, 42, INK, anchor="mm")


def curve_value(x: float) -> float:
    return x * x * x + A * x + B


def screen(point) -> tuple[float, float]:
    x, y = point
    xmin, xmax, ymin, ymax = VIEW
    left, top, right, bottom = PLOT
    return left + (x - xmin) / (xmax - xmin) * (right - left), bottom - (y - ymin) / (ymax - ymin) * (bottom - top)


def draw_axes(image: Image.Image) -> None:
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = PLOT
    draw.rectangle((left, top, right, bottom), outline=(58, 76, 120), width=2)
    zero = screen((0, 0))
    draw.line((left, zero[1], right, zero[1]), fill=(64, 80, 120), width=2)
    draw.line((zero[0], top, zero[0], bottom), fill=(64, 80, 120), width=2)
    for x in range(-1, 3):
        px, _ = screen((x, 0))
        draw.line((px, zero[1] - 6, px, zero[1] + 6), fill=MUTED, width=2)
        text(draw, (px, zero[1] + 16), str(x), 22, MUTED, anchor="ma")


@lru_cache(maxsize=1)
def curve_segments() -> tuple[tuple[tuple[float, float], ...], ...]:
    segments = []
    current = []
    for index in range(1201):
        x = VIEW[0] + (VIEW[1] - VIEW[0]) * index / 1200
        value = curve_value(x)
        if value >= 0:
            current.append((x, math.sqrt(value)))
        elif current:
            segments.append(tuple(current))
            current = []
    if current:
        segments.append(tuple(current))
    return tuple(segments)


def draw_curve(image: Image.Image, reveal: float = 1.0) -> None:
    draw = ImageDraw.Draw(image)
    total = sum(len(segment) for segment in curve_segments())
    remaining = int(total * clamp(reveal))
    for segment in curve_segments():
        count = min(len(segment), remaining)
        if count >= 2:
            upper = [screen(point) for point in segment[:count]]
            lower = [screen((x, -y)) for x, y in segment[:count]]
            draw.line(upper, fill=INK, width=5, joint="curve")
            draw.line(lower, fill=INK, width=5, joint="curve")
        remaining -= count
        if remaining <= 0:
            break


def point(draw: ImageDraw.ImageDraw, xy, label: str, color, radius=12) -> None:
    px, py = screen(xy)
    draw.ellipse((px - radius - 5, py - radius - 5, px + radius + 5, py + radius + 5), fill=BG, outline=color, width=4)
    draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=color)
    text(draw, (px + 18, py - 18), label, 30, color, True)


def line_through(draw: ImageDraw.ImageDraw, first, second, color, width=5, reveal=1.0) -> None:
    start = screen(first)
    end = screen(second)
    end = (start[0] + (end[0] - start[0]) * clamp(reveal), start[1] + (end[1] - start[1]) * clamp(reveal))
    draw.line((start, end), fill=color, width=width)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("椭圆曲线上的弦切法加法")
    draw = ImageDraw.Draw(image)
    draw_axes(image)
    draw_curve(image, ease(local / 3.0))
    point(draw, (0, 0), "P", BLUE)
    point(draw, (2, math.sqrt(6)), "Q", ORANGE)
    text(draw, (1240, 180), "y² = x³ − x", 62, INK, True)
    text(draw, (1240, 300), "曲线上的点", 40, MUTED)
    text(draw, (1240, 370), "也能做加法", 48, GREEN, True)
    text(draw, (1240, 535), "关键不是坐标相加", 32, MUTED)
    text(draw, (1240, 590), "而是几何规则", 32, GOLD)
    return image


def scene_chord(local: float, duration: float) -> Image.Image:
    image = background("割线")
    draw = ImageDraw.Draw(image)
    draw_axes(image)
    draw_curve(image)
    p = (0.0, 0.0)
    q = (2.0, math.sqrt(6))
    point(draw, p, "P", BLUE)
    point(draw, q, "Q", ORANGE)
    line_through(draw, (-0.8, -0.4 * math.sqrt(6)), (2.8, 1.4 * math.sqrt(6)), GOLD, 5, ease(local / 4.0))
    text(draw, (1240, 170), "过 P、Q 画直线", 46, INK, True)
    text(draw, (1240, 270), "λ = (y2 − y1)/(x2 − x1)", 34, GOLD)
    text(draw, (1240, 380), "直线与曲线", 34, MUTED)
    text(draw, (1240, 435), "一共有三个交点", 38, INK, True)
    text(draw, (1240, 570), "还要找第三点 R", 34, CORAL)
    return image


def scene_reflect(local: float, duration: float) -> Image.Image:
    image = background("第三交点与反射")
    draw = ImageDraw.Draw(image)
    draw_axes(image)
    draw_curve(image)
    p = (0.0, 0.0)
    q = (2.0, math.sqrt(6))
    r = (-0.5, -math.sqrt(6) / 4)
    s = (-0.5, math.sqrt(6) / 4)
    point(draw, p, "P", BLUE)
    point(draw, q, "Q", ORANGE)
    line_through(draw, (-0.8, -0.4 * math.sqrt(6)), (2.8, 1.4 * math.sqrt(6)), GOLD, 4)
    if local < 5.0:
        point(draw, r, "R", CORAL)
    else:
        point(draw, s, "P+Q", GREEN, 15)
        rx, ry = screen(r)
        sx, sy = screen(s)
        for y in range(int(ry), int(sy), 18):
            draw.line((rx - 18, y, rx + 18, y + 8), fill=GREEN, width=3)
    text(draw, (1240, 165), "第三交点 R", 44, CORAL, True)
    text(draw, (1240, 245), "关于 x 轴反射", 38, GREEN, True)
    text(draw, (1240, 370), "P+Q = (−1/2, √6/4)", 34, INK)
    text(draw, (1240, 450), "R = (−1/2, −√6/4)", 32, MUTED)
    text(draw, (1240, 590), "结果不是 R 本身", 34, GOLD)
    return image


def scene_tangent(local: float, duration: float) -> Image.Image:
    image = background("切线倍点")
    draw = ImageDraw.Draw(image)
    draw_axes(image)
    draw_curve(image)
    p = (-1.0, 0.0)
    r = (2.0, 0.0)
    point(draw, p, "P = Q", BLUE, 14)
    line_through(draw, (-1.4, 0), (2.4, 0), GOLD, 6, ease(local / 3.5))
    if local > 3.0:
        point(draw, r, "2P", GREEN, 14)
    text(draw, (1240, 165), "P = Q", 50, INK, True)
    text(draw, (1240, 245), "割线变成切线", 38, GOLD, True)
    text(draw, (1240, 365), "在 (−1, 0) 处", 34, MUTED)
    text(draw, (1240, 420), "切线是 y = 0", 34, INK)
    text(draw, (1240, 535), "2P = (2, 0)", 46, GREEN, True)
    return image


def scene_inverse(local: float, duration: float) -> Image.Image:
    image = background("逆元与无穷远点")
    draw = ImageDraw.Draw(image)
    draw_axes(image)
    draw_curve(image)
    point(draw, (1, 0), "P", BLUE)
    point(draw, (-1, 0), "−P", ORANGE)
    x0 = screen((0, 0))[0]
    draw.line((x0, PLOT[1], x0, PLOT[3]), fill=CORAL, width=6)
    text(draw, (x0 + 18, PLOT[1] + 20), "O", 52, GREEN, True)
    text(draw, (1240, 165), "关于 x 轴对称", 40, INK, True)
    text(draw, (1240, 260), "连线是竖直线", 34, MUTED)
    text(draw, (1240, 390), "P + (−P) = O", 46, GREEN, True)
    text(draw, (1240, 480), "O：无穷远点", 36, GOLD)
    text(draw, (1240, 540), "加法的零", 36, GOLD)
    text(draw, (1240, 665), "仿射图中不显示 O", 28, MUTED)
    return image


def scene_group(local: float, duration: float) -> Image.Image:
    image = background("点构成群")
    draw = ImageDraw.Draw(image)
    text(draw, (130, 155), "一套真正的加法", 58, INK, True)
    cards = [
        ("交换律", "P + Q = Q + P", BLUE),
        ("结合律", "(P + Q) + R = P + (Q + R)", GREEN),
        ("单位元", "P + O = P", GOLD),
    ]
    for index, (title, formula, color) in enumerate(cards):
        x = 130 + index * 560
        y = 330
        draw.rounded_rectangle((x, y, x + 500, y + 260), radius=12, fill=PANEL, outline=color, width=4)
        text(draw, (x + 40, y + 55), title, 40, color, True)
        text(draw, (x + 40, y + 150), formula, 29, INK)
    text(draw, (130, 720), "几何操作，满足代数公理", 42, INK, True)
    text(draw, (130, 800), "这里展示规则，不逐项证明群定理", 30, MUTED)
    return image


@lru_cache(maxsize=1)
def finite_point_counts() -> tuple[tuple[int, int, float], ...]:
    values = []
    for p in range(5, 200):
        if any(p % d == 0 for d in range(2, int(math.sqrt(p)) + 1)):
            continue
        squares = {x * x % p for x in range(p)}
        count = 1
        for x in range(p):
            value = (x * x * x - x) % p
            count += 1 if value == 0 else 2 if value in squares else 0
        values.append((p, count, math.log(count / p)))
    return tuple(values)


def scene_count(local: float, duration: float) -> Image.Image:
    image = background("有限数点实验")
    draw = ImageDraw.Draw(image)
    values = finite_point_counts()
    visible = max(2, int(len(values) * ease(local / 7.0)))
    selected = values[:visible]
    box = (130, 230, 1120, 780)
    left, top, right, bottom = box
    xs = [math.log(math.log(p)) for p, _, _ in selected]
    ys = []
    total = 0.0
    for _, _, value in selected:
        total += value
        ys.append(total)
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    pad = max(0.1, (ymax - ymin) * 0.12)
    ymin -= pad
    ymax += pad
    for index in range(5):
        y = top + (bottom - top) * index / 4
        draw.line((left, y, right, y), fill=GRID, width=2)
    curve = []
    for x, y in zip(xs, ys):
        curve.append((left + (x - xmin) / (xmax - xmin) * (right - left), bottom - (y - ymin) / (ymax - ymin) * (bottom - top)))
    draw.line(curve, fill=GREEN, width=5)
    text(draw, (1160, 160), "模 p 数点", 48, INK, True)
    text(draw, (1160, 255), "N5 = 8", 36, GOLD)
    text(draw, (1160, 315), "N7 = 8", 36, GOLD)
    text(draw, (1160, 430), "Σ ln(Np / p)", 36, GREEN, True)
    text(draw, (1160, 520), "横轴：ln ln p", 30, MUTED)
    text(draw, (1160, 650), "波动不是证明", 34, CORAL, True)
    text(draw, (1160, 710), "5 ≤ p ≤ 199", 28, MUTED)
    text(draw, (130, 170), "有限计数与对数乘积", 36, INK, True)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("亲手做一次加法")
    draw = ImageDraw.Draw(image)
    draw_axes(image)
    draw_curve(image)
    point(draw, (0, 0), "P", BLUE)
    point(draw, (2, math.sqrt(6)), "Q", ORANGE)
    point(draw, (-0.5, math.sqrt(6) / 4), "P+Q", GREEN)
    text(draw, (1240, 190), "拖动两个点", 52, INK, True)
    text(draw, (1240, 275), "做一次几何加法", 40, GREEN, True)
    text(draw, (1240, 500), "数学小白导览", 34, MUTED)
    text(draw, (1240, 565), "互动实验：椭圆曲线上的", 28, INK)
    text(draw, (1240, 610), "弦切法加法", 28, INK)
    return image


SCENES = (
    (0.0, 9.0, "几何规则，变成群运算", scene_hook),
    (9.0, 21.0, "一条割线，连接两个点", scene_chord),
    (21.0, 32.0, "第三交点 → 关于 x 轴反射", scene_reflect),
    (32.0, 43.0, "P = Q 时，割线变切线", scene_tangent),
    (43.0, 53.0, "P + (−P) = O", scene_inverse),
    (53.0, 64.0, "交换律、结合律、单位元", scene_group),
    (64.0, 77.0, "数点实验 ≠ BSD 证明", scene_count),
    (77.0, 84.0, "数学小白导览 · 椭圆曲线上的弦切法加法", scene_outro),
)


def scene_index(time_seconds: float) -> int:
    for index, (_, end, _, _) in enumerate(SCENES):
        if time_seconds < end:
            return index
    return len(SCENES) - 1


def render_frame(t: float) -> Image.Image:
    t = clamp(t, 0.0, DURATION - 1.0 / 30.0)
    index = scene_index(t)
    start, end, caption, scene = SCENES[index]
    image = scene(t - start, end - start)
    subtitle(image, caption, t / DURATION)
    return image


def _metadata() -> dict:
    lines = json.loads((Path(__file__).parent / "voice" / "lines.json").read_text(encoding="utf-8"))
    scenes = [
        {"start": start, "end": end, "subtitle": caption, "narration": narration}
        for (start, end, caption, _), narration in zip(SCENES, lines, strict=True)
    ]
    return {
        "id": "elliptic",
        "title": "曲线上的点，也能做加法？",
        "duration": DURATION,
        "scenes": scenes,
        "render": render_frame,
        "seed": SEED,
    }


EPISODE = _metadata()
