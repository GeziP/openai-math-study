#!/usr/bin/env python3
"""Pre-production renderer for the convergents episode. Rendering is not run here."""
from __future__ import annotations

import math
from decimal import Decimal, localcontext
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 82.0
FPS = 30
SEED = 20261223
BG = (8, 20, 28)
PANEL = (14, 34, 43)
INK = (242, 250, 248)
MUTED = (151, 181, 185)
GRID = (27, 55, 65)
TEAL = (65, 221, 198)
ORANGE = (255, 171, 88)
CORAL = (255, 112, 126)
GOLD = (255, 215, 105)
BLUE = (103, 176, 255)
PI_TEXT = "3.14159265358979323846264338327950288419716939937510582097494459230781640628620899"
PI = Decimal(PI_TEXT)
PI_A = (3, 7, 15, 1, 292, 1, 1, 1)
PHI_A = (1, 1, 1, 1, 1, 1, 1, 1)

SCENE_TIMES = ((0, 7), (7, 17), (17, 29), (29, 41), (41, 53), (53, 67), (67, 82))
SUBTITLES = (
    "22/7 还不是终点",
    "a₀ + 1/(a₁ + 1/(a₂ + …))",
    "3 → 22/7 → 333/106",
    "|x − p/q| < 1/q²",
    "355/113 与 a₄ = 292",
    "最近分数 ≠ 总是渐近分数",
    "实验演示，不代替证明。",
)
NARRATIONS = (
    "二十二除以七已接近圆周率。分母变大，还能贴多近？",
    "连分数层层剥开一个数：整数部分，加上一除以另一层。每次截断得到一个分数。",
    "圆周率的前几层给出三、七分之二十二，再到一百零六分之三百三十三。分母增长，误差迅速缩小。",
    "把误差画在双对数坐标上：横轴是分母，纵轴是误差。渐近分数落在误差等于 q 的负二次方这条线下方。",
    "三百五十五除以一百一十三特别准，因为后面紧跟着大部分商二百九十二。",
    "如果暴力搜索分母不超过一百的最接近分数，会得到九十九分之三百一十一。它不是渐近分数，而是夹在中间的中间分数。",
    "黄金分割的部分商全是一，格外难被分数逼近。连分数把难度变成整数序列；图形不是证明。打开实验继续探索。",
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
    draw.rectangle((0, 930, W, H), fill=(4, 12, 17, 255))
    draw.line((70, 930, W - 70, 930), fill=(38, 69, 77), width=2)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=TEAL, width=4)
    text(draw, (W // 2, 1003), value, "sub", INK, "mm")


def convergents(partials: tuple[int, ...]) -> tuple[tuple[int, int], ...]:
    result = []
    pm2, pm1, qm2, qm1 = 0, 1, 1, 0
    for a in partials:
        p, q = a * pm1 + pm2, a * qm1 + qm2
        result.append((p, q))
        pm2, pm1, qm2, qm1 = pm1, p, qm1, q
    return tuple(result)


PI_CONVERGENTS = convergents(PI_A)
PHI_CONVERGENTS = convergents(PHI_A)
PHI = (Decimal(5).sqrt() + 1) / 2


def error(x: Decimal, p: int, q: int) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = 90
        return abs(x - Decimal(p) / Decimal(q))


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("问题")
    draw = ImageDraw.Draw(image)
    text(draw, (105, 150), "22/7 还不是终点", "title", TEAL)
    text(draw, (105, 285), "分母越大，分数能贴多近？", "h2", MUTED)
    x0, x1, y = 150, 1770, 610
    draw.line((x0, y, x1, y), fill=(64, 98, 107), width=4)
    pi_x = 930
    frac_x = 930 + 380 * ease(local / 4.5)
    draw.line((pi_x, y - 130, pi_x, y + 90), fill=GOLD, width=6)
    draw.line((frac_x, y - 90, frac_x, y + 90), fill=ORANGE, width=6)
    draw.ellipse((pi_x - 15, y - 15, pi_x + 15, y + 15), fill=GOLD)
    draw.ellipse((frac_x - 15, y - 15, frac_x + 15, y + 15), fill=ORANGE)
    draw.line((pi_x, y - 150, frac_x, y - 150), fill=CORAL, width=4)
    text(draw, (pi_x, y - 185), "π", "number", GOLD, "mm")
    text(draw, (frac_x, y + 150), "22/7", "number", ORANGE, "mm")
    text(draw, (150, 825), "目标：用更小的分母，换更小的误差。", "body", MUTED)
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = background("连分数")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "一层截断，得到一个分数", "h2")
    labels = ("a₀", "a₁", "a₂", "a₃", "…")
    xs = (250, 610, 900, 1130, 1450)
    for i, (label, x) in enumerate(zip(labels, xs)):
        phase = ease((local - i * 0.7) / 1.1)
        color = TEAL if i == 0 else (ORANGE if i < 4 else MUTED)
        y = 430 - (1 - phase) * 60
        draw.rounded_rectangle((x - 100, y - 70, x + 100, y + 70), radius=14, fill=PANEL, outline=color, width=4)
        text(draw, (x, y), label, "number", color, "mm")
        if i:
            text(draw, (x - 165, y), "1/", "h2", MUTED, "mm")
            draw.line((x - 225, y + 105, x + 225, y + 105), fill=GRID, width=3)
    text(draw, (960, 735), "x = a₀ + 1/(a₁ + 1/(a₂ + …))", "number", TEAL, "mm")
    text(draw, (960, 835), "截断越深，保留的算术信息越多。", "body", MUTED, "mm")
    return image


def scene_sequence(local: float, duration: float) -> Image.Image:
    image = background("渐近分数")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "π 的前三个渐近分数", "h2")
    items = (("3", "3/1", TEAL), ("22/7", "3.142857…", ORANGE), ("333/106", "3.141509…", GOLD))
    shown = min(3, 1 + int(local / 2.5))
    for i, (fraction, decimal, color) in enumerate(items[:shown]):
        x = 120 + i * 570
        y = 340 + (1 - ease((local - i * 2.5) / 1.0)) * 60
        draw.rounded_rectangle((x, y, x + 500, y + 300), radius=16, fill=PANEL, outline=color, width=4)
        text(draw, (x + 250, y + 100), fraction, "title", color, "mm")
        text(draw, (x + 250, y + 215), decimal, "body", INK, "mm")
        if i < shown - 1:
            text(draw, (x + 530, y + 150), "→", "title", MUTED, "mm")
    text(draw, (120, 760), "p_k = a_k p_{k−1} + p_{k−2}", "body", TEAL)
    text(draw, (120, 820), "q_k = a_k q_{k−1} + q_{k−2}", "body", ORANGE)
    return image


def log_error_points(convs, x: Decimal, box):
    bx, by, bw, bh = box
    points = []
    for p, q in convs:
        err = error(x, p, q)
        if err == 0:
            continue
        lx, ly = math.log10(q), math.log10(float(err))
        points.append((p, q, err, lx, ly, bx + bw * (lx - 0.2) / 5.0, by + bh * (0.2 - ly) / 11.0))
    return points


def scene_error_plot(local: float, duration: float) -> Image.Image:
    image = background("误差")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "双对数坐标：误差 < 1/q²", "h2")
    box = (150, 260, 1600, 500)
    x, y, w, h = box
    draw.rectangle(box, outline=GRID, width=2)
    for i in range(1, 5):
        draw.line((x + w * i / 5, y, x + w * i / 5, y + h), fill=GRID, width=1)
        draw.line((x, y + h * i / 5, x + w, y + h * i / 5), fill=GRID, width=1)
    for lx in range(1, 6):
        px = x + w * (lx - 0.2) / 5.0
        text(draw, (px, y + h + 38), f"10^{lx}", "small", MUTED, "mm")
    for ly in range(-10, 1, 2):
        py = y + h * (0.2 - ly) / 11.0
        text(draw, (x - 15, py), f"10^{ly}", "tiny", MUTED, "ra")
    start = (x, y + h)
    end = (x + w, y)
    draw.line((start, end), fill=CORAL, width=4)
    text(draw, (end[0] - 20, end[1] + 45), "1/q²", "body", CORAL, "ra")
    points = log_error_points(PI_CONVERGENTS, PI, box)
    reveal = min(len(points), 1 + int(local / 1.2))
    for i, (_, q, _, lx, ly, px, py) in enumerate(points[:reveal]):
        color = GOLD if q == 113 else TEAL
        draw.ellipse((px - 11, py - 11, px + 11, py + 11), fill=color)
        text(draw, (px + 16, py - 16), str(i), "tiny", color)
    text(draw, (x + w / 2, y + h + 85), "log₁₀ q（分母）", "small", MUTED, "mm")
    text(draw, (x, 215), "log₁₀ 误差", "small", MUTED)
    return image


def scene_large_partial(local: float, duration: float) -> Image.Image:
    image = background("大的部分商")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "为什么 355/113 这么准？", "h2")
    labels = tuple(str(a) for a in PI_A[:5])
    xs = (190, 450, 710, 970, 1350)
    for i, (label, x) in enumerate(zip(labels, xs)):
        color = GOLD if i == 4 else TEAL
        width = 260 if i == 4 else 150
        y = 360 - 90 * ease((local - 2.0) / 1.5) if i == 4 else 360
        draw.rounded_rectangle((x, y, x + width, y + 150), radius=14, fill=PANEL, outline=color, width=5)
        text(draw, (x + width / 2, y + 75), label, "number", color, "mm")
        text(draw, (x + width / 2, y + 190), f"a{i}", "small", MUTED, "mm")
    text(draw, (1350, 700), "355/113", "title", GOLD, "mm")
    text(draw, (1350, 790), "误差约 2.67×10⁻⁷", "body", INK, "mm")
    text(draw, (190, 720), "后一项越大，", "body", MUTED)
    text(draw, (190, 780), "这一步往往越惊人。", "body", MUTED)
    return image


def brute_force_pi(limit: int = 100) -> tuple[int, int, float]:
    x = float(PI)
    best = None
    for q in range(1, limit + 1):
        p = round(x * q)
        err = abs(x - p / q)
        if best is None or err < best[2]:
            best = (p, q, err)
    return best


def scene_bruteforce(local: float, duration: float) -> Image.Image:
    image = background("暴力搜索")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "分母 ≤ 100：谁离 π 最近？", "h2")
    x0, x1, y = 150, 1770, 570
    draw.line((x0, y, x1, y), fill=(64, 98, 107), width=4)
    center = 1030
    p, q, err = brute_force_pi(100)
    star_x = center - 180 * ease(local / 4.0)
    draw.ellipse((center - 12, y - 12, center + 12, y + 12), fill=GOLD)
    draw.line((center - 330, y - 55, center - 30, y - 55), fill=(48, 91, 100), width=2)
    draw.line((center - 330, y + 55, center - 30, y + 55), fill=(48, 91, 100), width=2)
    star = []
    for i in range(10):
        radius = 30 if i % 2 == 0 else 13
        angle = -math.pi / 2 + i * math.pi / 5
        star.append((star_x + radius * math.cos(angle), y + radius * math.sin(angle)))
    draw.polygon(star, fill=CORAL)
    text(draw, (star_x, y + 125), f"{p}/{q}", "title", CORAL, "mm")
    text(draw, (150, 760), "311/99 不是渐近分数", "h2", ORANGE)
    text(draw, (150, 835), "它是夹在两个渐近分数之间的中间分数。", "body", MUTED)
    return image


def scene_phi(local: float, duration: float) -> Image.Image:
    image = background("黄金分割")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "每个部分商都是 1，会怎样？", "h2")
    box1, box2 = (130, 290, 890, 700), (1030, 290, 1790, 700)
    for box, convs, x, label, color in (
        (box1, PI_CONVERGENTS, PI, "π：偶尔出现大的 aₖ", TEAL),
        (box2, PHI_CONVERGENTS, PHI, "φ：aₖ = 1, 1, 1, …", ORANGE),
    ):
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        draw.rectangle(box, outline=GRID, width=2)
        text(draw, (x0 + w / 2, y0 - 45), label, "body", color, "mm")
        points = log_error_points(convs, x, box)
        line = [(px, py) for _, _, _, _, _, px, py in points]
        if len(line) > 1:
            draw.line(line, fill=color, width=4)
        for _, _, _, _, _, px, py in points:
            draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=color)
    text(draw, (960, 795), "部分商序列，把“难逼近”变成可以读取的模式。", "body", MUTED, "mm")
    text(draw, (960, 855), "本片不判定 π 的无理指数是否恰为 2。", "small", CORAL, "mm")
    return image


SCENE_FUNCTIONS = (scene_hook, scene_rule, scene_sequence, scene_error_plot, scene_large_partial, scene_bruteforce, scene_phi)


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
    "id": "convergents",
    "title": "连分数：最佳分数逼近",
    "duration": DURATION,
    "seed": SEED,
    "scenes": [
        {"start": start, "end": end, "subtitle": SUBTITLES[i], "narration": NARRATIONS[i]}
        for i, (start, end) in enumerate(SCENE_TIMES)
    ],
    "render": render_frame,
}
