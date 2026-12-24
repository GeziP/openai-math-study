#!/usr/bin/env python3
"""Pre-production renderer for the Egyptian fraction episode. Rendering is not run here."""
from __future__ import annotations

import math
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 82.0
FPS = 30
SEED = 20261223
TARGET = Fraction(4, 17)
GREEDY = (5, 29, 1233, 3039345)
SHORT = (5, 34, 170)
BG = (25, 17, 10)
PANEL = (43, 30, 18)
INK = (255, 247, 232)
MUTED = (195, 174, 146)
GRID = (67, 49, 33)
SAND = (245, 196, 92)
BLUE = (91, 190, 230)
CORAL = (255, 123, 105)
GREEN = (111, 218, 153)
GOLD = (255, 215, 107)

SCENE_TIMES = ((0, 7), (7, 17), (17, 29), (29, 41), (41, 53), (53, 67), (67, 82))
SUBTITLES = (
    "4/17 = ？",
    "1/5：放得下的最大一块",
    "余数越来越小",
    "贪心法：4 项，7 位分母",
    "1/5 + 1/34 + 1/170",
    "项数与分母位数，是两件事",
    "实验演示，不代替证明。",
)
NARRATIONS = (
    "十七分之四，能只用分子是一的分数拼出来吗？",
    "取最大单位分数。十七分之四大于五分之一、小于四分之一，所以先取五分之一。",
    "余数变成八十五分之三；再取二十九分之一、一千二百三十三分之一，最后剩三百零三万九千三百四十五分之一。",
    "四项拼成了目标，但最后一个分母已经七位数。贪心法保证会停下，却不保证积木数量最少。",
    "五分之一加三十四分之一，再加一百七十分之一，也等于十七分之四。只要三项，最大分母还更小。",
    "把所有分母不超过一百的最简真分数扫一遍，大多数贪心分解只需寥寥几项。但项数少，不代表分母一定小。",
    "Erdős–Straus 猜想问：四除以 n 能否写成三个单位分数？本页要求分母互异，条件更严格。实验能积累例子，却不能证明猜想。",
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
    draw.rectangle((0, 930, W, H), fill=(15, 10, 6, 255))
    draw.line((70, 930, W - 70, 930), fill=(86, 62, 41), width=2)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=SAND, width=4)
    text(draw, (W // 2, 1003), value, "sub", INK, "mm")


def greedy(value: Fraction, limit: int = 60) -> tuple[int, ...]:
    result = []
    while value > 0 and len(result) < limit:
        n = (value.denominator + value.numerator - 1) // value.numerator
        result.append(n)
        value -= Fraction(1, n)
    return tuple(result)


def fraction_bar(draw: ImageDraw.ImageDraw, box, denominators, colors, reveal: float = 1.0) -> None:
    x, y, right, bottom = box
    w, h = right - x, bottom - y
    draw.rectangle((x, y, right, bottom), outline=GRID, width=3)
    total = sum((Fraction(1, n) for n in denominators), Fraction(0))
    scale = min(1.0, float(Fraction(1, 1) / total)) if total else 1.0
    cursor = x
    for i, (n, color) in enumerate(zip(denominators, colors)):
        width = w * float(Fraction(1, n)) * scale * reveal
        draw.rectangle((cursor, y, cursor + width, y + h), fill=color, outline=BG, width=2)
        if width > 115:
            text(draw, (cursor + width / 2, y + h / 2), f"1/{n}", "body", BG, "mm")
        cursor += width


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("问题")
    draw = ImageDraw.Draw(image)
    text(draw, (105, 155), "只用 1/n，能拼出 4/17 吗？", "title", SAND)
    x, y, w, h = 150, 480, 1600, 120
    draw.rectangle((x, y, x + w, y + h), outline=GRID, width=3)
    target_width = w * float(TARGET) * ease(local / 3.0)
    draw.rectangle((x, y, x + target_width, y + h), fill=SAND)
    draw.line((x + target_width, y - 50, x + target_width, y + h + 50), fill=CORAL, width=5)
    text(draw, (x + target_width, y + h + 95), "4/17", "number", CORAL, "mm")
    text(draw, (x, y + h + 95), "0", "body", MUTED, "mm")
    text(draw, (x + w, y + h + 95), "1", "body", MUTED, "mm")
    text(draw, (960, 790), "分子必须是 1，分母还必须互不相同。", "body", MUTED, "mm")
    return image


def scene_greedy_choice(local: float, duration: float) -> Image.Image:
    image = background("贪心规则")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "每次拿“放得下的最大一块”", "h2")
    x, y, w, h = 150, 440, 1600, 130
    draw.rectangle((x, y, x + w, y + h), outline=GRID, width=3)
    target_width = w * float(TARGET)
    draw.rectangle((x, y, x + target_width, y + h), fill=SAND)
    for n, color, yy, label in ((4, CORAL, 265, "1/4：太大"), (5, GREEN, 655, "1/5：刚好放得下")):
        width = w / n
        phase = ease((local - (0 if n == 4 else 2.5)) / 1.2)
        draw.rectangle((x, yy, x + width * phase, yy + 90), fill=color)
        text(draw, (x + width + 30, yy + 45), label, "body", color, "lm")
    text(draw, (150, 835), "n = ceil(b/a) = ceil(17/4) = 5", "body", GREEN)
    return image


def scene_remainders(local: float, duration: float) -> Image.Image:
    image = background("余数递推")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "拿走一块，余数的分子就变小", "h2")
    rows = (("4/17", "减 1/5", "3/85", SAND), ("3/85", "减 1/29", "2/2465", BLUE), ("2/2465", "减 1/1233", "1/3039345", GREEN))
    shown = min(3, 1 + int(local / 2.5))
    for i, (before, operation, after, color) in enumerate(rows[:shown]):
        y = 270 + i * 190
        phase = ease((local - i * 2.5) / 1.0)
        draw.rounded_rectangle((130, y, 1770, y + 135), radius=14, fill=PANEL, outline=color, width=3)
        text(draw, (210, y + 68), before, "h2", INK, "lm")
        text(draw, (740, y + 68), operation, "body", MUTED, "mm")
        text(draw, (1210, y + 68), "→", "h2", color, "mm")
        text(draw, (1510, y + 68), after, "h2", color, "mm")
        draw.rectangle((130, y + 135, 130 + 1640 * phase, y + 141), fill=color)
    text(draw, (130, 865), "分子：4 → 3 → 2 → 1 → 0，所以过程必然停下。", "body", MUTED)
    return image


def scene_greedy_result(local: float, duration: float) -> Image.Image:
    image = background("贪心结果")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "能拼成，但分母涨得很快", "h2")
    colors = (SAND, BLUE, GREEN, CORAL)
    fraction_bar(draw, (150, 330, 1750, 480), GREEDY, colors, ease(local / 4.0))
    labels = ("1/5", "1/29", "1/1233", "1/3039345")
    for i, label in enumerate(labels):
        text(draw, (180 + i * 405, 555), label, "h2", colors[i], "mm")
    draw.rounded_rectangle((1230, 650, 1760, 850), radius=14, fill=PANEL, outline=CORAL, width=3)
    text(draw, (1495, 715), "7 位分母", "h2", CORAL, "mm")
    text(draw, (1495, 790), "3,039,345", "number", INK, "mm")
    text(draw, (150, 720), "4 项", "number", SAND)
    text(draw, (150, 835), "贪心法保证终止，不保证最短。", "body", MUTED)
    return image


def scene_short(local: float, duration: float) -> Image.Image:
    image = background("较短表示")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "换一种拆法：三项就够", "h2")
    colors = (SAND, BLUE, GREEN)
    fraction_bar(draw, (150, 350, 1750, 510), SHORT, colors, ease(local / 4.0))
    for i, (n, color) in enumerate(zip(SHORT, colors)):
        text(draw, (250 + i * 600, 585), f"1/{n}", "title", color, "mm")
    text(draw, (960, 745), "1/5 + 1/34 + 1/170 = 4/17", "number", GREEN, "mm")
    text(draw, (960, 850), "3 项 · 最大分母 170", "body", MUTED, "mm")
    return image


@lru_cache(maxsize=1)
def scan_counts() -> tuple[Counter, int]:
    counts = Counter()
    total = 0
    for b in range(2, 101):
        for a in range(1, b):
            if math.gcd(a, b) == 1:
                counts[len(greedy(Fraction(a, b)))] += 1
                total += 1
    return counts, total


def scene_scan(local: float, duration: float) -> Image.Image:
    image = background("有限扫描")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "分母 ≤ 100：大多数分数只需几项", "h2")
    counts, total = scan_counts()
    max_count = max(counts.values())
    x0, base, bw, gap = 150, 735, 150, 55
    reveal = ease(local / 4.0)
    for i, length in enumerate(range(1, max(counts) + 1)):
        count = counts[length]
        height = 390 * count / max_count * reveal
        x = x0 + i * (bw + gap)
        color = SAND if length <= 3 else CORAL
        draw.rectangle((x, base - height, x + bw, base), fill=PANEL, outline=color, width=4)
        text(draw, (x + bw / 2, base + 48), f"{length} 项", "body", color, "mm")
        text(draw, (x + bw / 2, base - height - 28), str(count), "small", INK, "mm")
    text(draw, (150, 865), f"共 {total} 个最简真分数 · 项数少 ≠ 分母一定小", "small", MUTED)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("猜想边界")
    draw = ImageDraw.Draw(image)
    text(draw, (105, 145), "4/n 总能拆成三项吗？", "title", SAND)
    text(draw, (105, 275), "Erdős–Straus 猜想", "h2", CORAL)
    draw.rounded_rectangle((130, 410, 1790, 760), radius=16, fill=PANEL, outline=GRID, width=2)
    text(draw, (190, 475), "允许分母相同", "h2", GREEN)
    text(draw, (190, 550), "猜想的原始表述", "body", INK)
    text(draw, (190, 650), "本页要求分母互不相同", "h2", CORAL)
    text(draw, (190, 725), "搜索条件更严格", "body", INK)
    text(draw, (130, 845), "例子可以累积，普遍结论必须证明。", "body", MUTED)
    return image


SCENE_FUNCTIONS = (scene_hook, scene_greedy_choice, scene_remainders, scene_greedy_result, scene_short, scene_scan, scene_outro)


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
    "id": "egyptian",
    "title": "埃及分数分解器",
    "duration": DURATION,
    "seed": SEED,
    "scenes": [
        {"start": start, "end": end, "subtitle": SUBTITLES[i], "narration": NARRATIONS[i]}
        for i, (start, end) in enumerate(SCENE_TIMES)
    ],
    "render": render_frame,
}
