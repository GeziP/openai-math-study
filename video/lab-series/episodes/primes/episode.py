#!/usr/bin/env python3
"""Pre-production renderer for the primes episode. Rendering is not run here."""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 82.0
FPS = 30
SEED = 20261223
N = 200000
BG = (9, 15, 30)
PANEL = (15, 25, 45)
INK = (242, 247, 255)
MUTED = (151, 170, 196)
GRID = (30, 46, 72)
CYAN = (74, 222, 221)
GOLD = (255, 202, 99)
CORAL = (255, 111, 126)
GREEN = (111, 226, 165)

SCENE_TIMES = ((0, 7), (7, 17), (17, 29), (29, 41), (41, 53), (53, 67), (67, 82))
SUBTITLES = (
    "素数，是随机的吗？",
    "筛掉倍数，留下素数。",
    "π(x)：数一数有多少素数。",
    "x/ln x 与 Li(x)。",
    "间隙 ÷ ln p。",
    "随机模型：e^(−t)。",
    "实验演示，不代替证明。",
)
NARRATIONS = (
    "素数越来越稀疏，真像随机撒在数轴上吗？",
    "筛掉素数的倍数，剩下就是素数。二、三之后都是奇数，所以间隙是偶数。",
    "把不超过 x 的素数个数记作 π(x)。它是一级一级的台阶，范围越大，台阶却越像一条光滑曲线。",
    "素数定理粗略估计为 x 除以 ln x；Li(x) 更贴近真实曲线。但视觉贴近不等于误差已被控制。",
    "相邻素数的距离叫间隙。除二到三外，间隙都是偶数；除以当地的 ln p，就能跨尺度比较。",
    "在小范围统计里，归一化间隙的直方图靠近指数曲线 e 的负 t 次方。这正是把素数当成独立随机点时，Cramér 模型给出的预测。",
    "但素数不是掷骰子掷出来的。图形相似只是数值证据，大间隙比例仍要靠严格定理。打开互动实验，换个范围看看。",
)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


@lru_cache(maxsize=32)
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    path = Path(r"C:\Windows\Fonts") / name
    return ImageFont.truetype(str(path), size)


F = {
    "title": font(78, True),
    "h2": font(52, True),
    "body": font(36),
    "small": font(28),
    "tiny": font(22),
    "number": font(96, True),
    "sub": font(42),
}


def background(section: str) -> Image.Image:
    image = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID, width=1)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID, width=1)
    draw.rectangle((0, 0, W, 930), fill=BG + (255,))
    draw.text((70, 34), "数学小白导览 · 数论 I", font=F["small"], fill=MUTED)
    draw.text((W - 70, 34), section, font=F["small"], fill=MUTED, anchor="ra")
    return image


def text(draw: ImageDraw.ImageDraw, xy, value: str, size: str = "body", color=INK, anchor=None) -> None:
    draw.text(xy, value, font=F[size], fill=color, anchor=anchor)


def subtitle(image: Image.Image, value: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(5, 9, 20, 255))
    draw.line((70, 930, W - 70, 930), fill=(43, 60, 90), width=2)
    draw.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=CYAN, width=4)
    text(draw, (W // 2, 1003), value, "sub", INK, "mm")


@lru_cache(maxsize=1)
def prime_data() -> tuple[tuple[int, ...], tuple[int, ...]]:
    sieve = bytearray(b"\x01") * (N + 1)
    sieve[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(N) + 1):
        if sieve[p]:
            start = p * p
            sieve[start:N + 1:p] = b"\x00" * (((N - start) // p) + 1)
    primes = tuple(i for i in range(2, N + 1) if sieve[i])
    counts = [0] * (N + 1)
    total = 0
    for i in range(N + 1):
        total += sieve[i]
        counts[i] = total
    return primes, tuple(counts)


def li_value(x: float) -> float:
    if x <= 2:
        return 0.0
    steps, total = 8, 0.0
    h = (x - 2.0) / steps
    total = 1.0 / math.log(2.0) + 1.0 / math.log(x)
    for k in range(1, steps):
        total += (4 if k % 2 else 2) / math.log(2.0 + k * h)
    return total * h / 3.0


def axes(draw: ImageDraw.ImageDraw, box, xmax: float, ymax: float, xlabel: str, ylabel: str = "") -> None:
    x, y, w, h = box
    draw.rectangle(box, outline=GRID, width=2)
    for i in range(1, 5):
        xx = x + w * i / 5
        draw.line((xx, y, xx, y + h), fill=GRID, width=1)
    for i in range(1, 4):
        yy = y + h * i / 4
        draw.line((x, yy, x + w, yy), fill=GRID, width=1)
    text(draw, (x + w / 2, y + h + 48), xlabel, "small", MUTED, "mm")
    if ylabel:
        text(draw, (x - 18, y + h / 2), ylabel, "small", MUTED, "rm")
    text(draw, (x, y + h + 12), "0", "tiny", MUTED, "ra")
    text(draw, (x + w, y + h + 12), f"{xmax:,.0f}", "tiny", MUTED, "ra")
    text(draw, (x - 10, y), f"{ymax:,.0f}", "tiny", MUTED, "ra")


def scene_hook(local: float, duration: float) -> Image.Image:
    image = background("问题")
    draw = ImageDraw.Draw(image)
    text(draw, (100, 170), "素数，", "title")
    text(draw, (100, 275), "是随机的吗？", "title", CYAN)
    text(draw, (105, 430), "越往后，空隙越大；", "h2", MUTED)
    text(draw, (105, 500), "但形状依然有规律。", "h2", MUTED)
    primes, _ = prime_data()
    visible = min(len(primes), 4 + int(ease(local / 4.8) * 150))
    x0, x1, y = 105, 1810, 745
    draw.line((x0, y, x1, y), fill=(62, 82, 112), width=3)
    for i, p in enumerate(primes[:visible]):
        x = x0 + (x1 - x0) * (i / 180)
        color = GOLD if i % 3 else CYAN
        radius = 5 + (i % 4)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
        if i and i % 11 == 0:
            prev = x0 + (x1 - x0) * ((i - 1) / 180)
            draw.line((prev, y - 34, x, y - 34), fill=CORAL, width=3)
    text(draw, (1810, 795), "相邻素数的间隙", "small", CORAL, "ra")
    return image


def scene_sieve(local: float, duration: float) -> Image.Image:
    image = background("筛法")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "划掉倍数，留下素数", "h2")
    x0, y0, cell = 95, 235, 66
    limit = 120
    _, counts = prime_data()
    stage = min(4, int(local / 2.1))
    active = set()
    for p in (2, 3, 5, 7)[:stage]:
        active.update(range(p * 2, limit + 1, p))
    for n in range(2, limit + 1):
        row, col = (n - 2) // 12, (n - 2) % 12
        x, y = x0 + col * cell, y0 + row * cell
        is_crossed = n in active
        is_prime = counts[n] > counts[n - 1]
        fill = PANEL
        outline = GRID
        color = MUTED
        if is_prime and stage == 4:
            fill, outline, color = (22, 58, 66), CYAN, CYAN
        elif is_crossed:
            color = (63, 78, 101)
        draw.rounded_rectangle((x, y, x + 54, y + 54), radius=7, fill=fill, outline=outline, width=2)
        text(draw, (x + 27, y + 27), str(n), "small", color, "mm")
        if is_crossed:
            draw.line((x + 10, y + 10, x + 44, y + 44), fill=(80, 62, 75), width=2)
    labels = ("2 的倍数", "3 的倍数", "5 的倍数", "7 的倍数", "素数")
    colors = (CORAL, GOLD, GREEN, CYAN, CYAN)
    for i, label in enumerate(labels):
        text(draw, (1040, 260 + i * 92), label, "h2" if i == stage else "body", colors[i])
    text(draw, (1040, 770), "2、3 之后全是奇数", "body", MUTED)
    text(draw, (1040, 825), "所以素数间隙为偶数", "body", MUTED)
    return image


def scene_count(local: float, duration: float) -> Image.Image:
    image = background("素数计数")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "π(x) 是一级一级的台阶", "h2")
    _, counts = prime_data()
    box = (120, 260, 1640, 500)
    xmax = N * ease(local / 9.0)
    xmax = max(1000.0, xmax)
    ymax = counts[min(N, int(xmax))] * 1.15
    axes(draw, box, xmax, ymax, "x", "π(x)")
    x, y, w, h = box
    points = []
    samples = 650
    for i in range(samples + 1):
        xx = xmax * i / samples
        count = counts[min(N, int(xx))]
        points.append((x + w * i / samples, y + h - h * count / ymax))
    draw.line(points, fill=CYAN, width=4, joint="curve")
    text(draw, (125, 815), f"N = {int(xmax):,}", "number", CYAN)
    text(draw, (125, 905), "有限视野里的“平滑”，来自尺度变化。", "small", MUTED)
    return image


def scene_compare(local: float, duration: float) -> Image.Image:
    image = background("两条近似")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "哪条线更贴近 π(x)？", "h2")
    primes, counts = prime_data()
    box = (120, 255, 1640, 510)
    xmax, ymax = 200000.0, counts[N] * 1.12
    axes(draw, box, xmax, ymax, "x", "计数")
    x, y, w, h = box

    def px(xx):
        return x + w * xx / xmax

    def py(yy):
        return y + h - h * yy / ymax

    step = max(1, N // 700)
    points = [(px(xx), py(counts[xx])) for xx in range(0, N + 1, step)]
    draw.line(points, fill=CYAN, width=4, joint="curve")
    reveal = ease(local / 3.0)
    rough = [(px(xx), py(xx / math.log(xx))) for xx in range(2, N + 1, 800)]
    if reveal > 0:
        draw.line(rough[:max(2, int(len(rough) * reveal))], fill=CORAL, width=4)
    reveal2 = ease((local - 3.0) / 3.0)
    li_points = [(px(xx), py(li_value(xx))) for xx in range(2, N + 1, 500)]
    if reveal2 > 0:
        draw.line(li_points[:max(2, int(len(li_points) * reveal2))], fill=GOLD, width=4)
    for i, (label, color) in enumerate((("π(x)", CYAN), ("x/ln x", CORAL), ("Li(x)", GOLD))):
        draw.line((1320, 220 + i * 42, 1370, 220 + i * 42), fill=color, width=5)
        text(draw, (1390, 220 + i * 42), label, "small", color, "lm")
    text(draw, (125, 815), "近似越精细，越需要分析工具。", "body", MUTED)
    text(draw, (125, 870), "本片展示图形，不证明误差界。", "small", MUTED)
    return image


def scene_gaps(local: float, duration: float) -> Image.Image:
    image = background("间隙")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "把间隙换成可比较的尺度", "h2")
    primes, _ = prime_data()
    selected = [p for p in primes if p < 240]
    x0, x1, y = 120, 1800, 470
    draw.line((x0, y, x1, y), fill=(62, 82, 112), width=3)
    for p in selected:
        x = x0 + (x1 - x0) * (p - 2) / 238
        draw.ellipse((x - 7, y - 7, x + 7, y + 7), fill=CYAN)
    highlight = min(len(selected) - 2, 10 + int(local / 1.4) * 3)
    for i in range(max(0, highlight - 7), highlight + 1):
        p, q = selected[i], selected[i + 1]
        xp = x0 + (x1 - x0) * (p - 2) / 238
        xq = x0 + (x1 - x0) * (q - 2) / 238
        gap = q - p
        yy = y - 90 - (i % 3) * 48
        draw.line((xp, yy, xq, yy), fill=GOLD, width=5)
        draw.line((xp, yy, xp, yy + 35), fill=GOLD, width=2)
        draw.line((xq, yy, xq, yy + 35), fill=GOLD, width=2)
        text(draw, ((xp + xq) / 2, yy - 16), f"{gap}", "small", GOLD, "mm")
    text(draw, (120, 660), "g = p(next) − p", "number", GOLD)
    text(draw, (120, 790), "t = g / ln p", "number", CYAN)
    text(draw, (120, 885), "除以当地的 ln p，才能跨尺度比较。", "small", MUTED)
    return image


@lru_cache(maxsize=1)
def gap_histogram() -> tuple[tuple[float, ...], int]:
    primes, _ = prime_data()
    bins = [0] * 36
    total = 0
    for p, q in zip(primes, primes[1:]):
        t = (q - p) / math.log(p)
        index = int(t * 6)
        if 0 <= index < 36:
            bins[index] += 1
            total += 1
    return tuple(count / total / (6 / 36) for count in bins), total


def scene_histogram(local: float, duration: float) -> Image.Image:
    image = background("随机模型")
    draw = ImageDraw.Draw(image)
    text(draw, (95, 125), "直方图靠近 e^(−t)，但不是证明", "h2")
    density, total = gap_histogram()
    box = (130, 265, 1620, 470)
    x, y, w, h = box
    axes(draw, box, 6, 1.05, "t = 间隙 / ln p", "密度")
    reveal = ease(local / 5.0)
    for i, value in enumerate(density):
        bh = h * value / 1.05 * reveal
        bx = x + w * i / 36 + 2
        draw.rectangle((bx, y + h - bh, bx + w / 36 - 4, y + h), fill=(31, 91, 101), outline=CYAN)
    points = []
    for i in range(241):
        t = 6 * i / 240
        points.append((x + w * t / 6, y + h - h * math.exp(-t) / 1.05))
    shown = max(2, int(len(points) * ease((local - 3.0) / 4.0)))
    draw.line(points[:shown], fill=GOLD, width=5)
    text(draw, (1450, 310), "e^(−t)", "h2", GOLD)
    text(draw, (130, 790), f"样本：{total:,} 个间隙", "body", MUTED)
    text(draw, (130, 845), "Cramér 模型把素数当作独立随机事件。", "body", MUTED)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = background("边界")
    draw = ImageDraw.Draw(image)
    text(draw, (110, 175), "相似，是线索；", "title")
    text(draw, (110, 285), "证明，要另走一步。", "title", GOLD)
    draw.rounded_rectangle((120, 445, 1800, 790), radius=16, fill=PANEL, outline=GRID, width=2)
    text(draw, (180, 500), "实验能看到", "h2", CYAN)
    text(draw, (180, 580), "有限范围内的计数、曲线与分布", "body", INK)
    text(draw, (180, 675), "实验不能替代", "h2", CORAL)
    text(draw, (180, 755), "素数定理、误差估计与大间隙定理", "body", INK)
    text(draw, (110, 850), "打开互动实验：素数与素数间隔", "body", MUTED)
    return image


SCENE_FUNCTIONS = (scene_hook, scene_sieve, scene_count, scene_compare, scene_gaps, scene_histogram, scene_outro)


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
        amount = ease((t - (end - transition)) / transition)
        next_start, next_end = SCENE_TIMES[index + 1]
        following = SCENE_FUNCTIONS[index + 1](0.0, next_end - next_start)
        image = Image.blend(image, following, amount)
    subtitle(image, SUBTITLES[index], t / DURATION)
    return image.convert("RGB")


EPISODE = {
    "id": "primes",
    "title": "素数像随机撒在数轴上吗？",
    "duration": DURATION,
    "seed": SEED,
    "scenes": [
        {"start": start, "end": end, "subtitle": SUBTITLES[i], "narration": NARRATIONS[i]}
        for i, (start, end) in enumerate(SCENE_TIMES)
    ],
    "render": render_frame,
}
