#!/usr/bin/env python3
"""Deterministic pre-production renderer for the AP-free-set episode."""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 84.0
BG = (10, 15, 35)
PANEL = (17, 25, 53)
INK = (245, 247, 255)
MUTED = (157, 171, 204)
GRID = (31, 44, 78)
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
    (0.0, 9.0, "怎样挑，才没有三项等差？"),
    (9.0, 19.0, "a，a+d，a+2d"),
    (19.0, 31.0, "贪心：能放就放"),
    (31.0, 43.0, "a−1 的三进制只含 0、1"),
    (43.0, 56.0, "x+z=2y，逐位迫使 x=y=z"),
    (56.0, 70.0, "密度 ≈ N^(−0.369)"),
    (70.0, 84.0, "实验演示，不代替证明"),
)
NARRATIONS = json.loads(Path(__file__).with_name("voice").joinpath("lines.json").read_text(encoding="utf-8"))
N = 30
GREEDY = []
for _x in range(1, N + 1):
    _trial = GREEDY + [_x]
    if not any(_trial[i] + _trial[k] == 2 * _trial[j]
               for i in range(len(_trial)) for j in range(i + 1, len(_trial))
               for k in range(j + 1, len(_trial))):
        GREEDY.append(_x)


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


def ternary(value):
    if value == 0:
        return "0"
    digits = ""
    while value:
        digits = str(value % 3) + digits
        value //= 3
    return digits


def count_prefix(n):
    values = [0]
    power = 1
    while power < n:
        values += [value + power for value in values[:]]
        power *= 3
    return sum(value < n for value in values)


DENSITY_POINTS = tuple(
    (0.5 + 5.5 * i / 180, count_prefix(int(10 ** (0.5 + 5.5 * i / 180))))
    for i in range(181)
)


def number_x(value, left=110, right=1810, y=470):
    return left + (right - left) * (value - 1) / (N - 1), y


def draw_axis(draw, selected, active=None, y=470):
    draw.line((100, y, 1820, y), fill=MUTED, width=3)
    for value in range(1, N + 1):
        x = number_x(value, y=y)[0]
        fill = CYAN if value in selected else PANEL
        outline = GOLD if value == active else GRID
        draw.rounded_rectangle((x - 23, y - 30, x + 23, y + 30), radius=6, fill=fill, outline=outline, width=3)
        draw.text((x, y), str(value), font=FONTS["tiny"], fill=BG if value in selected else MUTED, anchor="mm")


def arc(draw, a, b, c, y=430, color=RED, width=4):
    xa = number_x(a, y=y)[0]
    xb = number_x(b, y=y)[0]
    xc = number_x(c, y=y)[0]
    radius = (xc - xa) / 2
    draw.arc(((xa + xc) / 2 - radius, y - radius, (xa + xc) / 2 + radius, y + radius), 180, 360, fill=color, width=width)
    for x in (xa, xb, xc):
        draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=color)


def scene_hook(local, duration):
    image = background()
    header(image, "没有三项等差数列的集合")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "怎样挑，才没有三项等差？", font=FONTS["title"], fill=INK)
    count = min(len(GREEDY), int(local / 1.3) + 1)
    selected = set(GREEDY[:count])
    draw_axis(draw, selected, GREEDY[count - 1])
    if 3 in selected:
        arc(draw, 1, 2, 3)
    draw.text((100, 610), f"已选 {count} 个", font=FONTS["number"], fill=CYAN)
    wrapped(draw, (100, 735), "三个数等间距，就犯规。", FONTS["small"], MUTED, 1000)
    return image


def scene_definition(local, duration):
    image = background()
    header(image, "三项等差数列")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "等间距，就是三项等差", font=FONTS["title"], fill=INK)
    draw.text((110, 255), "a + (a+2d) = 2(a+d)", font=FONTS["number"], fill=GOLD)
    d = 1 + int(local / 2.5) % 4
    a = 2 + int(local / 2.5) % 3
    b, c = a + d, a + 2 * d
    draw.line((160, 555, 1760, 555), fill=MUTED, width=3)
    for value, color in ((a, CYAN), (b, BLUE), (c, GREEN)):
        x = 260 + (value - a) * 470
        draw.ellipse((x - 34, 521, x + 34, 589), fill=color, outline=INK, width=3)
        draw.text((x, 555), str(value), font=FONTS["small"], fill=BG, anchor="mm")
        draw.text((x, 630), "a" if value == a else "a+d" if value == b else "a+2d", font=FONTS["h2"], fill=color, anchor="mm")
    draw.line((260, 690, 1200, 690), fill=GOLD, width=4)
    draw.text((730, 710), "公差 d", font=FONTS["small"], fill=GOLD, anchor="ma")
    return image


def scene_greedy(local, duration):
    image = background()
    header(image, "贪心扫描")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "从小到大，能放就放", font=FONTS["title"], fill=INK)
    active = min(N, int(local / 2.0) + 1)
    selected = {x for x in GREEDY if x <= active}
    draw_axis(draw, selected, active)
    if active == 3:
        arc(draw, 1, 2, 3)
        draw.text((100, 610), "跳过 3：1，2，3 已经等差", font=FONTS["h2"], fill=RED)
    else:
        draw.text((100, 610), f"扫描到 {active}", font=FONTS["number"], fill=CYAN)
        draw.text((100, 735), f"当前保留 {len(selected)} 个", font=FONTS["h2"], fill=INK)
    return image


def scene_ternary(local, duration):
    image = background()
    header(image, "三进制模式")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "减一，再换成三进制", font=FONTS["title"], fill=INK)
    draw.text((110, 245), "十进制 a", font=FONTS["h2"], fill=MUTED)
    draw.text((950, 245), "(a−1) 的三进制", font=FONTS["h2"], fill=CYAN)
    visible = min(10, int(local / 1.6) + 1)
    for i, value in enumerate(GREEDY[:visible]):
        y = 325 + i * 45
        draw.text((150, y), str(value), font=FONTS["body"], fill=INK)
        draw.text((480, y), "−1  →", font=FONTS["small"], fill=MUTED)
        digits = ternary(value - 1)
        for j, char in enumerate(digits):
            fill = GOLD if char == "1" else BLUE
            draw.rounded_rectangle((970 + j * 52, y - 4, 1012 + j * 52, y + 38), radius=5, fill=fill)
            draw.text((991 + j * 52, y + 17), char, font=FONTS["small"], fill=BG, anchor="mm")
    return image


def scene_proof(local, duration):
    image = background()
    header(image, "为什么没有等差")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "没有进位，就没有空子可钻", font=FONTS["title"], fill=INK)
    draw.text((110, 245), "x + z = 2y", font=FONTS["number"], fill=GOLD)
    digits = ("1", "0", "1")
    other = ("0", "1", "1")
    for i, (a, b) in enumerate(zip(digits, other)):
        x = 170 + i * 260
        phase = ease((local - i * 0.9) / 1.0)
        draw.rounded_rectangle((x, 420, x + 190, 670), radius=8, fill=PANEL, outline=GRID, width=2)
        draw.text((x + 95, 465), f"第 {i+1} 位", font=FONTS["small"], fill=MUTED, anchor="mm")
        draw.text((x + 95, 530), a, font=FONTS["number"], fill=CYAN, anchor="mm")
        draw.text((x + 95, 590), "+ " + b, font=FONTS["h2"], fill=BLUE, anchor="mm")
        if phase > 0.4:
            draw.text((x + 95, 640), f"= {int(a)+int(b)}", font=FONTS["h2"], fill=GREEN, anchor="mm")
    wrapped(draw, (1040, 405), "左边每位只能是 0、1、2；右边 2y 每位只能是 0 或 2。", FONTS["body"], MUTED, 700)
    wrapped(draw, (1040, 585), "逐位相等，只能让 x、y、z 的每一位都相同。", FONTS["body"], GREEN, 700)
    return image


def scene_density(local, duration):
    image = background()
    header(image, "密度")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "数轴越长，集合越稀", font=FONTS["title"], fill=INK)
    x0, y0, x1, y1 = 130, 285, 1030, 770
    draw.line((x0, y1, x1, y1), fill=MUTED, width=2)
    draw.line((x0, y0, x0, y1), fill=MUTED, width=2)
    points = []
    for i, (log_n, count) in enumerate(DENSITY_POINTS):
        density = count / int(10 ** log_n)
        px = x0 + (x1 - x0) * i / 180
        py = y1 - (y1 - y0) * (math.log10(density) + 2.7) / 2.8
        points.append((px, py))
    shown = max(2, int(len(points) * ease(local / 5.0)))
    draw.line(points[:shown], fill=CYAN, width=5)
    reference = []
    for i in range(181):
        log_n = 0.5 + 5.5 * i / 180
        log_density = -0.36907 * log_n - 0.05
        px = x0 + (x1 - x0) * i / 180
        py = y1 - (y1 - y0) * (log_density + 2.7) / 2.8
        reference.append((px, py))
    draw.line(reference, fill=GOLD, width=3)
    draw.text((130, 215), "密度（对数）", font=FONTS["small"], fill=MUTED)
    draw.text((1030, 790), "N（对数）", font=FONTS["small"], fill=MUTED, anchor="ra")
    draw.text((1120, 330), "≈ N^(−0.369)", font=FONTS["number"], fill=GOLD)
    wrapped(draw, (1120, 490), "三进制 0/1 构造的密度趋近于零。", FONTS["body"], MUTED, 620)
    wrapped(draw, (1120, 620), "但“趋近于零”不等于“已经最大”。", FONTS["body"], GREEN, 620)
    return image


def scene_outro(local, duration):
    image = background()
    header(image, "Roth 定理")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "另一半边界", font=FONTS["title"], fill=INK)
    draw.text((110, 255), "r₃(N) = o(N)", font=FONTS["number"], fill=CYAN)
    wrapped(draw, (110, 420), "任何正密度集合，都必含三项等差数列。", FONTS["h2"], INK, 1450)
    for i in range(24):
        x = 140 + i * 66
        color = CYAN if i % 3 else GOLD
        height = 60 + (i * 37 % 160)
        draw.rectangle((x, 740 - height, x + 36, 740), fill=color)
    arc(draw, 4, 10, 16, y=570, color=RED, width=6)
    wrapped(draw, (110, 790), "有限演示帮助发现构造；一般结论必须靠证明。", FONTS["small"], MUTED, 1500)
    return image


SCENE_RENDERERS = (scene_hook, scene_definition, scene_greedy, scene_ternary, scene_proof, scene_density, scene_outro)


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
    "id": "ap3",
    "title": "怎样选数，才能躲开三项等差？",
    "duration": DURATION,
    "scenes": [{"start": start, "end": end, "subtitle": text, "narration": NARRATIONS[i]}
               for i, (start, end, text) in enumerate(SCENE_SPECS)],
    "render": render_frame,
}
