#!/usr/bin/env python3
"""Preproduction renderer for the Ramsey-game episode.

The renderer is self-contained until the shared factory lands. It performs
deterministic graph animation and imports without writing any output.
"""
from __future__ import annotations

import itertools
import json
import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 80.0
SEED = 33
BG = (10, 13, 31)
PANEL = (16, 23, 48)
GRID = (28, 38, 72)
INK = (245, 247, 255)
MUTED = (153, 168, 201)
RED = (255, 92, 112)
BLUE = (76, 145, 255)
GOLD = (255, 209, 103)
GREEN = (78, 223, 169)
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
    draw.rectangle((0, 930, W, H), fill=(5, 8, 22))
    draw.line((70, 930, W - 70, 930), fill=(47, 62, 100), width=3)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=GOLD, width=5)
    text(draw, (W // 2, 1005), value, 42, INK, anchor="mm")


def positions(n: int, center=(570, 475), radius=300):
    return [
        (center[0] + radius * math.cos(-math.pi / 2 + math.tau * index / n),
         center[1] + radius * math.sin(-math.pi / 2 + math.tau * index / n))
        for index in range(n)
    ]


def pentagon_color(first: int, second: int) -> int:
    distance = abs(first - second)
    return 0 if min(distance, 5 - distance) == 1 else 1


def proof_color(first: int, second: int, red_case: bool) -> int:
    if first > second:
        first, second = second, first
    if first == 0 and second in (1, 2, 3):
        return 0
    if red_case and (first, second) == (1, 2):
        return 0
    if not red_case and first in (1, 2, 3) and second in (1, 2, 3):
        return 1
    return 0 if first == 0 and second in (1, 2, 3) else 1


def draw_graph(image: Image.Image, n: int, color_fn, reveal: float = 1.0, highlight=None, center=(570, 475), radius=300, labels: bool = True) -> None:
    draw = ImageDraw.Draw(image)
    points = positions(n, center, radius)
    edges = list(itertools.combinations(range(n), 2))
    count = int(len(edges) * clamp(reveal))
    for index, (first, second) in enumerate(edges[:count]):
        color = RED if color_fn(first, second) == 0 else BLUE
        width = 4
        if highlight and tuple(sorted((first, second))) in highlight:
            width = 9
        draw.line((points[first], points[second]), fill=color, width=width)
    for index, (x, y) in enumerate(points):
        draw.ellipse((x - 26, y - 26, x + 26, y + 26), fill=PANEL, outline=INK, width=3)
        if labels:
            text(draw, (x, y), str(index + 1), 26, INK, True, "mm")


@lru_cache(maxsize=None)
def good_colorings(n: int) -> int:
    edges = list(itertools.combinations(range(n), 2))
    edge_id = {edge: index for index, edge in enumerate(edges)}
    triangles = list(itertools.combinations(range(n), 3))
    good = 0
    for mask in range(1 << len(edges)):
        valid = True
        for a, b, c in triangles:
            values = (
                (mask >> edge_id[(a, b)]) & 1,
                (mask >> edge_id[(a, c)]) & 1,
                (mask >> edge_id[(b, c)]) & 1,
            )
            if values[0] == values[1] == values[2]:
                valid = False
                break
        good += valid
    return good


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("拉姆齐游戏")
    hot = {(0, 1), (0, 2), (1, 2)}
    draw_graph(image, 6, lambda a, b: 0 if tuple(sorted((a, b))) in hot else (a + b) % 2, ease(local / 4.0), highlight=hot)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 160), "六个人", 60, INK, True)
    text(draw, (1080, 250), "必有同色三角形？", 46, GOLD, True)
    text(draw, (1080, 430), "互相认识：红", 34, RED)
    text(draw, (1080, 500), "互相陌生：蓝", 34, BLUE)
    text(draw, (1080, 660), "R(3,3) = ?", 52, GREEN, True)
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = background("完全图染色")
    draw_graph(image, 5, pentagon_color, ease(local / 5.0))
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 160), "顶点：人", 42, INK, True)
    text(draw, (1080, 240), "边：两人关系", 38, MUTED)
    draw.line((1080, 370, 1220, 370), fill=RED, width=8)
    text(draw, (1260, 370), "认识", 34, RED, anchor="lm")
    draw.line((1080, 455, 1220, 455), fill=BLUE, width=8)
    text(draw, (1260, 455), "陌生", 34, BLUE, anchor="lm")
    text(draw, (1080, 610), "目标：", 34, MUTED)
    text(draw, (1080, 675), "同色 K_3", 54, GOLD, True)
    return image


def scene_five(local: float, duration: float) -> Image.Image:
    image = background("五人的逃逸染色")
    draw_graph(image, 5, pentagon_color, 1.0)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 155), "红五边形", 44, RED, True)
    text(draw, (1080, 235), "+ 蓝五角星", 44, BLUE, True)
    text(draw, (1080, 400), "每个三角形", 34, MUTED)
    text(draw, (1080, 465), "都混有两种颜色", 34, INK)
    text(draw, (1080, 620), "5 人：可以躲开", 42, GREEN, True)
    text(draw, (1080, 710), "所以 R(3,3) > 5", 30, GOLD)
    return image


def scene_six(local: float, duration: float) -> Image.Image:
    image = background("六人的必然性")
    highlight = {(0, 1), (0, 2), (0, 3)}
    draw_graph(image, 6, lambda a, b: proof_color(a, b, True), 1.0, highlight)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 150), "只看顶点 1", 46, INK, True)
    text(draw, (1080, 235), "连出 5 条边", 36, MUTED)
    text(draw, (1080, 350), "两色涂 5 条边", 34, INK)
    text(draw, (1080, 420), "至少 3 条同色", 38, GOLD, True)
    text(draw, (1080, 555), "不妨假设：", 32, MUTED)
    text(draw, (1080, 620), "到 2、3、4 全红", 34, RED, True)
    text(draw, (1080, 730), "三个红边邻居", 30, INK)
    return image


def scene_cases(local: float, duration: float) -> Image.Image:
    image = background("两种情形")
    draw_graph(image, 6, lambda a, b: proof_color(a, b, True), 1.0, {(0, 1), (0, 2), (0, 3), (1, 2)}, (420, 475), 245, False)
    draw_graph(image, 6, lambda a, b: proof_color(a, b, False), 1.0, {(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)}, (1270, 475), 245, False)
    draw = ImageDraw.Draw(image)
    text(draw, (180, 145), "情形 A：有红边", 42, RED, True)
    text(draw, (180, 220), "1、2、3 组成红三角形", 30, INK)
    text(draw, (1030, 145), "情形 B：三条全蓝", 42, BLUE, True)
    text(draw, (1030, 220), "2、3、4 组成蓝三角形", 30, INK)
    text(draw, (W // 2, 815), "两种情形都必然出现同色三角形", 40, GOLD, True, "mm")
    return image


def scene_enumeration(local: float, duration: float) -> Image.Image:
    image = background("穷举检查")
    draw = ImageDraw.Draw(image)
    rows = [(5, 1024, 12, GREEN), (6, 32768, 0, RED)]
    for index, (n, total, good, color) in enumerate(rows):
        y = 235 + index * 280
        text(draw, (130, y), f"n = {n}", 48, INK, True)
        text(draw, (130, y + 80), f"全部 {total:,} 种染色", 30, MUTED)
        scan = ease((local - index * 2.0) / 6.0)
        draw.rounded_rectangle((560, y + 10, 1560, y + 95), radius=10, fill=PANEL, outline=GRID, width=3)
        if scan > 0:
            draw.rounded_rectangle((560, y + 10, 560 + 1000 * scan, y + 95), radius=10, fill=color)
        text(draw, (1640, y + 52), f"好染色 {good}", 38, color, True, "lm")
    text(draw, (130, 760), "12 / 1024 → 0 / 32768", 52, GOLD, True)
    text(draw, (130, 835), "下界构造 + 上界证明，推出 R(3,3)=6", 32, INK)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("亲手换几条边")
    draw_graph(image, 6, lambda a, b: proof_color(a, b, True), 1.0)
    draw = ImageDraw.Draw(image)
    text(draw, (1080, 170), "换几条边", 52, INK, True)
    text(draw, (1080, 250), "还能躲开吗？", 42, GOLD, True)
    text(draw, (1080, 470), "数学小白导览", 34, MUTED)
    text(draw, (1080, 535), "互动实验：拉姆齐游戏", 30, GREEN)
    return image


SCENES = (
    (0.0, 10.0, "六人聚会，必有同色三角形？", scene_hook),
    (10.0, 20.0, "顶点是人，边是关系", scene_rule),
    (20.0, 32.0, "5 人：可以躲开", scene_five),
    (32.0, 44.0, "5 条边中，必有 3 条同色", scene_six),
    (44.0, 56.0, "有红边，或全蓝：两种情形", scene_cases),
    (56.0, 70.0, "12 / 1024 → 0 / 32768", scene_enumeration),
    (70.0, 80.0, "数学小白导览 · 拉姆齐游戏", scene_outro),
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
        "id": "ramsey",
        "title": "六个人，为什么躲不开同色三角形？",
        "duration": DURATION,
        "scenes": scenes,
        "render": render_frame,
        "seed": SEED,
    }


EPISODE = _metadata()
