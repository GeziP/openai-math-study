#!/usr/bin/env python3
"""Preproduction renderer for the Strassen matrix-multiplication episode."""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H, FPS, DURATION, SEED = 1920, 1080, 30, 80.0, 107
BG = (8, 12, 34)
PANEL = (15, 23, 52)
INK = (242, 245, 255)
MUTED = (151, 163, 196)
GRID = (31, 42, 78)
CYAN = (72, 220, 220)
GOLD = (255, 209, 102)
CORAL = (255, 112, 128)
GREEN = (126, 224, 151)
VIOLET = (177, 145, 255)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")


def font(size: int, bold: bool = False):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), size)


F = {name: font(size, bold) for name, size, bold in (
    ("title", 72, True), ("h2", 46, True), ("body", 32, False),
    ("small", 25, False), ("sub", 40, False), ("num", 84, True),
)}


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def background(section):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 80):
        d.line((x, 0, x, 930), fill=GRID)
    for y in range(0, 930, 80):
        d.line((0, y, W, y), fill=GRID)
    d.rectangle((0, 930, W, H), fill=(5, 8, 23))
    d.text((70, 30), "数学小白导览", font=F["small"], fill=MUTED)
    d.text((W - 70, 30), section, font=F["small"], fill=MUTED, anchor="ra")
    return im


def text(d, xy, s, size="body", fill=INK, anchor=None):
    d.text(xy, s, font=F[size], fill=fill, anchor=anchor)


def wrap(d, s, max_width, size="body"):
    lines, current = [], ""
    for ch in s:
        trial = current + ch
        if d.textlength(trial, font=F[size]) > max_width and current:
            lines.append(current)
            current = ch
        else:
            current = trial
    if current:
        lines.append(current)
    return lines[:2]


def subtitle(im, s, progress):
    d = ImageDraw.Draw(im)
    d.line((70, 930, W - 70, 930), fill=(48, 60, 100), width=2)
    d.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=CYAN, width=4)
    lines = wrap(d, s, W - 180, "sub")
    y = 960 + (110 - len(lines) * 50) // 2
    for line in lines:
        text(d, (W // 2, y), line, "sub", INK, "ma")
        y += 50


def matrix(im, x, y, cell, values, title, color=CYAN, highlights=()):
    d = ImageDraw.Draw(im)
    text(d, (x + cell, y - 48), title, "h2", color, "ma")
    for r in range(2):
        for c in range(2):
            box = (x + c * cell, y + r * cell, x + (c + 1) * cell, y + (r + 1) * cell)
            fill = color if (r, c) in highlights else PANEL
            d.rectangle(box, fill=fill, outline=(69, 85, 128), width=2)
            text(d, ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2), str(values[r][c]), "h2",
                 BG if (r, c) in highlights else INK, "mm")


def arrow(d, p0, p1, color, width=5):
    d.line((p0, p1), fill=color, width=width)
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    a = 18
    left = (p1[0] - a * math.cos(ang - .45), p1[1] - a * math.sin(ang - .45))
    right = (p1[0] - a * math.cos(ang + .45), p1[1] - a * math.sin(ang + .45))
    d.polygon((p1, left, right), fill=color)


def scene_hook(local, duration):
    im = background("Strassen 的七次乘法")
    d = ImageDraw.Draw(im)
    text(d, (110, 150), "两个数表相乘", "title")
    text(d, (110, 250), "为什么能少算一步？", "title", GOLD)
    matrix(im, 180, 470, 110, [[1, 2], [3, -1]], "A", CYAN)
    matrix(im, 500, 470, 110, [[2, -1], [0, 3]], "B", VIOLET)
    text(d, (410, 525), "×", "num", MUTED, "mm")
    matrix(im, 880, 470, 110, [[2, 5], [6, -6]], "C = AB", GOLD,
           {(r, c) for r in range(2) for c in range(2) if local > 2.0 + (r * 2 + c) * .45})
    arrow(d, (760, 530), (850, 530), GOLD)
    text(d, (1300, 410), "普通算法", "h2", MUTED)
    text(d, (1300, 485), "8", "num", CORAL)
    text(d, (1430, 520), "次乘法", "h2", MUTED)
    text(d, (1300, 620), "Strassen", "h2", CYAN)
    shown = str(max(0, 8 - int(local / 1.25)))
    text(d, (1300, 690), shown, "num", CYAN)
    text(d, (1430, 730), "次乘法", "h2", MUTED)
    return im


def scene_naive(local, duration):
    im = background("一行乘一列")
    d = ImageDraw.Draw(im)
    text(d, (100, 130), "每个答案：一行 × 一列", "h2")
    matrix(im, 170, 400, 130, [[1, 2], [3, -1]], "A", CYAN, {(0, 0), (0, 1)})
    matrix(im, 600, 400, 130, [[2, -1], [0, 3]], "B", VIOLET, {(1, 0), (1, 1)})
    text(d, (510, 465), "×", "num", MUTED, "mm")
    arrow(d, (850, 465), (1000, 465), GOLD)
    text(d, (1080, 315), "C12 = af + bh", "title", GOLD)
    text(d, (1080, 440), "= 1 × 3 + 2 × (-1)", "h2")
    phase = ease((local - 2.0) / 2.0)
    d.rectangle((1080, 540, 1080 + int(600 * phase), 610), fill=(40, 62, 84), outline=GOLD, width=3)
    text(d, (1100, 551), "两次乘法 → 一次加法", "body", INK)
    text(d, (1080, 690), "4 个结果 × 2 = 8 次乘法", "h2", CORAL)
    return im


def scene_cancel(local, duration):
    im = background("中间项为什么会消失")
    d = ImageDraw.Draw(im)
    text(d, (100, 120), "先做括号里的加减", "h2")
    products = [("M3 = a(f − h)", "1 × (-1 − 3) = -4", CORAL),
                ("M5 = (a + b)h", "(1 + 2) × (-1) = -2", CYAN)]
    for i, (formula, value, color) in enumerate(products):
        y = 250 + i * 230
        d.rounded_rectangle((100, y, 1180, y + 170), radius=12, fill=PANEL, outline=color, width=3)
        text(d, (140, y + 25), formula, "title", color)
        text(d, (140, y + 105), value, "h2", INK)
    arrow(d, (1210, 430), (1320, 430), GOLD)
    text(d, (1360, 275), "M3 + M5", "title", GOLD)
    text(d, (1360, 380), "= -4 + (-2)", "h2")
    reveal = ease((local - 5.0) / 2.0)
    if reveal > 0:
        d.rectangle((1340, 500, 1810, 720), fill=(31, 55, 66), outline=GOLD, width=3)
        text(d, (1370, 520), "af − ah + ah + bh", "h2", INK)
        text(d, (1370, 600), "af + bh = 5", "title", GOLD)
        if local > 7.0:
            d.line((1455, 580, 1590, 580), fill=CORAL, width=6)
            d.line((1600, 580, 1735, 580), fill=CORAL, width=6)
    text(d, (110, 760), "关键：交叉项被加减法抵消", "h2", GOLD)
    return im


def scene_recombine(local, duration):
    im = background("七个乘积，拼出四个结果")
    d = ImageDraw.Draw(im)
    values = [0, 4, -4, 2, 9, 2, 9]
    colors = [CYAN, VIOLET, CORAL, GOLD, GREEN, (120, 180, 255), (240, 150, 220)]
    for i, (value, color) in enumerate(zip(values, colors)):
        y = 155 + i * 91
        d.ellipse((110, y, 170, y + 60), fill=color)
        text(d, (140, y + 30), str(i + 1), "body", BG, "mm")
        text(d, (195, y + 7), f"M{i + 1} = {value}", "h2", color)
        if local > 1.2 + i * .45:
            arrow(d, (430, y + 30), (880, 350 + (i % 4) * 105), color, 3)
    outputs = [("C11", "M1+M4−M5+M7"), ("C12", "M3+M5"),
               ("C21", "M2+M4"), ("C22", "M1−M2+M3+M6")]
    for i, (name, formula) in enumerate(outputs):
        x = 930 + (i % 2) * 390
        y = 220 + (i // 2) * 270
        d.rounded_rectangle((x, y, x + 330, y + 180), radius=10, fill=PANEL, outline=GOLD, width=3)
        text(d, (x + 165, y + 25), name, "h2", GOLD, "ma")
        text(d, (x + 165, y + 85), formula, "body", INK, "ma")
        text(d, (x + 165, y + 135), str([[2, 5], [6, -6]][i // 2][i % 2]), "num", INK, "ma")
    return im


def recursion_tree(im, cx, y, width, depth, branches, color):
    d = ImageDraw.Draw(im)
    if depth == 0:
        d.rectangle((cx - 48, y - 25, cx + 48, y + 25), fill=color)
        return
    for i in range(branches):
        x = cx + (i - (branches - 1) / 2) * width / max(1, branches - 1)
        child_y = y + 125
        d.line((cx, y + 25, x, child_y - 25), fill=color, width=3)
        recursion_tree(im, x, child_y, width / branches, depth - 1, branches, color)


def scene_recursive(local, duration):
    im = background("大矩阵继续切块")
    d = ImageDraw.Draw(im)
    text(d, (90, 115), "4×4 切成 4 个 2×2", "h2")
    for i in range(4):
        x = 130 + i * 280
        d.rectangle((x, 240, x + 220, 330), fill=(22 + i * 5, 34, 67), outline=CYAN, width=3)
        text(d, (x + 110, 285), f"A{['11','12','21','22'][i]} / B{['11','12','21','22'][i]}", "body", INK, "mm")
    depth = 2
    text(d, (170, 430), "普通：8 叉递归", "h2", CORAL)
    recursion_tree(im, 510, 530, 760, depth, 8, CORAL)
    text(d, (1170, 430), "Strassen：7 叉递归", "h2", CYAN)
    recursion_tree(im, 1510, 530, 760, depth, 7, CYAN)
    label = (f"k = {depth}：普通 {8 ** depth} 次，Strassen {7 ** depth} 次" if local < 4.0
             else "再切一层：普通 ×8，Strassen ×7")
    text(d, (W // 2, 820), label, "title", GOLD, "ma")
    return im


def scene_ratio(local, duration):
    im = background("省乘法，也要算总账")
    d = ImageDraw.Draw(im)
    text(d, (90, 110), "绿线只数乘法；橙线把加减法也算上", "h2")
    box = (140, 230, 1130, 790)
    d.rectangle(box, fill=PANEL, outline=(60, 75, 116), width=2)
    for i in range(6):
        y = 250 + i * 100
        d.line((160, y, 1110, y), fill=GRID)
        text(d, (115, y), f"{2.5 - i * .5:.2f}", "small", MUTED, "rm")
    for k in range(1, 13):
        x = 190 + (k - 1) * 76
        text(d, (x, 810), str(k), "small", MUTED, "ma")
        ratio_m = (7 / 8) ** k
        n = 2 ** k
        ratio_t = (7 * 7 ** k - 6 * 4 ** k) / (2 * n ** 3 - n ** 2)
        ym = 790 - ratio_m * 216
        yt = 790 - ratio_t * 216
        if k > 1:
            d.line((px, py, x, ym), fill=GREEN, width=5)
            d.line((qpx, qpy, x, yt), fill=GOLD, width=5)
        d.ellipse((x - 6, ym - 6, x + 6, ym + 6), fill=GREEN)
        d.ellipse((x - 6, yt - 6, x + 6, yt + 6), fill=GOLD)
        px, py, qpx, qpy = x, ym, x, yt
    text(d, (950, 260), "乘法 (7/8)^k", "body", GREEN)
    text(d, (950, 305), "总运算", "body", GOLD)
    text(d, (1240, 270), "普通指数", "h2", MUTED)
    text(d, (1240, 335), "3", "num", CORAL)
    text(d, (1240, 480), "Strassen", "h2", CYAN)
    text(d, (1240, 545), "log2 7", "num", CYAN)
    text(d, (1240, 660), "≈ 2.807", "title", GOLD)
    text(d, (1240, 760), "小矩阵：加减法可能更贵", "body", MUTED)
    return im


def scene_boundary(local, duration):
    im = background("结论与边界")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 160), "一次严格的代数恒等式", "title", INK, "ma")
    text(d, (W // 2, 270), "一个漂亮的递归上界", "title", CYAN, "ma")
    d.line((360, 390, 1560, 390), fill=GOLD, width=4)
    text(d, (W // 2, 450), "7 个中间积 → 4 个输出", "num", GOLD, "ma")
    d.rounded_rectangle((350, 590, 1570, 790), radius=12, fill=PANEL, outline=CORAL, width=3)
    text(d, (W // 2, 625), "实验演示不代替证明", "h2", CORAL, "ma")
    text(d, (W // 2, 700), "不验证 ω = 2.25；不比较真实耗时", "body", INK, "ma")
    text(d, (W // 2, 845), "互动实验：矩阵乘法", "h2", CYAN, "ma")
    return im


SCENE_STARTS = (0.0, 10.0, 21.0, 34.0, 47.0, 61.0, 73.0)
SCENE_ENDS = (10.0, 21.0, 34.0, 47.0, 61.0, 73.0, 80.0)
SCENE_NAMES = ("scene_hook", "scene_naive", "scene_cancel", "scene_recombine",
               "scene_recursive", "scene_ratio", "scene_boundary")
SCENE_FUNCS = (scene_hook, scene_naive, scene_cancel, scene_recombine,
               scene_recursive, scene_ratio, scene_boundary)
SUBTITLES = (
    "2×2：8 次乘法，能不能变成 7 次？",
    "每个结果两次乘法。",
    "M3 + M5 = af + bh。",
    "7 个乘积 → 4 个结果；用加减法处理抵消。",
    "n = 2^k；普通 8^k，Strassen 7^k。",
    "乘法指数 3 → 2.807；总运算还要算加减法。",
    "实验演示不代替证明；打开矩阵乘法互动实验。",
)
NARRATIONS = (
    "两个二乘二矩阵，普通算法要八次乘法。Strassen 说：七次就够了。",
    "每个答案都是一行乘一列：两项相乘再相加。四个结果，共八次乘法。",
    "先算 M3=a(f−h)，再算 M5=(a+b)h；相加时交叉项抵消，得到 af+bh。",
    "七个中间积再用加减法重组，拼出四个答案。关键是把交叉项留给加法抵消。",
    "大矩阵切成四块，每块当一个数。切 k 层，普通算法 8^k 次，Strassen 7^k 次。",
    "但加减法也会暴增。乘法指数从 3 降到 log2 7≈2.807，总账仍要逐项计算。",
    "不证明 ω=2.25。打开互动实验。",
)
SCENES = [dict(start=s, end=e, subtitle=u, narration=n) for s, e, u, n in
          zip(SCENE_STARTS, SCENE_ENDS, SUBTITLES, NARRATIONS)]


def render_frame(time_seconds: float) -> Image.Image:
    t = clamp(time_seconds, 0.0, DURATION - 1.0 / FPS)
    index = next((i for i, end in enumerate(SCENE_ENDS) if t < end), len(SCENE_ENDS) - 1)
    start, end = SCENE_STARTS[index], SCENE_ENDS[index]
    im = SCENE_FUNCS[index](t - start, end - start)
    if index < len(SCENE_FUNCS) - 1 and t > end - .35:
        amount = ease((t - (end - .35)) / .35)
        nxt = SCENE_FUNCS[index + 1](0.0, SCENE_ENDS[index + 1] - SCENE_STARTS[index + 1])
        im = Image.blend(im, nxt, amount)
    subtitle(im, SUBTITLES[index], t / DURATION)
    return im


EPISODE = {
    "id": "matmul",
    "title": "矩阵乘法：Strassen 的 7 次乘法",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
}
