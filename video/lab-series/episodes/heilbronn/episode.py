#!/usr/bin/env python3
"""Preproduction renderer for the Heilbronn-triangle episode.

All geometry is local to this episode because the shared factory is absent.
Importing the module creates metadata only and writes no artifacts.
"""
from __future__ import annotations

import itertools
import json
import math
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 80.0
SEED = 7
BG = (10, 15, 31)
PANEL = (16, 24, 48)
GRID = (28, 40, 73)
INK = (245, 247, 255)
MUTED = (153, 169, 200)
BLUE = (99, 151, 255)
CYAN = (73, 220, 217)
GOLD = (255, 209, 103)
CORAL = (255, 111, 131)
GREEN = (79, 223, 169)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
KNOWN = {3: 0.5, 4: 0.5, 5: math.sqrt(3) / 9, 6: 1 / 8, 7: 0.083859, 8: (math.sqrt(13) - 1) / 36, 9: (9 * math.sqrt(65) - 55) / 320, 10: 0.0465, 11: 0.0370, 12: 0.0326}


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
    draw.rectangle((0, 930, W, H), fill=(5, 8, 22))
    draw.line((70, 930, W - 70, 930), fill=(47, 62, 100), width=3)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=GOLD, width=5)
    text(draw, (W // 2, 1005), value, 42, INK, anchor="mm")


def area(first, second, third) -> float:
    return abs((second[0] - first[0]) * (third[1] - first[1]) - (second[1] - first[1]) * (third[0] - first[0])) / 2


def minimum_triangle(points):
    best = (math.inf, None)
    for indices in itertools.combinations(range(len(points)), 3):
        value = area(*(points[index] for index in indices))
        if value < best[0]:
            best = (value, indices)
    return best


@lru_cache(maxsize=1)
def random_six() -> tuple[tuple[float, float], ...]:
    rng = random.Random(SEED)
    return tuple((rng.random(), rng.random()) for _ in range(6))


def screen(point, box=(150, 170, 930, 850)):
    left, top, right, bottom = box
    return left + point[0] * (right - left), bottom - point[1] * (bottom - top)


def draw_square(image: Image.Image, points, highlight=None, box=(150, 170, 930, 850), labels: bool = False) -> None:
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    draw.rectangle((left, top, right, bottom), outline=(83, 102, 150), width=3)
    for index in range(1, 10):
        x = left + (right - left) * index / 10
        y = top + (bottom - top) * index / 10
        draw.line((x, top, x, bottom), fill=GRID, width=1)
        draw.line((left, y, right, y), fill=GRID, width=1)
    if highlight:
        polygon = [screen(points[index], box) for index in highlight]
        draw.polygon(polygon, fill=(105, 86, 39), outline=GOLD)
        draw.line(polygon + [polygon[0]], fill=GOLD, width=6, joint="curve")
    for index, point in enumerate(points):
        x, y = screen(point, box)
        color = GOLD if highlight and index in highlight else CYAN
        draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill=color, outline=BG, width=3)
        if labels:
            text(draw, (x + 16, y - 16), str(index + 1), 24, INK)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("海尔布朗三角形")
    points = random_six()
    value, triangle = minimum_triangle(points)
    draw_square(image, points, triangle)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 165), "六个点", 60, INK, True)
    text(draw, (1080, 260), "二十个三角形", 44, GOLD, True)
    text(draw, (1080, 420), "最小面积", 34, MUTED)
    text(draw, (1080, 485), f"{value:.5f}", 62, GOLD, True)
    text(draw, (1080, 640), "怎样把它撑大？", 38, CYAN, True)
    return image


def scene_scan(local: float, duration: float) -> Image.Image:
    image = background("逐个检查")
    points = random_six()
    triangles = list(itertools.combinations(range(6), 3))
    index = min(len(triangles) - 1, int(local / 4.5))
    triangle = triangles[index]
    current = area(*(points[item] for item in triangle))
    minimum, best = minimum_triangle(points)
    draw_square(image, points, triangle)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 150), "扫描三角形", 44, INK, True)
    text(draw, (1080, 245), f"{index + 1} / 20", 56, GOLD, True)
    text(draw, (1080, 360), f"当前面积 {current:.5f}", 32, MUTED)
    text(draw, (1080, 450), f"最终最小 {minimum:.5f}", 32, GREEN, True)
    text(draw, (1080, 585), "黄色：当前检查", 30, GOLD)
    text(draw, (1080, 645), "最薄弱的决定成绩", 30, INK)
    text(draw, (1080, 755), "固定种子 7", 26, MUTED)
    return image


def scene_maxmin(local: float, duration: float) -> Image.Image:
    image = background("最大的最小值")
    initial = random_six()
    spread = ((0.06, 0.08), (0.94, 0.08), (0.50, 0.06), (0.08, 0.92), (0.94, 0.90), (0.52, 0.95))
    amount = ease(local / 9.0)
    points = tuple((a[0] + (b[0] - a[0]) * amount, a[1] + (b[1] - a[1]) * amount) for a, b in zip(initial, spread))
    value, triangle = minimum_triangle(points)
    draw_square(image, points, triangle)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 150), "先取最小", 46, GOLD, True)
    text(draw, (1080, 225), "再取最大", 46, CYAN, True)
    text(draw, (1080, 380), "Δ(n) = max min", 44, INK, True)
    text(draw, (1080, 500), f"当前最小面积 {value:.5f}", 30, MUTED)
    text(draw, (1080, 640), "动画在改摆法", 32, INK)
    text(draw, (1080, 695), "不在证明最优", 32, CORAL, True)
    return image


def scene_records(local: float, duration: float) -> Image.Image:
    image = background("已知记录")
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = 130, 190, 1220, 790
    for index in range(5):
        y = top + (bottom - top) * index / 4
        draw.line((left, y, right, y), fill=GRID, width=2)
        text(draw, (left - 22, y), str(8 - index * 2), 24, MUTED, anchor="rm")
    points = []
    for n in range(3, 13):
        x = left + (n - 3) / 9 * (right - left)
        y = bottom - KNOWN[n] * n * n / 8 * (bottom - top)
        points.append((x, y))
    visible = max(2, int(len(points) * ease(local / 5.0)))
    draw.line(points[:visible], fill=BLUE, width=6)
    for x, y in points[:visible]:
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=CYAN)
    x6, y6 = points[3]
    draw.ellipse((x6 - 20, y6 - 20, x6 + 20, y6 + 20), outline=GOLD, width=5)
    text(draw, (x6 + 28, y6 - 40), "n=6：4.5", 34, GOLD, True)
    text(draw, (130, 125), "Δ(n) · n²", 42, INK, True)
    text(draw, (1320, 180), "Δ(6) = 1/8", 46, GOLD, True)
    text(draw, (1320, 290), "乘上 36", 34, MUTED)
    text(draw, (1320, 355), "得到 4.5", 40, INK)
    text(draw, (1320, 510), "n≤9：已证最优", 30, GREEN)
    text(draw, (1320, 565), "n=10～12：最好记录", 30, MUTED)
    text(draw, (1320, 690), "小 n 的平坦", 30, INK)
    text(draw, (1320, 745), "不说明大 n", 30, CORAL, True)
    return image


@lru_cache(maxsize=1)
def prime_seven() -> tuple[tuple[float, float], ...]:
    p = 7
    return tuple(((index + 0.5) / p, ((index * index % p) + 0.5) / p) for index in range(p))


def scene_prime(local: float, duration: float) -> Image.Image:
    image = background("Erdős 素数构造")
    points = prime_seven()
    value, triangle = minimum_triangle(points)
    draw_square(image, points, triangle)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 150), "p = 7", 54, GOLD, True)
    text(draw, (1080, 240), "(i, i² mod 7)", 40, INK)
    text(draw, (1080, 370), "任意三点不共线", 34, CYAN, True)
    text(draw, (1080, 475), "最小面积 = 1/98", 36, GOLD, True)
    text(draw, (1080, 565), "保证 ≥ 1/(2p²)", 32, MUTED)
    text(draw, (1080, 690), "构造值，不是最优值", 30, CORAL, True)
    return image


def scene_asymptotic(local: float, duration: float) -> Image.Image:
    image = background("渐近边界")
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = 130, 190, 1220, 790
    for index in range(5):
        y = top + (bottom - top) * index / 4
        draw.line((left, y, right, y), fill=GRID, width=2)
    ns = list(range(3, 121))
    prime_curve = [(left + (n - 3) / 117 * (right - left), bottom - 0.5 / 5.5 * (bottom - top)) for n in ns]
    slow_curve = [(left + (n - 3) / 117 * (right - left), bottom - (0.5 + 0.9 * math.log(n / 3)) / 5.5 * (bottom - top)) for n in ns]
    small_curve = [(left + (n - 3) / 117 * (right - left), bottom - (4.5 if n <= 12 else 4.2) / 5.5 * (bottom - top)) for n in ns]
    draw.line(small_curve, fill=BLUE, width=5)
    draw.line(prime_curve, fill=GOLD, width=5)
    visible = max(2, int(len(slow_curve) * ease(local / 7.0)))
    draw.line(slow_curve[:visible], fill=GREEN, width=6)
    text(draw, (130, 125), "n² · 下界（示意）", 40, INK, True)
    text(draw, (130, 840), "n（线性刻度，曲线为示意）", 27, MUTED)
    text(draw, (1320, 190), "蓝：小 n 记录", 30, BLUE)
    text(draw, (1320, 255), "黄：素数构造", 30, GOLD)
    text(draw, (1320, 320), "绿：慢增长提示", 30, GREEN)
    text(draw, (1320, 470), "对数因子", 36, GREEN, True)
    text(draw, (1320, 535), "增长非常慢", 32, INK)
    text(draw, (1320, 690), "示意曲线", 30, MUTED)
    text(draw, (1320, 745), "不是证明", 30, CORAL, True)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("拖动这些点")
    points = random_six()
    value, triangle = minimum_triangle(points)
    draw_square(image, points, triangle)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 165), "拖一拖这些点", 46, INK, True)
    text(draw, (1080, 250), "和记录比一比", 40, GOLD, True)
    text(draw, (1080, 465), "数学小白导览", 34, MUTED)
    text(draw, (1080, 530), "互动实验：", 30, INK)
    text(draw, (1080, 585), "海尔布朗三角形", 30, CYAN)
    return image


SCENES = (
    (0.0, 10.0, "六点，二十个三角形", scene_hook),
    (10.0, 21.0, "逐个检查 C(6,3)=20 个三角形", scene_scan),
    (21.0, 33.0, "max（min 三角形面积）", scene_maxmin),
    (33.0, 44.0, "Δ(6)=1/8；Δ(n)·n² ≈ 4～5", scene_records),
    (44.0, 56.0, "模素数抛物线：保证不共线", scene_prime),
    (56.0, 72.0, "下界构造 ≠ 最优性证明", scene_asymptotic),
    (72.0, 80.0, "数学小白导览 · 海尔布朗三角形", scene_outro),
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
        "id": "heilbronn",
        "title": "点越多，最小的三角形越小？",
        "duration": DURATION,
        "scenes": scenes,
        "render": render_frame,
        "seed": SEED,
    }


EPISODE = _metadata()
