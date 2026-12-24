#!/usr/bin/env python3
"""Deterministic pre-production renderer for the subset-sum episode."""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
DURATION = 84.0
VALUES = (3, 5, 8, 11, 17, 23, 29, 31)
TARGET = 44
BG = (11, 16, 35)
PANEL = (18, 26, 54)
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
    (0.0, 9.0, "子集和：Σ aᵢ = T"),
    (9.0, 19.0, "暴力：2ⁿ"),
    (19.0, 31.0, "两半：各 2^(n/2) 个和"),
    (31.0, 44.0, "x + y = T，两头往中间夹"),
    (44.0, 57.0, "27 + 17 = 44"),
    (57.0, 71.0, "2^(n/2) 时间 vs O(nT) 伪多项式"),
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


def subset_sums(values):
    rows = [(0, 0)]
    for i, value in enumerate(values):
        rows += [(total + value, mask | (1 << i)) for total, mask in rows[:]]
    return sorted(rows)


LEFT = subset_sums(VALUES[:4])
RIGHT = subset_sums(VALUES[4:])


def pointer_trace():
    i, j, trace = 0, len(RIGHT) - 1, []
    while i < len(LEFT) and j >= 0:
        total = LEFT[i][0] + RIGHT[j][0]
        trace.append((i, j, total))
        if total == TARGET:
            break
        if total < TARGET:
            i += 1
        else:
            j -= 1
    return trace


TRACE = pointer_trace()


def draw_values(draw, selected=(), y=310):
    total_width = len(VALUES) * 170
    x0 = (W - total_width) / 2 + 30
    for i, value in enumerate(VALUES):
        x = x0 + i * 170
        fill = CYAN if i in selected else PANEL
        outline = GREEN if i in selected else GRID
        draw.rounded_rectangle((x, y, x + 145, y + 100), radius=8, fill=fill, outline=outline, width=4)
        draw.text((x + 72, y + 50), str(value), font=FONTS["h2"], fill=BG if i in selected else INK, anchor="mm")
        draw.text((x + 72, y + 130), f"a{i+1}", font=FONTS["tiny"], fill=MUTED, anchor="mm")


def draw_sum_table(draw, rows, x, y, width=430, row_height=34, pointer=None):
    draw.rounded_rectangle((x - 20, y - 55, x + width + 20, y + len(rows) * row_height + 25), radius=8, fill=PANEL, outline=GRID, width=2)
    for i, (total, mask) in enumerate(rows):
        yy = y + i * row_height
        fill = GOLD if pointer == i else (24, 34, 62)
        draw.rectangle((x, yy, x + width, yy + row_height - 2), fill=fill)
        draw.text((x + 18, yy + row_height / 2), f"{total:2d}", font=FONTS["small"], fill=BG if pointer == i else INK, anchor="lm")
        draw.text((x + width - 18, yy + row_height / 2), f"{mask:04b}", font=FONTS["tiny"], fill=BG if pointer == i else MUTED, anchor="rm")


def scene_hook(local, duration):
    image = background()
    header(image, "子集和：折半相遇")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "挑出一些数，正好凑成目标", font=FONTS["title"], fill=INK)
    draw_values(draw, range(8) if local > 5 else range(min(8, int(local) + 1)), y=380)
    draw.rounded_rectangle((1500, 145, 1760, 285), radius=8, fill=GOLD)
    draw.text((1630, 190), "目标 T", font=FONTS["body"], fill=BG, anchor="mm")
    draw.text((1630, 245), "44", font=FONTS["number"], fill=BG, anchor="mm")
    draw.text((110, 640), "Σ aᵢ = T", font=FONTS["number"], fill=CYAN)
    wrapped(draw, (110, 755), "每个数只能选一次。", FONTS["small"], MUTED, 1000)
    return image


def scene_brute(local, duration):
    image = background()
    header(image, "暴力枚举")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "每个数，都有选或不选", font=FONTS["title"], fill=INK)
    cx, cy = 960, 510
    levels = 9
    for level in range(levels):
        y = 275 + level * 55
        count = 1 << level
        label = count if count < 20 else f"2^{level}"
        draw.text((170, y), str(label), font=FONTS["small"], fill=CYAN if level <= 8 else MUTED, anchor="lm")
        if level < 4:
            for k in range(count):
                x = cx - count * 75 + k * 150 + 75
                draw.line((cx, y - 55, x, y), fill=GRID, width=2)
                draw.ellipse((x - 18, y - 18, x + 18, y + 18), fill=BLUE if level % 2 else CYAN)
        else:
            length = min(1000, count * 2)
            draw.rectangle((cx - 500, y - 8, cx - 500 + length, y + 8), fill=CYAN if level < 8 else GOLD)
    draw.text((1380, 360), "8 个数", font=FONTS["h2"], fill=INK)
    draw.text((1380, 435), "256 种", font=FONTS["number"], fill=CYAN)
    draw.text((1380, 580), "40 个数", font=FONTS["h2"], fill=INK)
    draw.text((1380, 655), "≈ 10^12", font=FONTS["number"], fill=RED)
    return image


def scene_split(local, duration):
    image = background()
    header(image, "折半")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "把八个数拆成两组", font=FONTS["title"], fill=INK)
    for i, value in enumerate(VALUES):
        x = 130 + i * 205
        color = CYAN if i < 4 else GOLD
        draw.rounded_rectangle((x, 280, x + 170, 390), radius=8, fill=color)
        draw.text((x + 85, 335), str(value), font=FONTS["number"], fill=BG, anchor="mm")
    draw.line((960, 245, 960, 710), fill=INK, width=5)
    draw.text((545, 440), "左半 4 个数", font=FONTS["h2"], fill=CYAN, anchor="mm")
    draw.text((1370, 440), "右半 4 个数", font=FONTS["h2"], fill=GOLD, anchor="mm")
    for side_x, color in ((300, CYAN), (1110, GOLD)):
        for i in range(16):
            x = side_x + (i % 4) * 115
            y = 530 + (i // 4) * 45
            draw.ellipse((x, y, x + 24, y + 24), fill=color)
        draw.text((side_x + 180, 735), "16 个子集和", font=FONTS["body"], fill=color, anchor="mm")
    return image


def scene_pointers(local, duration):
    image = background()
    header(image, "双指针")
    draw = ImageDraw.Draw(image)
    draw.text((100, 120), "排序以后，两头往中间夹", font=FONTS["title"], fill=INK)
    step = min(len(TRACE) - 1, int(local / 2.0))
    i, j, total = TRACE[step]
    draw_sum_table(draw, LEFT, 200, 280, pointer=i)
    draw_sum_table(draw, RIGHT, 1160, 280, pointer=j)
    draw.text((895, 370), f"{LEFT[i][0]} + {RIGHT[j][0]}", font=FONTS["number"], fill=GOLD, anchor="mm")
    draw.text((895, 475), f"= {total}", font=FONTS["number"], fill=GREEN if total == TARGET else RED, anchor="mm")
    message = "太小：左指针右移" if total < TARGET else "太大：右指针左移" if total > TARGET else "命中目标"
    draw.text((895, 620), message, font=FONTS["h2"], fill=GREEN if total == TARGET else MUTED, anchor="mm")
    return image


def scene_solution(local, duration):
    image = background()
    header(image, "找到可行解")
    draw = ImageDraw.Draw(image)
    draw.text((100, 140), "27 与 17，正好相遇", font=FONTS["title"], fill=INK)
    draw_values(draw, (0, 1, 2, 3, 4))
    draw.text((470, 535), "3 + 5 + 8 + 11 = 27", font=FONTS["h2"], fill=CYAN, anchor="mm")
    draw.text((1360, 535), "17 = 17", font=FONTS["h2"], fill=GOLD, anchor="mm")
    draw.text((960, 665), "27 + 17 = 44", font=FONTS["number"], fill=GREEN, anchor="mm")
    if local > 5:
        draw.text((960, 785), "子集证书核对通过", font=FONTS["body"], fill=MUTED, anchor="mm")
    return image


def scene_complexity(local, duration):
    image = background()
    header(image, "复杂度与内存")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "每种办法，用自己的尺度", font=FONTS["title"], fill=INK)
    curves = (("暴力 2^n", RED, lambda n: n / 2), ("折半 2^(n/2)", CYAN, lambda n: n / 4),
              ("DP nT（T≈2^b）", GOLD, lambda n: (n + 10) / 2))
    for k, (name, color, fn) in enumerate(curves):
        y = 300 + k * 155
        draw.text((120, y), name, font=FONTS["h2"], fill=color)
        points = []
        for i in range(101):
            x = 650 + i * 10
            yy = y + 90 - fn(i / 5) / 20 * 90
            points.append((x, yy))
        shown = max(2, int(len(points) * ease(local / 5.0)))
        draw.line(points[:shown], fill=color, width=5)
    wrapped(draw, (120, 770), "折半相遇省时间，却要存两张指数大的表；DP 看 T 的数值，位数一大也会失控。", FONTS["body"], MUTED, 1500)
    return image


def scene_outro(local, duration):
    image = background()
    header(image, "实现边界")
    draw = ImageDraw.Draw(image)
    draw.text((100, 135), "曲线，不等于算法", font=FONTS["title"], fill=INK)
    x0, y0, x1, y1 = 120, 280, 1050, 760
    draw.line((x0, y1, x1, y1), fill=MUTED, width=2)
    draw.line((x0, y0, x0, y1), fill=MUTED, width=2)
    for label, color, dashed in (("2^(n/2)：已实现", CYAN, False), ("2^(0.49n)：未实现", MUTED, True)):
        points = []
        for i in range(101):
            n = i / 5
            exponent = n / 2 if not dashed else 0.49 * n
            x = x0 + (x1 - x0) * i / 100
            y = y1 - (y1 - y0) * (exponent / 20)
            points.append((x, y))
        if dashed:
            for i in range(0, len(points) - 1, 4):
                draw.line((points[i], points[min(i + 2, len(points) - 1)]), fill=color, width=3)
        else:
            draw.line(points, fill=color, width=5)
        draw.text((1120, 390 if not dashed else 490), label, font=FONTS["body"], fill=color)
    wrapped(draw, (1120, 610), "本片只执行经典折半相遇。新的指数宣称需要独立证明与可复现实验。", FONTS["body"], MUTED, 620)
    return image


SCENE_RENDERERS = (scene_hook, scene_brute, scene_split, scene_pointers, scene_solution, scene_complexity, scene_outro)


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
    "id": "subsetsum",
    "title": "为什么把问题折半，就快得多？",
    "duration": DURATION,
    "scenes": [{"start": start, "end": end, "subtitle": text, "narration": NARRATIONS[i]}
               for i, (start, end, text) in enumerate(SCENE_SPECS)],
    "render": render_frame,
}
