#!/usr/bin/env python3
"""Pre-production renderer for the Liouville episode. Rendering is not run here."""
from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 82.0
FPS = 30
SEED = 12345
N = 100000
BG = (12, 10, 29)
PANEL = (24, 21, 50)
INK = (247, 244, 255)
MUTED = (169, 159, 197)
GRID = (39, 34, 70)
VIOLET = (166, 139, 255)
CYAN = (83, 224, 218)
GOLD = (255, 203, 105)
CORAL = (255, 118, 139)
GREEN = (116, 229, 169)

SCENE_TIMES = ((0, 7), (7, 17), (17, 29), (29, 41), (41, 53), (53, 67), (67, 82))
SUBTITLES = (
    "12 → −1",
    "λ(n) = (−1)^Ω(n)",
    "L(x) 与随机游走",
    "±√x：随机性的尺度",
    "四种组合，各占 1/4？",
    "像硬币，却不是硬币",
    "实验演示，不代替证明。",
)
NARRATIONS = (
    "十二有三个素因子。给整数标正一或负一，会怎样？",
    "素因子个数为偶数标正一，为奇数标负一，重复的也要计数。这就是刘维尔函数 lambda。",
    "把符号一路相加得到折线，再放上真正抛硬币的随机游走。两者都上下摇摆，看起来很像。",
    "随机游走的典型起伏大约是根号 x。于是画出正负根号 x 的虚线，看看两条曲线有没有跑出这个尺度。",
    "连续两个符号有四种组合。若真像公平硬币，正正、正负、负正、负负应各接近四分之一。",
    "有限数据确实贴近。但别急：在早期范围里，刘维尔累加和几乎总在零线下方。随机游走可不会这样一直偏向一边。",
    "Pólya 猜想曾认为累加和永远不大于零，后来在约九亿处被推翻。局部频率只是线索，普遍规律仍需证明。打开实验继续观察。",
)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


@lru_cache(maxsize=32)
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / name), size)


F = {
    "title": font(78, True), "h2": font(52, True), "body": font(36),
    "small": font(28), "tiny": font(22), "number": font(96, True), "sub": font(42),
}


def background(section: str) -> Image.Image:
    image = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID, width=1)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID, width=1)
    draw.rectangle((0, 0, W, 930), fill=BG + (255,))
    text(draw, (70, 34), "数学小白导览 · 数论 I", "small", MUTED)
    text(draw, (W - 70, 34), section, "small", MUTED, "ra")
    return image


def text(draw: ImageDraw.ImageDraw, xy, value: str, size: str = "body", color=INK, anchor=None) -> None:
    draw.text(xy, value, font=F[size], fill=color, anchor=anchor)


def subtitle(image: Image.Image, value: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(7, 6, 18, 255))
    draw.line((70, 930, W - 70, 930), fill=(55, 46, 91), width=2)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=VIOLET, width=4)
    text(draw, (W // 2, 1003), value, "sub", INK, "mm")


@lru_cache(maxsize=1)
def liouville_data() -> tuple[tuple[int, ...], tuple[int, ...], tuple[int, ...]]:
    spf = list(range(N + 1))
    for p in range(2, math.isqrt(N) + 1):
        if spf[p] == p:
            for m in range(p * p, N + 1, p):
                if spf[m] == m:
                    spf[m] = p
    parity = bytearray(N + 1)
    for n in range(2, N + 1):
        parity[n] = parity[n // spf[n]] ^ 1
    signs = tuple(-1 if parity[n] else 1 for n in range(N + 1))
    cumulative = [0] * (N + 1)
    for n in range(1, N + 1):
        cumulative[n] = cumulative[n - 1] + signs[n]
    rng = random.Random(SEED)
    walk = [0] * (N + 1)
    for n in range(1, N + 1):
        walk[n] = walk[n - 1] + (1 if rng.random() < 0.5 else -1)
    return signs, tuple(cumulative), tuple(walk)


def chart_axes(draw: ImageDraw.ImageDraw, box, xmax: float, ymin: float, ymax: float) -> None:
    x, y, w, h = box
    draw.rectangle(box, outline=GRID, width=2)
    for i in range(1, 5):
        xx = x + w * i / 5
        draw.line((xx, y, xx, y + h), fill=GRID, width=1)
    for i in range(1, 5):
        yy = y + h * i / 5
        draw.line((x, yy, x + w, yy), fill=GRID, width=1)
    zero_y = y + h - h * (0 - ymin) / (ymax - ymin)
    draw.line((x, zero_y, x + w, zero_y), fill=MUTED, width=2)
    text(draw, (x + w, y + h + 35), f"x = {xmax:,.0f}", "small", MUTED, "ra")
    text(draw, (x - 12, y), f"{ymax:,.0f}", "tiny", MUTED, "ra")
    text(draw, (x - 12, zero_y), "0", "tiny", MUTED, "ra")
    text(draw, (x - 12, y + h), f"{ymin:,.0f}", "tiny", MUTED, "ra")


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("一个符号")
    draw = ImageDraw.Draw(image)
    text(draw, (105, 145), "12 里藏着三个素因子", "h2")
    factors = (("2", CORAL), ("2", CORAL), ("3", GOLD))
    for i, (label, color) in enumerate(factors):
        phase = ease((local - i * 0.7) / 1.2)
        x = 150 + i * 250
        y = 390 + (1 - phase) * -80
        draw.rounded_rectangle((x, y, x + 190, y + 150), radius=14, fill=PANEL, outline=color, width=4)
        text(draw, (x + 95, y + 75), label, "number", color, "mm")
        if i < 2:
            text(draw, (x + 215, y + 75), "×", "h2", MUTED, "mm")
    text(draw, (150, 640), "Ω(12) = 3", "number", INK)
    text(draw, (150, 770), "奇数个素因子", "h2", GOLD)
    text(draw, (1270, 560), "λ(12) = −1", "title", VIOLET, "mm")
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = background("规则")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "偶数个素因子取 +1，奇数个取 −1", "h2")
    signs, _, _ = liouville_data()
    shown = min(24, 1 + int(ease(local / 5.0) * 24))
    x0, y0, cw, ch = 105, 290, 138, 118
    for n in range(1, shown + 1):
        row, col = (n - 1) // 8, (n - 1) % 8
        x, y = x0 + col * cw, y0 + row * ch
        sign = signs[n]
        color = CYAN if sign > 0 else VIOLET
        draw.rounded_rectangle((x, y, x + 116, y + 94), radius=10, fill=PANEL, outline=color, width=3)
        text(draw, (x + 20, y + 18), str(n), "tiny", MUTED)
        text(draw, (x + 76, y + 60), "+1" if sign > 0 else "−1", "h2", color, "mm")
    text(draw, (105, 675), "λ(n) = (−1)^Ω(n)", "number", VIOLET)
    text(draw, (105, 770), "Ω(n) 计算重数", "body", MUTED)
    text(draw, (105, 825), "例如 8 = 2×2×2，所以 λ(8) = −1", "body", MUTED)
    return image


def walk_points(values, samples: int, box, xmax: int, ymin: int, ymax: int):
    x, y, w, h = box
    points = []
    for i in range(samples + 1):
        n = max(1, int(xmax * i / samples))
        points.append((x + w * i / samples, y + h - h * (values[n] - ymin) / (ymax - ymin)))
    return points


def scene_walks(local: float, duration: float) -> Image.Image:
    image = background("累加和")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "两条折线，都很像随机游走", "h2")
    _, cumulative, walk = liouville_data()
    xmax = max(1000, int(N * ease(local / 7.5)))
    values = cumulative[:xmax + 1] + walk[:xmax + 1]
    ymax = max(100, math.ceil(max(abs(min(values)), abs(max(values))) * 1.1 / 50) * 50)
    box = (135, 265, 1630, 500)
    chart_axes(draw, box, xmax, -ymax, ymax)
    reveal = ease(local / 8.0)
    for data, color in ((walk, GOLD), (cumulative, VIOLET)):
        points = walk_points(data, 600, box, xmax, -ymax, ymax)
        draw.line(points[:max(2, int(len(points) * reveal))], fill=color, width=4)
    draw.line((1430, 210, 1480, 210), fill=VIOLET, width=5)
    text(draw, (1500, 210), "L(x)", "small", VIOLET, "lm")
    draw.line((1430, 250, 1480, 250), fill=GOLD, width=5)
    text(draw, (1500, 250), "固定种子随机游走", "small", GOLD, "lm")
    text(draw, (135, 825), "随机种子 12345 · 同长度、同步显示", "small", MUTED)
    return image


def scene_envelopes(local: float, duration: float) -> Image.Image:
    image = background("尺度")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "随机游走的典型尺度：√x", "h2")
    _, cumulative, walk = liouville_data()
    xmax = N
    ymax = 1200
    box = (135, 265, 1630, 500)
    chart_axes(draw, box, xmax, -ymax, ymax)
    x, y, w, h = box
    reveal = ease(local / 3.0)
    for factor in (1, 2):
        for sign in (-1, 1):
            points = []
            for i in range(301):
                xx = xmax * i / 300
                yy = sign * factor * math.sqrt(xx)
                points.append((x + w * i / 300, y + h - h * (yy + ymax) / (2 * ymax)))
            shown = max(2, int(len(points) * reveal))
            for a, b in zip(points[:shown:2], points[1:shown:2]):
                draw.line((a, b), fill=(90, 101, 132), width=2)
    for data, color in ((walk, GOLD), (cumulative, VIOLET)):
        points = walk_points(data, 600, box, xmax, -ymax, ymax)
        draw.line(points, fill=color, width=3)
    text(draw, (135, 825), "虚线是模型尺度，不是硬性边界。", "body", MUTED)
    return image


@lru_cache(maxsize=1)
def pair_frequencies() -> tuple[int, int, int, int]:
    signs, _, _ = liouville_data()
    counts = [0, 0, 0, 0]
    for n in range(1, N):
        index = (0 if signs[n] > 0 else 2) + (0 if signs[n + 1] > 0 else 1)
        counts[index] += 1
    return tuple(counts)


def scene_pairs(local: float, duration: float) -> Image.Image:
    image = background("相邻符号")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "连续两个符号，四种组合", "h2")
    counts = pair_frequencies()
    labels = ("++", "+−", "−+", "−−")
    total = sum(counts)
    x0, base, bw, gap = 170, 745, 300, 80
    reveal = ease(local / 4.0)
    for i, (label, count) in enumerate(zip(labels, counts)):
        frequency = count / total
        height = 370 * frequency / 0.25 * reveal
        x = x0 + i * (bw + gap)
        color = CYAN if label in ("++", "−−") else VIOLET
        draw.rectangle((x, base - height, x + bw, base), fill=PANEL, outline=color, width=4)
        text(draw, (x + bw / 2, base + 55), label, "h2", color, "mm")
        text(draw, (x + bw / 2, base - height - 35), f"{frequency:.3f}", "body", INK, "mm")
    line_y = base - 370
    for x in range(150, 1780, 26):
        draw.line((x, line_y, x + 13, line_y), fill=GOLD, width=4)
    text(draw, (1760, line_y - 35), "公平硬币：1/4", "body", GOLD, "ra")
    text(draw, (170, 870), f"{total:,} 个重叠窗口 · k = 2", "small", MUTED)
    return image


def scene_polya(local: float, duration: float) -> Image.Image:
    image = background("反例")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "有限范围会制造错觉", "h2")
    _, cumulative, walk = liouville_data()
    box = (135, 270, 1630, 390)
    chart_axes(draw, box, N, -700, 250)
    x, y, w, h = box
    for data, color in ((walk, GOLD), (cumulative, VIOLET)):
        points = walk_points(data, 500, box, N, -700, 250)
        draw.line(points, fill=color, width=4)
    draw.rectangle((x, y + h, x + w, y + h + 3), fill=CORAL)
    text(draw, (135, 715), "Pólya 猜想：L(x) ≤ 0 永远成立？", "h2", CORAL)
    text(draw, (135, 800), "最小的反例：x = 906,150,257", "body", INK)
    text(draw, (135, 855), "约 9.06 亿：远超本片演示范围。", "small", MUTED)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("边界")
    draw = ImageDraw.Draw(image)
    text(draw, (110, 165), "局部像硬币，", "title", VIOLET)
    text(draw, (110, 275), "不等于整体无规律。", "title", GOLD)
    draw.rounded_rectangle((120, 440, 1800, 790), radius=16, fill=PANEL, outline=GRID, width=2)
    text(draw, (180, 495), "这组实验展示", "h2", CYAN)
    text(draw, (180, 575), "固定种子的随机对照与有限区间频率", "body")
    text(draw, (180, 670), "这组实验不证明", "h2", CORAL)
    text(draw, (180, 750), "Chowla 型猜想、随机模型或累加和界", "body")
    text(draw, (110, 850), "打开互动实验：刘维尔函数", "body", MUTED)
    return image


SCENE_FUNCTIONS = (scene_hook, scene_rule, scene_walks, scene_envelopes, scene_pairs, scene_polya, scene_outro)


def scene_index(t: float) -> int:
    for i, (_, end) in enumerate(SCENE_TIMES):
        if t < end:
            return i
    return len(SCENE_TIMES) - 1


def render_frame(time_seconds: float) -> Image.Image:
    t = clamp(time_seconds, 0.0, DURATION - 1.0 / FPS)
    index = scene_index(t)
    start, end = SCENE_TIMES[index]
    image = SCENE_FUNCTIONS[index](t - start, end - start)
    transition = 0.4
    if index < len(SCENE_FUNCTIONS) - 1 and t > end - transition:
        amount = ease((t - end + transition) / transition)
        next_start, next_end = SCENE_TIMES[index + 1]
        following = SCENE_FUNCTIONS[index + 1](0.0, next_end - next_start)
        image = Image.blend(image, following, amount)
    subtitle(image, SUBTITLES[index], t / DURATION)
    return image.convert("RGB")


EPISODE = {
    "id": "liouville",
    "title": "刘维尔函数：抛硬币般的符号",
    "duration": DURATION,
    "seed": SEED,
    "scenes": [
        {"start": start, "end": end, "subtitle": SUBTITLES[i], "narration": NARRATIONS[i]}
        for i, (start, end) in enumerate(SCENE_TIMES)
    ],
    "render": render_frame,
}
