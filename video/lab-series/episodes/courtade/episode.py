#!/usr/bin/env python3
"""Deterministic pre-production renderer for the noisy-information episode."""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 84.0
N, ALPHA = 4, 0.2
BG = (10, 16, 36)
PANEL = (18, 26, 55)
INK = (245, 247, 255)
MUTED = (157, 171, 204)
GRID = (31, 44, 79)
CYAN = (75, 215, 226)
BLUE = (91, 157, 255)
GOLD = (255, 211, 100)
RED = (255, 99, 124)
GREEN = (91, 224, 171)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
FONTS = {
    "title": ImageFont.truetype(str(FONT_BOLD), 70),
    "h2": ImageFont.truetype(str(FONT_BOLD), 44),
    "body": ImageFont.truetype(str(FONT_REGULAR), 34),
    "small": ImageFont.truetype(str(FONT_REGULAR), 27),
    "tiny": ImageFont.truetype(str(FONT_REGULAR), 22),
    "number": ImageFont.truetype(str(FONT_BOLD), 90),
    "subtitle": ImageFont.truetype(str(FONT_REGULAR), 40),
}
SCENE_SPECS = (
    (0.0, 9.0, "X → f(X) → 噪声 → Y"),
    (9.0, 20.0, "I(U;V)=H(U)−H(U|V)"),
    (20.0, 32.0, "独裁者：I = 1−h(α)"),
    (32.0, 45.0, "n=4，α=0.2：独裁者 100%"),
    (45.0, 57.0, "2^16 个函数，8 个达到上限"),
    (57.0, 71.0, "高噪声：I ∝ W₁，多数表决 → 2/π"),
    (71.0, 84.0, "实验演示，不代替证明"),
)
NARRATIONS = json.loads(Path(__file__).with_name("voice").joinpath("lines.json").read_text(encoding="utf-8"))


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def ease(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


def background():
    image = Image.new("RGBA", (W, H), BG + (255,))
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, 930), fill=GRID, width=1)
    for y in range(0, 930, 80):
        draw.line((0, y, W, y), fill=GRID, width=1)
    draw.rectangle((55, 90, 1865, 835), outline=GRID, width=2)
    return image


def header(image, section):
    draw = ImageDraw.Draw(image)
    draw.text((65, 30), "数学小白导览", font=FONTS["small"], fill=MUTED)
    draw.text((W - 65, 30), section, font=FONTS["small"], fill=MUTED, anchor="ra")


def wrapped(draw, xy, text, font, fill, width, gap=12):
    x, y = xy
    lines, current = [], ""
    for char in text:
        if draw.textlength(current + char, font=font) > width and current:
            lines.append(current)
            current = char
        else:
            current += char
    if current:
        lines.append(current)
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += font.size + gap
    return y


def subtitle(image, text, progress):
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 930, W, H), fill=(5, 9, 24, 255))
    draw.line((65, 930, W - 65, 930), fill=GRID, width=3)
    draw.line((65, 930, 65 + (W - 130) * clamp(progress), 930), fill=CYAN, width=5)
    wrapped(draw, (110, 958), text, FONTS["subtitle"], INK, W - 220, 8)


def h2(p):
    if p <= 0 or p >= 1:
        return 0.0
    return -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def mutual(n, fn, alpha):
    size = 1 << n
    weights = [alpha ** d * (1 - alpha) ** (n - d) for d in range(n + 1)]
    ones = [x for x in range(size) if fn(x)]
    p1 = len(ones) / size
    if not ones or len(ones) == size:
        return 0.0
    result = 0.0
    for y in range(size):
        joint1 = sum(weights[(x ^ y).bit_count()] for x in ones) / size
        joint0 = 1 / size - joint1
        for joint, marginal in ((joint1, p1), (joint0, 1 - p1)):
            if joint > 1e-15:
                result += joint * math.log2(joint / (marginal / size))
    return result


PRESETS = (
    ("独裁者", lambda x: x & 1, CYAN),
    ("多数表决", lambda x: bin(x & 7).count("1") > 1, BLUE),
    ("前两个都为 1", lambda x: (x & 3) == 3, GOLD),
    ("全部奇偶", lambda x: bin(x).count("1") % 2, RED),
)
BOUND = 1 - h2(ALPHA)
MI_VALUES = tuple(mutual(N, fn, ALPHA) for _, fn, _ in PRESETS)
TOP_MASKS = []
for _i in range(4):
    _mask = sum(1 << x for x in range(16) if (x >> _i) & 1)
    TOP_MASKS.extend((_mask, 65535 ^ _mask))
TOP_TILES = tuple((mask // 256) % 256 for mask in TOP_MASKS)


def arrow(draw, start, end, color, width=6):
    draw.line((start, end), fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    left = (end[0] - 24 * math.cos(angle - 0.45), end[1] - 24 * math.sin(angle - 0.45))
    right = (end[0] - 24 * math.cos(angle + 0.45), end[1] - 24 * math.sin(angle + 0.45))
    draw.polygon((end, left, right), fill=color)


def scene_hook(local, duration):
    image = background()
    header(image, "噪声里的信息")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "一句话，怎样才能抗住噪声？", font=FONTS["title"], fill=INK)
    for i in range(4):
        x = 130 + i * 105
        draw.rounded_rectangle((x, 350, x + 78, 428), radius=8, fill=BLUE if i % 2 else CYAN)
        draw.text((x + 39, 389), "01"[(i + int(local)) % 2], font=FONTS["h2"], fill=BG, anchor="mm")
    arrow(draw, (550, 389), (760, 389), MUTED)
    draw.ellipse((790, 310, 950, 470), fill=PANEL, outline=GOLD, width=5)
    draw.text((870, 390), "f", font=FONTS["number"], fill=GOLD, anchor="mm")
    arrow(draw, (970, 389), (1130, 389), MUTED)
    draw.rounded_rectangle((1150, 335, 1240, 445), radius=8, fill=GREEN)
    draw.text((1195, 390), "1", font=FONTS["number"], fill=BG, anchor="mm")
    for i in range(7):
        x = 1300 + i * 60
        draw.line((x, 350 + (i % 3) * 25, x + 35, 430 - (i % 2) * 35), fill=RED if (i + int(local * 2)) % 3 == 0 else GRID, width=4)
    arrow(draw, (1740, 389), (1810, 389), RED)
    draw.text((960, 610), "压缩成一个比特", font=FONTS["h2"], fill=MUTED, anchor="mm")
    draw.text((960, 710), "噪声之后，还剩多少信息？", font=FONTS["h2"], fill=INK, anchor="mm")
    return image


def scene_information(local, duration):
    image = background()
    header(image, "互信息")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "不确定性，减少了多少？", font=FONTS["title"], fill=INK)
    draw.text((120, 300), "I(U;V) = H(U) − H(U|V)", font=FONTS["number"], fill=CYAN)
    draw.rounded_rectangle((150, 510, 1050, 620), radius=8, fill=PANEL, outline=GRID, width=3)
    draw.rectangle((150, 510, 1050, 620), fill=BLUE)
    draw.text((600, 565), "原来的不确定 H(U)", font=FONTS["body"], fill=BG, anchor="mm")
    draw.rounded_rectangle((150, 670, 1050, 780), radius=8, fill=PANEL, outline=GRID, width=3)
    draw.rectangle((150, 670, 1050, 780), fill=CYAN)
    draw.text((600, 725), "知道 V 后仍剩 H(U|V)", font=FONTS["body"], fill=BG, anchor="mm")
    draw.text((1200, 450), "减少的部分", font=FONTS["h2"], fill=GREEN)
    draw.text((1200, 540), "= 互信息", font=FONTS["number"], fill=GREEN)
    draw.text((1200, 690), "单位：比特", font=FONTS["body"], fill=MUTED)
    return image


def scene_dictator(local, duration):
    image = background()
    header(image, "独裁者")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "只看第一个比特", font=FONTS["title"], fill=INK)
    for i in range(4):
        x = 140 + i * 150
        color = GOLD if i == 0 else GRID
        draw.rounded_rectangle((x, 330, x + 110, 440), radius=8, fill=color)
        draw.text((x + 55, 385), f"x{i+1}", font=FONTS["h2"], fill=BG if i == 0 else MUTED, anchor="mm")
    arrow(draw, (195, 460), (195, 600), GOLD)
    draw.text((140, 650), "独裁者", font=FONTS["body"], fill=GOLD)
    draw.line((530, 360, 1660, 360), fill=GRID, width=4)
    for i in range(11):
        x = 560 + i * 100
        flipped = i == 7
        draw.ellipse((x - 22, 338, x + 22, 382), fill=RED if flipped else CYAN)
        if flipped:
            draw.text((x, 305), "翻转 α", font=FONTS["small"], fill=RED, anchor="ms")
    draw.text((990, 480), "二元对称信道", font=FONTS["h2"], fill=MUTED, anchor="mm")
    draw.text((990, 610), "I = 1 − h(α)", font=FONTS["number"], fill=GREEN, anchor="mm")
    draw.text((990, 740), f"α = 0.2  →  {BOUND:.4f} 比特", font=FONTS["body"], fill=INK, anchor="mm")
    return image


def scene_bars(local, duration):
    image = background()
    header(image, "精确比较")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "谁保留得最多？", font=FONTS["title"], fill=INK)
    x0, y0, width, height = 160, 295, 1450, 425
    draw.line((x0, y0 + height, x0 + width, y0 + height), fill=MUTED, width=3)
    draw.line((x0, y0, x0, y0 + height), fill=MUTED, width=3)
    for k, ((name, _, color), value) in enumerate(zip(PRESETS, MI_VALUES)):
        x = 260 + k * 340
        ratio = value / BOUND
        shown = ease((local - k * 0.5) / 2.0)
        h = height * ratio * shown
        draw.rectangle((x, y0 + height - h, x + 190, y0 + height), fill=color)
        draw.text((x + 95, y0 + height - h - 22), f"{100*ratio:.1f}%", font=FONTS["h2"], fill=color, anchor="ms")
        draw.text((x + 95, y0 + height + 35), name, font=FONTS["small"], fill=INK, anchor="ma")
        draw.text((x + 95, y0 + height + 80), f"{value:.4f} bit", font=FONTS["tiny"], fill=MUTED, anchor="ma")
    draw.text((1810, 175), "n = 4，α = 0.2", font=FONTS["body"], fill=MUTED, anchor="ra")
    return image


def scene_exhaustive(local, duration):
    image = background()
    header(image, "有限穷举")
    draw = ImageDraw.Draw(image)
    draw.text((100, 130), "2^16 个真值表，全部算过", font=FONTS["title"], fill=INK)
    x0, y0, cell = 170, 260, 34
    scan = int(local / 1.8 * 256)
    for index in range(256):
        x = x0 + (index % 16) * cell
        y = y0 + (index // 16) * cell
        top = index in TOP_TILES
        scanned = index < scan
        fill = GOLD if top and scanned else CYAN if scanned else PANEL
        draw.rectangle((x + 2, y + 2, x + cell - 2, y + cell - 2), fill=fill, outline=GRID)
    draw.text((170, 830), "每格代表 256 个函数", font=FONTS["small"], fill=MUTED)
    draw.text((850, 310), "65,536", font=FONTS["number"], fill=CYAN)
    draw.text((850, 430), "个布尔函数", font=FONTS["h2"], fill=INK)
    draw.text((850, 570), "8", font=FONTS["number"], fill=GOLD)
    draw.text((1000, 585), "个达到上限", font=FONTS["h2"], fill=GOLD)
    wrapped(draw, (850, 690), "4 个坐标独裁者 + 4 个取反；常数函数互信息为 0。", FONTS["body"], MUTED, 850)
    return image


def scene_fourier(local, duration):
    image = background()
    header(image, "高噪声直觉")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "噪声越大，复杂越吃亏", font=FONTS["title"], fill=INK)
    x0, y0, x1, y1 = 140, 300, 1030, 760
    draw.line((x0, y1, x1, y1), fill=MUTED, width=2)
    draw.line((x0, y0, x0, y1), fill=MUTED, width=2)
    limit = 2 / math.pi
    draw.line((x0, y1 - (y1 - y0) * limit, x1, y1 - (y1 - y0) * limit), fill=GOLD, width=3)
    draw.text((x1, y1 - (y1 - y0) * limit - 20), "2/π ≈ 0.637", font=FONTS["small"], fill=GOLD, anchor="rs")
    for n, color in ((3, BLUE), (5, CYAN), (7, GREEN)):
        value = {3: 3 / 4, 5: 45 / 64, 7: 7 * (20 / 64) ** 2}[n]
        y = y1 - (y1 - y0) * value
        draw.line((x0 + 130 * (n - 3) / 2, y, x0 + 130 * (n - 1) / 2, y), fill=color, width=6)
        draw.text((x0 + 130 * (n - 3) / 2, y - 30), f"n={n}", font=FONTS["small"], fill=color)
    draw.text((1120, 330), "I ≈ ρ² W₁ / (2 ln 2)", font=FONTS["number"], fill=CYAN)
    wrapped(draw, (1120, 490), "W₁ 是函数与各个输入比特的一阶相关权重。", FONTS["body"], MUTED, 620)
    wrapped(draw, (1120, 640), "复杂规则把权重摊开，独裁者把全部权重集中在一个坐标。", FONTS["body"], GREEN, 620)
    return image


def scene_outro(local, duration):
    image = background()
    header(image, "猜想与证明")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "穷举四位，不是证明所有位数", font=FONTS["title"], fill=INK)
    draw.rounded_rectangle((130, 300, 830, 720), radius=8, fill=PANEL, outline=CYAN, width=4)
    draw.text((480, 380), "有限计算", font=FONTS["number"], fill=CYAN, anchor="mm")
    draw.text((480, 500), "n = 3, 4", font=FONTS["h2"], fill=INK, anchor="mm")
    draw.text((480, 610), "支持猜想", font=FONTS["body"], fill=MUTED, anchor="mm")
    arrow(draw, (850, 510), (1050, 510), GOLD, 8)
    draw.text((1400, 390), "一般 n", font=FONTS["number"], fill=GOLD, anchor="mm")
    draw.text((1400, 510), "仍需要证明", font=FONTS["h2"], fill=INK, anchor="mm")
    draw.text((1400, 630), "?", font=FONTS["number"], fill=RED, anchor="mm")
    draw.text((960, 790), "打开互动实验：噪声里的信息", font=FONTS["body"], fill=GREEN, anchor="mm")
    return image


SCENE_RENDERERS = (scene_hook, scene_information, scene_dictator, scene_bars, scene_exhaustive, scene_fourier, scene_outro)


def render_frame(time_seconds):
    t = clamp(time_seconds, 0.0, DURATION - 1 / 30)
    index = next((i for i, (_, end, _) in enumerate(SCENE_SPECS) if t < end), len(SCENE_SPECS) - 1)
    start, end, text = SCENE_SPECS[index]
    image = SCENE_RENDERERS[index](t - start, end - start)
    if index < len(SCENE_RENDERERS) - 1 and t > end - 0.4:
        amount = ease((t - (end - 0.4)) / 0.4)
        next_start, next_end, _ = SCENE_SPECS[index + 1]
        image = Image.blend(image, SCENE_RENDERERS[index + 1](0.0, next_end - next_start), amount)
    subtitle(image, text, t / DURATION)
    return image.convert("RGB")


EPISODE = {
    "id": "courtade",
    "title": "一句话，怎样才能抗住噪声？",
    "duration": DURATION,
    "scenes": [{"start": start, "end": end, "subtitle": text, "narration": NARRATIONS[i]}
               for i, (start, end, text) in enumerate(SCENE_SPECS)],
    "render": render_frame,
}
