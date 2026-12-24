#!/usr/bin/env python3
"""Preproduction renderer for the random 3-SAT threshold episode."""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


W, H, FPS, DURATION, SEED = 1920, 1080, 30, 80.0, 235
N, M = 12, 48
ASSIGNMENT = [1 if i % 3 else -1 for i in range(N)]
BG = (8, 13, 34)
PANEL = (16, 24, 53)
INK = (243, 246, 255)
MUTED = (151, 164, 197)
GRID = (30, 42, 77)
CYAN = (72, 220, 220)
GOLD = (255, 209, 102)
CORAL = (255, 112, 128)
GREEN = (126, 224, 151)
VIOLET = (177, 145, 255)
FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")


def font(size, bold=False):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_REGULAR), size)


F = {name: font(size, bold) for name, size, bold in (
    ("title", 68, True), ("h2", 43, True), ("body", 31, False),
    ("small", 24, False), ("sub", 40, False), ("num", 80, True),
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
    d.rectangle((0, 930, W, H), fill=(5, 8, 24))
    d.text((70, 30), "数学小白导览", font=F["small"], fill=MUTED)
    d.text((W - 70, 30), section, font=F["small"], fill=MUTED, anchor="ra")
    return im


def text(d, xy, s, size="body", fill=INK, anchor=None):
    d.text(xy, s, font=F[size], fill=fill, anchor=anchor)


def subtitle(im, s, progress):
    d = ImageDraw.Draw(im)
    d.line((70, 930, W - 70, 930), fill=(48, 60, 100), width=2)
    d.line((70, 930, 70 + (W - 140) * clamp(progress), 930), fill=CYAN, width=4)
    lines, current = [], ""
    for ch in s:
        if d.textlength(current + ch, font=F["sub"]) > W - 180 and current:
            lines.append(current)
            current = ch
        else:
            current += ch
    if current:
        lines.append(current)
    y = 960 + (110 - min(2, len(lines)) * 50) // 2
    for line in lines[:2]:
        text(d, (W // 2, y), line, "sub", INK, "ma")
        y += 50


def formula():
    rng = random.Random(SEED)
    clauses = []
    for _ in range(M):
        variables = rng.sample(range(N), 3)
        literals = [(v + 1) * rng.choice((-1, 1)) for v in variables]
        if not any((lit > 0) == (ASSIGNMENT[abs(lit) - 1] > 0) for lit in literals):
            v = abs(literals[0]) - 1
            literals[0] = (v + 1) * ASSIGNMENT[v]
        clauses.append(literals)
    return clauses


CLAUSES = formula()


def clause_sat(clause):
    return any((lit > 0) == (ASSIGNMENT[abs(lit) - 1] > 0) for lit in clause)


def circle_positions(cx, cy, radius, n):
    return [(cx + radius * math.cos(-math.pi / 2 + math.tau * i / n),
             cy + radius * math.sin(-math.pi / 2 + math.tau * i / n)) for i in range(n)]


def draw_switch(d, x, y, value, label=True, active=False):
    color = CYAN if value > 0 else GOLD
    if active:
        d.ellipse((x - 43, y - 43, x + 43, y + 43), outline=INK, width=4)
    d.ellipse((x - 29, y - 29, x + 29, y + 29), fill=color)
    if label:
        text(d, (x, y), "1" if value > 0 else "0", "body", BG, "mm")


def scene_hook(local, duration):
    im = background("随机 3-SAT")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 105), "规矩越来越多，解突然消失", "title", INK, "ma")
    pos = circle_positions(700, 470, 250, N)
    for i, clause in enumerate(CLAUSES[:M]):
        points = [pos[abs(lit) - 1] for lit in clause]
        color = GREEN if clause_sat(clause) else CORAL
        d.line(points + [points[0]], fill=(44, 58, 92), width=2)
        if local > i * .08:
            d.line(points + [points[0]], fill=color, width=1)
    for i, (x, y) in enumerate(pos):
        draw_switch(d, x, y, ASSIGNMENT[i], True, int(local * 2) % N == i)
    text(d, (1250, 270), "n = 12", "num", CYAN)
    text(d, (1250, 390), "m = 48", "num", VIOLET)
    text(d, (1250, 520), "α = m/n", "h2", GOLD)
    text(d, (1250, 590), "= 4", "num", GOLD)
    text(d, (1250, 740), "每条子句牵涉 3 个开关", "body", MUTED)
    return im


def scene_definition(local, duration):
    im = background("一条子句")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 120), "三个文字，至少一个为真", "title", GOLD, "ma")
    clause = [3, -7, 12]
    vals = {3: 1, 7: -1, 12: -1}
    for i, lit in enumerate(clause):
        x = 410 + i * 390
        v = vals[abs(lit)]
        truth = (lit > 0) == (v > 0)
        draw_switch(d, x, 420, v, True, True)
        text(d, (x, 530), ("¬" if lit < 0 else "") + f"x{abs(lit)}", "h2", CYAN if truth else MUTED, "ma")
        if truth:
            d.ellipse((x - 55, 365, x + 55, 475), outline=GREEN, width=6)
        if i < 2:
            text(d, (x + 195, 420), "∨", "num", GOLD, "mm")
    d.rounded_rectangle((540, 670, 1380, 850), radius=12, fill=PANEL, outline=GREEN, width=3)
    text(d, (W // 2, 710), "(x3 ∨ ~x7 ∨ x12) 被满足", "title", GREEN, "ma")
    text(d, (W // 2, 795), "整个公式：所有子句同时被满足", "h2", INK, "ma")
    return im


def search_node(d, x, y, label, color, active=False):
    d.rounded_rectangle((x - 150, y - 42, x + 150, y + 42), radius=10,
                        fill=color if active else PANEL, outline=color, width=3)
    text(d, (x, y), label, "body", BG if active else INK, "mm")


def scene_dpll(local, duration):
    im = background("DPLL 的搜索路径")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "不是硬枚举：先传播，再回溯", "h2")
    nodes = [(260, 300, "猜 x1 = 真", CYAN), (740, 300, "推出 x2 = 假", VIOLET),
             (1220, 300, "推出 x5 = 真", VIOLET), (1220, 550, "冲突！", CORAL),
             (740, 550, "回溯", GOLD), (260, 760, "猜 x1 = 假", GREEN)]
    for i in range(len(nodes) - 1):
        x0, y0, _, color = nodes[i]
        x1, y1, _, _ = nodes[i + 1]
        d.line((x0 + 150, y0, x1 - 150, y1), fill=color, width=5)
    active = min(5, int(local / 2.0))
    for i, (x, y, label, color) in enumerate(nodes):
        search_node(d, x, y, label, color, i == active)
    text(d, (W // 2, 875), "示意路径：真实搜索树由具体公式决定", "body", MUTED, "ma")
    return im


def scene_assignment(local, duration):
    im = background("有解与无解")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "一种拨法，检查所有子句", "h2")
    pos = circle_positions(500, 470, 230, N)
    for i, clause in enumerate(CLAUSES):
        points = [pos[abs(lit) - 1] for lit in clause]
        color = GREEN if clause_sat(clause) else CORAL
        if local > i * .03:
            d.line(points + [points[0]], fill=color, width=2)
    for i, (x, y) in enumerate(pos):
        draw_switch(d, x, y, ASSIGNMENT[i], True)
    text(d, (1050, 260), "全部 48 条子句", "h2", MUTED)
    text(d, (1050, 350), "48", "num", GREEN)
    text(d, (1180, 390), "条满足", "h2", GREEN)
    d.rounded_rectangle((1000, 530, 1700, 730), radius=12, fill=PANEL, outline=CORAL, width=3)
    text(d, (1350, 570), "如果无解", "h2", CORAL, "ma")
    text(d, (1350, 650), "红三角 = 仍未满足", "body", INK, "ma")
    text(d, (W // 2, 840), "局部搜索找不到解 ≠ 已经证明无解", "h2", GOLD, "ma")
    return im


def logistic(x, center, steep):
    return 1.0 / (1.0 + math.exp(steep * (x - center)))


def scene_threshold(local, duration):
    im = background("阈值：有解比例骤降")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "规模越大，过渡越窄", "h2")
    box = (140, 220, 1160, 790)
    d.rectangle(box, fill=PANEL, outline=(62, 77, 118), width=2)
    for value in (0, .25, .5, .75, 1):
        y = 760 - value * 500
        d.line((170, y, 1130, y), fill=GRID)
        text(d, (125, y), f"{value:.2f}", "small", MUTED, "rm")
    curves = [(20, 4.75, 1.1, CORAL), (50, 4.43, 1.9, GOLD), (100, 4.30, 2.8, CYAN)]
    for n, center, steep, color in curves:
        points = []
        for j in range(101):
            alpha = 3.0 + j * .03
            x = 220 + (alpha - 3.0) / 3.0 * 840
            y = 760 - logistic(alpha, center, steep) * 500
            points.append((x, y))
        d.line(points, fill=color, width=5)
        text(d, (1010, 300 + curves.index((n, center, steep, color)) * 55), f"n={n}", "body", color)
    xref = 220 + (4.267 - 3.0) / 3.0 * 840
    for y in range(230, 780, 24):
        d.line((xref, y, xref, y + 12), fill=INK, width=2)
    text(d, (xref + 12, 235), "4.267", "body", INK)
    text(d, (1260, 280), "页面报告值示意", "h2", GOLD)
    text(d, (1260, 360), "n=100：", "body", MUTED)
    text(d, (1260, 420), "α=3.5  →  100%", "body", CYAN)
    text(d, (1260, 480), "α=4.25 →  60%", "body", CYAN)
    text(d, (1260, 540), "α=4.5  →  17%", "body", CYAN)
    text(d, (1260, 680), "不是本片新模拟", "h2", CORAL)
    text(d, (W // 2, 850), "α ≈ 4.267：数值与物理预测的参考位置", "h2", MUTED, "ma")
    return im


def scene_difficulty(local, duration):
    im = background("易、难、易")
    d = ImageDraw.Draw(im)
    text(d, (100, 105), "求解难度在过渡带达到峰值", "h2")
    box = (140, 220, 1240, 790)
    d.rectangle(box, fill=PANEL, outline=(62, 77, 118), width=2)
    for value in (0, 50, 100, 150, 200, 250):
        y = 760 - value * 2
        d.line((170, y, 1210, y), fill=GRID)
        text(d, (125, y), str(value), "small", MUTED, "rm")
    points = []
    for j in range(101):
        alpha = 3.0 + j * .035
        peak = 235 * math.exp(-((alpha - 4.45) / .65) ** 2)
        floor = 25 + 15 * (alpha - 3.0) / 3.5
        y = 760 - (floor + peak) * 2
        x = 220 + (alpha - 3.0) / 3.5 * 910
        points.append((x, y))
    d.line(points, fill=GOLD, width=6)
    text(d, (260, 700), "规矩少：容易", "h2", GREEN)
    text(d, (760, 260), "中间：最费劲", "h2", CORAL)
    text(d, (1100, 700), "规矩多：快撞墙", "h2", CYAN)
    text(d, (1320, 300), "简单 DPLL", "h2", GOLD)
    text(d, (1320, 390), "平均猜测次数", "body", MUTED)
    text(d, (1320, 500), "约 31", "num", GREEN)
    text(d, (1320, 610), "约 230", "num", CORAL)
    text(d, (1320, 720), "约 40", "num", CYAN)
    text(d, (W // 2, 850), "曲线是页面趋势示意，不是所有求解器的普遍定律", "body", MUTED, "ma")
    return im


def scene_boundary(local, duration):
    im = background("看见相变，不代替证明")
    d = ImageDraw.Draw(im)
    text(d, (W // 2, 120), "有限样本能显示趋势", "title", CYAN, "ma")
    text(d, (W // 2, 225), "不能证明极限存在", "title", CORAL, "ma")
    for i in range(3):
        x = 330 + i * 430
        d.rounded_rectangle((x, 390, x + 330, 610), radius=12, fill=PANEL, outline=[CYAN, GOLD, VIOLET][i], width=3)
        text(d, (x + 165, 430), ["尖锐阈值", "3-SAT 极限", "复杂度稿件"][i], "h2", [CYAN, GOLD, VIOLET][i], "ma")
        text(d, (x + 165, 530), ["已有定理", "仍未由此证明", "需独立审查"][i], "body", INK, "ma")
    text(d, (W // 2, 720), "实验演示不代替证明", "num", GOLD, "ma")
    text(d, (W // 2, 850), "打开随机 3-SAT 互动实验", "h2", MUTED, "ma")
    return im


SCENE_STARTS = (0.0, 10.0, 21.0, 34.0, 47.0, 61.0, 73.0)
SCENE_ENDS = (10.0, 21.0, 34.0, 47.0, 61.0, 73.0, 80.0)
SCENE_FUNCS = (scene_hook, scene_definition, scene_dpll, scene_assignment, scene_threshold, scene_difficulty, scene_boundary)
SCENE_NAMES = ("scene_hook", "scene_definition", "scene_dpll", "scene_assignment", "scene_threshold", "scene_difficulty", "scene_boundary")
SUBTITLES = (
    "n 个开关，m 条三变量子句。",
    "α = m/n；(x3 ∨ ~x7 ∨ x12)。",
    "猜测 → 单元传播 → 冲突 → 回溯。",
    "有解：全部子句变绿；无解：红三角仍在。",
    "α ≈ 4.267；有限样本的阈值现象。",
    "易 → 难 → 易；峰在过渡带。",
    "实验演示不代替证明；打开随机 3-SAT 互动实验。",
)
NARRATIONS = (
    "开关越来越多，规矩越来越多，解什么时候突然消失？",
    "随机三 SAT 的每条子句是三个文字的或；密度 α=m/n 决定约束多少。",
    "DPLL 先猜一个开关，再传播必然结果；冲突就回溯换分支。",
    "有解时，所有子句至少一个文字为真；无解时，要排除全部分支。",
    "α 增大，有解比例骤降；规模越大越窄。4.267 是数值与物理预测。",
    "难度呈易、难、易：太少随便猜，太多快撞墙，中间最费劲。",
    "有限抽样不证明阈值收敛。打开互动实验。",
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
    "id": "sat",
    "title": "随机 3-SAT",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
}
