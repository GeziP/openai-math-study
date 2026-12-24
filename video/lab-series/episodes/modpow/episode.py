#!/usr/bin/env python3
"""Preproduction renderer for the modular-exponentiation episode.

This module is intentionally self-contained because the shared video factory
and its template are not present in this preproduction branch. It defines the
future EPISODE interface and performs no rendering or file output on import.
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 80.0
SEED = 71
BG = (8, 12, 32)
PANEL = (14, 21, 48)
GRID = (27, 37, 72)
INK = (244, 247, 255)
MUTED = (151, 166, 199)
CYAN = (72, 220, 220)
GOLD = (255, 209, 102)
CORAL = (255, 112, 128)
BLUE = (101, 145, 255)
ORANGE = (255, 156, 84)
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


def text(draw: ImageDraw.ImageDraw, xy, value: str, size: int = 36, fill=INK, bold: bool = False, anchor: str = "la") -> None:
    draw.text(xy, value, font=font(size, bold), fill=fill, anchor=anchor)


def background(section: str) -> Image.Image:
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID)
    draw.rectangle((0, 0, W, 930), outline=(42, 56, 96), width=2)
    text(draw, (70, 34), "数学小白导览", 28, MUTED)
    text(draw, (W - 70, 34), section, 28, MUTED, anchor="ra")
    return image


def subtitle(image: Image.Image, value: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(5, 8, 22))
    draw.line((70, 930, W - 70, 930), fill=(45, 60, 98), width=3)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=CYAN, width=5)
    text(draw, (W // 2, 1005), value, 42, INK, anchor="mm")


def modular_pow(base: int, exponent: int, modulus: int) -> int:
    result = 1
    base %= modulus
    while exponent:
        if exponent & 1:
            result = result * base % modulus
        base = base * base % modulus
        exponent //= 2
    return result


def prime_factors(value: int) -> list[int]:
    factors = []
    divisor = 2
    while divisor * divisor <= value:
        if value % divisor == 0:
            factors.append(divisor)
            while value % divisor == 0:
                value //= divisor
        divisor += 1 if divisor == 2 else 2
    if value > 1:
        factors.append(value)
    return factors


def is_prime(value: int) -> bool:
    if value < 2:
        return False
    if value % 2 == 0:
        return value == 2
    divisor = 3
    while divisor * divisor <= value:
        if value % divisor == 0:
            return False
        divisor += 2
    return True


def orbit(a: int, p: int) -> list[int]:
    sequence = [1]
    value = a % p
    while value != 1 and len(sequence) <= p:
        sequence.append(value)
        value = value * a % p
    return sequence


def primitive(a: int, p: int) -> bool:
    if a % p == 0:
        return False
    return all(modular_pow(a, (p - 1) // q, p) != 1 for q in prime_factors(p - 1))


@lru_cache(maxsize=1)
def survey() -> tuple[list[tuple[float, float]], list[tuple[float, float]], float]:
    primes = [p for p in range(3, 1001) if is_prime(p)]
    hits = 0
    random_sum = 0.0
    points = []
    model_points = []
    for p in primes:
        hits += primitive(3, p)
        model = 1.0
        for q in prime_factors(p - 1):
            model *= 1.0 - 1.0 / q
        random_sum += model
        points.append((math.log10(p), hits / (len(points) + 1)))
        model_points.append((math.log10(p), random_sum / (len(model_points) + 1)))
    return points, model_points, random_sum / len(primes)


def dial_point(index: int, count: int, center=(610, 475), radius=315):
    angle = -math.pi / 2 + math.tau * index / count
    return center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)


def draw_dial(image: Image.Image, a: int, reveal: float = 1.0, center=(610, 475), radius=315, label: bool = True) -> list[tuple[int, int]]:
    draw = ImageDraw.Draw(image)
    p = 7
    sequence = orbit(a, p)
    points = [dial_point(value, p, center, radius) for value in range(p)]
    draw.ellipse((center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius), outline=(75, 92, 140), width=4)
    positions = {value: index for index, value in enumerate(sequence)}
    for value in range(1, p):
        xy = points[value]
        visited = value in positions
        color = CYAN if visited else (64, 76, 112)
        draw.ellipse((xy[0] - 9, xy[1] - 9, xy[0] + 9, xy[1] + 9), fill=color)
        if label:
            text(draw, (xy[0], xy[1] - 26), str(value), 25, INK if visited else MUTED, anchor="ms")
    edges = min(len(sequence) - 1, int(reveal * (len(sequence) - 1)) + 1)
    for index in range(edges):
        start = points[sequence[index]]
        end = points[sequence[(index + 1) % len(sequence)]]
        color = BLUE if index % 2 == 0 else CORAL
        draw.line((start, end), fill=color, width=6)
    draw.ellipse((center[0] - 54, center[1] - 54, center[0] + 54, center[1] + 54), fill=PANEL, outline=CYAN, width=3)
    text(draw, center, f"a={a}", 42, INK, True, "mm")
    return points


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("原根与模幂转圈")
    draw = ImageDraw.Draw(image)
    text(draw, (1120, 170), "同一个转盘", 58, INK, True)
    text(draw, (1120, 245), "不同的步长", 58, GOLD, True)
    text(draw, (1120, 360), "p = 7", 40, MUTED)
    text(draw, (1120, 425), "a = 3：走遍 6 个刻度", 34, CYAN)
    text(draw, (1120, 485), "a = 2：只走 3 个刻度", 34, CORAL)
    draw_dial(image, 3, ease(local / 4.0), (500, 460), 280)
    draw_dial(image, 2, ease(max(0.0, local - 2.0) / 3.0), (930, 620), 175, False)
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = background("规则只有一句")
    draw = ImageDraw.Draw(image)
    steps = min(3, int(local / 3.5))
    draw_dial(image, 3, (steps + ease((local - steps * 3.5) / 1.8)) / 5.0)
    values = (1, 3, 2, 6)
    text(draw, (1120, 190), "乘三，取余", 58, INK, True)
    text(draw, (1120, 290), "x → 3x mod 7", 44, CYAN, True)
    index = min(steps, 2)
    text(draw, (1120, 430), f"{values[index]} × 3 = {values[index] * 3}", 38, MUTED)
    text(draw, (1120, 500), f"余数 {values[index + 1]}", 56, GOLD, True)
    text(draw, (1120, 620), "重复同一条规则", 34, INK)
    return image


def scene_full_orbit(local: float, duration: float) -> Image.Image:
    image = background("六步走遍全盘")
    draw = ImageDraw.Draw(image)
    reveal = ease(local / 9.0)
    points = draw_dial(image, 3, reveal)
    sequence = orbit(3, 7)
    text(draw, (1110, 185), "3 是模 7 的原根", 52, CYAN, True)
    text(draw, (1110, 285), "1 → 3 → 2 → 6", 36, INK)
    text(draw, (1110, 345), "→ 4 → 5 → 1", 36, INK)
    text(draw, (1110, 460), "阶 ord_7(3) = 6", 44, GOLD, True)
    text(draw, (1110, 535), "恰好等于 p − 1", 34, MUTED)
    if local > 6.0:
        xy = points[1]
        radius = 24 + 8 * math.sin(local * 4)
        draw.ellipse((xy[0] - radius, xy[1] - radius, xy[0] + radius, xy[1] + radius), outline=GOLD, width=4)
    return image


def scene_short_orbit(local: float, duration: float) -> Image.Image:
    image = background("短轨道")
    draw = ImageDraw.Draw(image)
    points = draw_dial(image, 2, ease(local / 4.5))
    text(draw, (1110, 185), "2 不是模 7 的原根", 50, CORAL, True)
    text(draw, (1110, 290), "1 → 2 → 4 → 1", 40, INK)
    text(draw, (1110, 410), "阶 ord_7(2) = 3", 44, GOLD, True)
    text(draw, (1110, 485), "只到达 3 个刻度", 32, MUTED)
    text(draw, (1110, 545), "还有 3 个从未到达", 32, MUTED)
    pulse = 22 + 6 * math.sin(local * 5)
    xy = points[4]
    draw.ellipse((xy[0] - pulse, xy[1] - pulse, xy[0] + pulse, xy[1] + pulse), outline=CORAL, width=4)
    return image


def scene_criterion(local: float, duration: float) -> Image.Image:
    image = background("原根判据")
    draw = ImageDraw.Draw(image)
    text(draw, (120, 155), "p − 1 = 6 = 2 × 3", 62, INK, True)
    rows = [
        ("q = 2", "3³ mod 7 = 6", "≠ 1", CYAN),
        ("q = 3", "3² mod 7 = 2", "≠ 1", GOLD),
    ]
    for index, (q, expression, result, color) in enumerate(rows):
        y = 310 + index * 190
        alpha = ease((local - index * 2.0) / 1.5)
        if alpha <= 0:
            continue
        draw.rounded_rectangle((120, y, 1760, y + 135), radius=12, fill=PANEL, outline=color, width=3)
        text(draw, (170, y + 66), q, 40, MUTED, anchor="lm")
        text(draw, (470, y + 66), expression, 46, INK, anchor="lm")
        text(draw, (1470, y + 66), result, 54, color, True, "rm")
    text(draw, (120, 740), "两次检查都通过，推出阶为 6", 42, CYAN, True)
    text(draw, (120, 815), "只需检查 p − 1 的不同素因子", 30, MUTED)
    return image


def scene_survey(local: float, duration: float) -> Image.Image:
    image = background("有限统计")
    draw = ImageDraw.Draw(image)
    points, model_points, mean_model = survey()
    box = (140, 220, 1180, 800)
    x0, y0, x1, y1 = box
    for index in range(5):
        y = y0 + (y1 - y0) * index / 4
        value = 0.6 - 0.15 * index
        draw.line((x0, y, x1, y), fill=GRID, width=2)
        text(draw, (x0 - 24, y), f"{value:.0%}", 25, MUTED, anchor="rm")
    for index in range(5):
        x = x0 + (x1 - x0) * index / 4
        text(draw, (x, y1 + 28), str(index * 250), 24, MUTED, anchor="ma")
    artin = 0.3739558136
    artin_y = y1 - artin / 0.6 * (y1 - y0)
    for x in range(x0, x1, 24):
        draw.line((x, artin_y, x + 12, artin_y), fill=(150, 158, 178), width=3)
    model_curve = [
        (x0 + logp / 3.0 * (x1 - x0), y1 - ratio / 0.6 * (y1 - y0))
        for logp, ratio in model_points
    ]
    for index in range(0, len(model_curve) - 1, 2):
        draw.line((model_curve[index], model_curve[index + 1]), fill=ORANGE, width=3)
    visible = max(2, int(len(points) * ease(local / 8.0)))
    curve = []
    for logp, ratio in points[:visible]:
        curve.append((x0 + logp / 3.0 * (x1 - x0), y1 - ratio / 0.6 * (y1 - y0)))
    if len(curve) > 1:
        draw.line(curve, fill=BLUE, width=5)
    text(draw, (1180, 175), "a = 3 是原根的素数比例", 34, INK, True)
    text(draw, (1180, 270), f"样本：3 ≤ p ≤ 1000", 30, MUTED)
    text(draw, (1180, 335), f"随机模型均值：{mean_model:.1%}", 30, ORANGE)
    text(draw, (1180, 400), f"阿廷常数：{artin:.1%}", 30, MUTED)
    text(draw, (1180, 560), "有限数据能展示波动", 34, INK)
    text(draw, (1180, 620), "不能证明无限结论", 34, CORAL, True)
    text(draw, (1180, 735), "实验演示不代替证明", 30, GOLD)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("亲手玩一局")
    draw = ImageDraw.Draw(image)
    draw_dial(image, 3, 1.0, (560, 475), 300)
    text(draw, (1120, 205), "换一个步长", 58, INK, True)
    text(draw, (1120, 290), "看它走遍全盘", 48, CYAN, True)
    text(draw, (1120, 365), "还是早早回家", 48, GOLD, True)
    text(draw, (1120, 570), "数学小白导览", 36, MUTED)
    text(draw, (1120, 635), "互动实验：原根与模幂转圈", 30, INK)
    return image


SCENES = (
    (0.0, 10.0, "同一个转盘，不同的步长", scene_hook),
    (10.0, 22.0, "x → 3x mod 7", scene_rule),
    (22.0, 34.0, "1 → 3 → 2 → 6 → 4 → 5 → 1", scene_full_orbit),
    (34.0, 45.0, "a = 2：阶为 3，不是原根", scene_short_orbit),
    (45.0, 56.0, "两个检查都通过", scene_criterion),
    (56.0, 72.0, "有限统计 ≠ 猜想证明", scene_survey),
    (72.0, 80.0, "数学小白导览 · 原根与模幂转圈", scene_outro),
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
    import json

    lines = json.loads((Path(__file__).parent / "voice" / "lines.json").read_text(encoding="utf-8"))
    scenes = [
        {"start": start, "end": end, "subtitle": caption, "narration": narration}
        for (start, end, caption, _), narration in zip(SCENES, lines, strict=True)
    ]
    return {
        "id": "modpow",
        "title": "乘法转盘：谁能走遍所有余数？",
        "duration": DURATION,
        "scenes": scenes,
        "render": render_frame,
        "seed": SEED,
    }


EPISODE = _metadata()
