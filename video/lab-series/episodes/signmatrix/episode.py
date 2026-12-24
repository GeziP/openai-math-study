#!/usr/bin/env python3
"""Sign matrices: an 82-second animation of symmetry, rank, and singularity."""
from __future__ import annotations

import itertools
import math
from fractions import Fraction
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    arrow, clamp, compose_frame, dashed_line, draw_badge, draw_bar_chart,
    draw_counter, draw_formula, draw_grid, draw_header, draw_matrix, draw_polyline,
    draw_scatter, draw_title, ease, font, mix, new_canvas, panel, text_block,
)


SEED = 23908
DURATION = 82.0

SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "随机方阵的行列式何时变成零？", "narration": "随机填一张正负号的方阵，它的行列式什么时候会变成零？"},
    {"start": 7.0, "end": 17.0, "subtitle": "对称矩阵只有 n(n+1)/2 个自由格。", "narration": "对称矩阵只有对角线和上方格子自由。行列式为零，表示行向量线性相关。"},
    {"start": 17.0, "end": 29.0, "subtitle": "det A=ac−1；奇异当且仅当 a=c。", "narration": "二阶矩阵由 a、b、c 三个符号决定。行列式是 ac 减一，所以奇异恰好发生在 a 等于 c 时。"},
    {"start": 29.0, "end": 41.0, "subtitle": "两行相同或相反，是显眼的奇异原因。", "narration": "最显眼的奇异原因，是两行完全相同或完全相反。全填正号时，所有行都一样，行列式只能是零。"},
    {"start": 41.0, "end": 53.0, "subtitle": "没有重复行，也能奇异。", "narration": "但从五阶开始，会出现更隐蔽的奇异：没有两行相同或相反，却仍有四行的整数线性关系。"},
    {"start": 53.0, "end": 65.0, "subtitle": "奇异概率随 n 增大而下降。", "narration": "公平硬币下，奇异概率随矩阵变大而下降。两行相同或相反，只是最容易想到的原因。"},
    {"start": 65.0, "end": 76.0, "subtitle": "硬币越偏，奇异越常见。", "narration": "硬币越偏向正号，奇异越常见。有限数据展示趋势，不能验证无穷极限的宣称。"},
    {"start": 76.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：±1 矩阵", "narration": "打开矩阵实验，找一个没有重复行的奇异矩阵。"},
]


HIDDEN_MATRIX = (
    (1, -1, 1, -1, 1),
    (-1, 1, -1, -1, 1),
    (1, -1, -1, -1, -1),
    (-1, -1, -1, -1, -1),
    (1, 1, -1, -1, 1),
)

EXACT_PROBABILITIES = (
    (2, 0.5),
    (3, 0.5),
    (4, 0.5),
    (5, 15872 / 32768),
    (6, 907008 / 2097152),
    (7, 104535552 / 268435456),
)

SAMPLED_PROBABILITIES = (
    (8, 0.330),
    (9, 0.270),
    (10, 0.220),
    (11, 0.160),
    (12, 0.120),
    (13, 0.083),
    (14, 0.058),
    (15, 0.037),
    (16, 0.022),
)


def random_symmetric(size: int, probability: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    matrix = np.zeros((size, size), dtype=np.int8)
    for row in range(size):
        for column in range(row, size):
            value = 1 if rng.random() < probability else -1
            matrix[row, column] = value
            matrix[column, row] = value
    return matrix


def determinant(matrix) -> int:
    values = [[int(value) for value in row] for row in matrix]
    size = len(values)
    if size == 1:
        return values[0][0]
    sign = 1
    previous = 1
    for column in range(size - 1):
        if values[column][column] == 0:
            pivot = next((row for row in range(column + 1, size) if values[row][column] != 0), None)
            if pivot is None:
                return 0
            values[column], values[pivot] = values[pivot], values[column]
            sign = -sign
        for row in range(column + 1, size):
            for inner in range(column + 1, size):
                numerator = values[row][inner] * values[column][column] - values[row][column] * values[column][inner]
                if numerator % previous:
                    raise ArithmeticError("Bareiss division was not exact")
                values[row][inner] = numerator // previous
        previous = values[column][column]
    return sign * values[-1][-1]


def exact_rank(matrix) -> int:
    values = [[Fraction(int(value)) for value in row] for row in matrix]
    rows, columns = len(values), len(values[0])
    rank = 0
    for column in range(columns):
        pivot = next((row for row in range(rank, rows) if values[row][column]), None)
        if pivot is None:
            continue
        values[rank], values[pivot] = values[pivot], values[rank]
        divisor = values[rank][column]
        values[rank] = [value / divisor for value in values[rank]]
        for row in range(rows):
            if row != rank and values[row][column]:
                factor = values[row][column]
                values[row] = [first - factor * second for first, second in zip(values[row], values[rank])]
        rank += 1
        if rank == rows:
            break
    return rank


def equal_or_opposite_pair(matrix) -> tuple[int, int, int] | None:
    size = len(matrix)
    for first in range(size):
        for second in range(first + 1, size):
            if all(matrix[first][column] == matrix[second][column] for column in range(size)):
                return first, second, 1
            if all(matrix[first][column] == -matrix[second][column] for column in range(size)):
                return first, second, -1
    return None


def symbol_colors(matrix, highlights: dict[int, tuple] | None = None, upper_only: bool = False) -> dict:
    highlights = highlights or {}
    colors = {}
    size = len(matrix)
    for row in range(size):
        for column in range(size):
            if matrix[row, column] > 0:
                color = (20, 62, 67)
            else:
                color = (64, 29, 43)
            if (row, column) in highlights:
                color = highlights[(row, column)]
            elif upper_only and column < row:
                color = PANEL_2
            colors[(row, column)] = color
    return colors


def display_value(value: int) -> str:
    return "+" if value > 0 else "−"


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "signmatrix")
    draw = ImageDraw.Draw(image)
    draw_title(image, "何时\n行列式为零？", (85, 180), size=70, accent=CORAL)
    matrices = [random_symmetric(5, 0.5, SEED + index * 101) for index in range(7)]
    determinants = [determinant(matrix) for matrix in matrices]
    index = min(len(matrices) - 1, int(local / 0.85))
    matrix = matrices[index]
    det = determinants[index]
    draw_counter(image, str(det), "det A", (90, 450), CORAL if det == 0 else CYAN)
    panel(draw, (720, 145, 1810, 865), fill=PANEL)
    draw_matrix(image, [[display_value(int(value)) for value in row] for row in matrix], (790, 205, 1740, 810), cell_size=108, colors=symbol_colors(matrix), font_size=42)
    state = "奇异" if det == 0 else "不奇异"
    draw_badge(image, state, (90, 720), CORAL if det == 0 else GREEN)
    return image


def scene_symmetry(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "对称与秩", "signmatrix")
    draw = ImageDraw.Draw(image)
    draw_title(image, "自由格，只有一半", (80, 140), size=58, accent=CYAN)
    matrix = np.array(((1, -1, 1, 1), (-1, 1, -1, 1), (1, -1, -1, 1), (1, 1, 1, -1)), dtype=np.int8)
    highlights = {}
    free = [(row, column) for row in range(4) for column in range(row, 4)]
    visible = int(clamp((local - 0.3) / 5.5) * len(free))
    for position, (row, column) in enumerate(free):
        if position < visible:
            highlights[(row, column)] = (35, 83, 86)
            if row != column:
                highlights[(column, row)] = (25, 43, 58)
    draw_matrix(image, [[display_value(int(value)) for value in row] for row in matrix], (100, 280, 890, 790), cell_size=112, colors=symbol_colors(matrix, highlights), font_size=42)
    draw_formula(image, "A = A^T", (1040, 250), size=52, color=CYAN)
    draw_formula(image, "自由格数 = n(n+1)/2", (1040, 350), size=36, color=INK)
    draw_formula(image, "det A = 0  <=>  rank A < n", (1040, 450), size=36, color=GOLD)
    text_block(image, (1040, 570), "零行列式意味着\n行向量线性相关", size=33, color=MUTED, spacing=50)
    draw_badge(image, "亮：自由格    暗：镜像格", (1040, 760), CYAN)
    return image


def scene_two_by_two(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "二阶穷举", "signmatrix")
    draw = ImageDraw.Draw(image)
    draw_title(image, "8 张矩阵，恰好 4 张奇异", (75, 120), size=54, accent=GOLD)
    draw_formula(image, "det [[a,b],[b,c]] = ac − b² = ac − 1", (80, 215), size=34, color=INK)
    matrices = []
    for a, b, c in itertools.product((-1, 1), repeat=3):
        matrix = np.array(((a, b), (b, c)), dtype=np.int8)
        matrices.append((matrix, determinant(matrix)))
    reveal = min(8, int(clamp((local - 0.4) / 6.5) * 8) + 1)
    singular = 0
    for index, (matrix, det) in enumerate(matrices[:reveal]):
        column, row = index % 4, index // 4
        x, y = 80 + column * 450, 305 + row * 255
        color = CORAL if det == 0 else CYAN
        singular += int(det == 0)
        panel(draw, (x, y, x + 390, y + 215), fill=PANEL, outline=color)
        draw_matrix(image, [[display_value(int(value)) for value in values] for values in matrix], (x + 15, y + 20, x + 250, y + 195), cell_size=72, colors=symbol_colors(matrix), font_size=30)
        draw.text((x + 285, y + 55), f"det={det}", font=font(28, True), fill=color, anchor="mm")
        draw.text((x + 285, y + 115), "奇异" if det == 0 else "可逆", font=font(26, True), fill=INK, anchor="mm")
        draw.text((x + 285, y + 165), f"a={'=' if matrix[0, 0] == matrix[1, 1] else '≠'}c", font=font(23), fill=MUTED, anchor="mm")
    draw_badge(image, f"奇异计数 {singular} / {reveal}", (1330, 180), CORAL)
    draw.text((80, 840), "a=c 时 ac=1，det=0；a≠c 时 ac=−1，det=−2。", font=font(27), fill=MUTED)
    return image


def scene_duplicate_rows(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "显眼的原因", "signmatrix")
    draw = ImageDraw.Draw(image)
    draw_title(image, "所有行都一样", (80, 145), size=60, accent=CORAL)
    matrix = np.ones((4, 4), dtype=np.int8)
    highlights = {}
    active = min(3, int(max(0.0, local - 1.0) / 1.8))
    palette = (CYAN, GOLD, GREEN, VIOLET)
    for row in range(active + 1):
        for column in range(4):
            highlights[(row, column)] = palette[row]
    draw_matrix(image, [[display_value(int(value)) for value in row] for row in matrix], (110, 280, 930, 800), cell_size=112, colors=symbol_colors(matrix, highlights), font_size=42)
    draw_formula(image, "r1 = r2 = r3 = r4", (1040, 285), size=43, color=GOLD)
    draw_formula(image, "r1 - r2 = 0", (1040, 390), size=43, color=INK)
    draw_formula(image, "=>  det A = 0", (1040, 495), size=48, color=CORAL)
    text_block(image, (1040, 625), "两行相同或相反\n只是最简单的线性相关", size=31, color=MUTED, spacing=48)
    arrow(draw, (970, 520), (1010, 520), GOLD, 4, 14)
    return image


def scene_hidden(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "隐蔽的奇异", "signmatrix")
    draw = ImageDraw.Draw(image)
    draw_title(image, "没有重复行，仍然奇异", (75, 125), size=54, accent=VIOLET)
    matrix = np.array(HIDDEN_MATRIX, dtype=np.int8)
    row_colors = {1: CYAN, 2: GOLD, 3: GREEN, 4: VIOLET}
    active = min(4, int(max(0.0, local - 0.5) / 1.5) + 1)
    highlights = {}
    for row in range(1, active + 1):
        for column in range(5):
            highlights[(row, column)] = row_colors[row]
    draw_matrix(image, [[display_value(int(value)) for value in row] for row in matrix], (100, 250, 900, 790), cell_size=98, colors=symbol_colors(matrix, highlights), font_size=37)
    draw_formula(image, "det A = 0", (1040, 250), size=48, color=CORAL)
    draw_formula(image, "r4 + r5 = r2 + r3", (1040, 350), size=43, color=INK)
    pair = equal_or_opposite_pair(HIDDEN_MATRIX)
    draw_badge(image, "没有相同或相反行" if pair is None else "存在重复行", (1040, 450), GREEN if pair is None else CORAL)
    text_block(image, (1040, 555), "四行按整数系数组合\n逐列相加都得到 0", size=31, color=MUTED, spacing=48)
    columns = list(zip(*HIDDEN_MATRIX))
    reveal = min(5, int(clamp((local - 5.0) / 3.0) * 5) + 1)
    for index in range(reveal):
        first, second, third, fourth, fifth = columns[index]
        value = fourth + fifth - second - third
        draw.text((1040, 690 + index * 30), f"列 {index + 1}: {fourth} + ({fifth}) − ({second}) − ({third}) = {value}", font=font(22), fill=GREEN)
    return image


def scene_probability(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "概率与尺寸", "signmatrix")
    draw = ImageDraw.Draw(image)
    draw_title(image, "越大，越容易可逆", (75, 125), size=56, accent=CYAN)
    transform = draw_grid(
        image, (155, 270, 1800, 775), (1.5, 16.5), (0.001, 1.0), nx=7, ny=4,
        xlabel="矩阵大小 n", ylabel="概率", ylog=True,
        xticks=(2, 4, 6, 8, 10, 12, 14, 16), xformat=lambda value: f"{value:g}",
        yticks=(0.001, 0.01, 0.1, 1.0), yformat=lambda value: f"{value:g}",
    )
    progress = ease((local - 0.4) / 8.0)
    exact = EXACT_PROBABILITIES
    sampled = SAMPLED_PROBABILITIES
    draw_polyline(image, transform, exact, GREEN, 5, progress)
    draw_polyline(image, transform, sampled, CYAN, 5, progress)
    visible_exact = max(1, int(math.ceil(len(exact) * progress)))
    visible_sampled = max(1, int(math.ceil(len(sampled) * progress)))
    draw_scatter(image, transform, list(exact[:visible_exact]), color=GOLD, radius=6)
    draw_scatter(image, transform, list(sampled[:visible_sampled]), color=CYAN, radius=5)
    collision = [(n, n * (n - 1) * 2 ** (-n)) for n in range(2, 17)]
    for first, second in zip(collision, collision[1:]):
        dashed_line(draw, transform(*first), transform(*second), MUTED, 2, 10)
    draw_badge(image, "绿：精确穷举", (1080, 180), GREEN)
    draw_badge(image, "青：页面抽样值", (1370, 180), CYAN)
    draw.text((155, 235), "虚线：两行相同或相反的逐对概率上界", font=font(24), fill=MUTED)
    draw.text((1120, 235), "有限数据 ≠ 渐近证明", font=font(24, True), fill=CORAL)
    return image


def scene_bias(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "偏置硬币", "signmatrix")
    draw = ImageDraw.Draw(image)
    draw_title(image, "正号越多，奇异越常见", (75, 125), size=54, accent=GOLD)
    probabilities = (0.5, 0.7, 0.8, 0.9)
    rates = (0.022, 0.061, 0.33, 0.94)
    active = min(len(probabilities) - 1, int(max(0.0, local - 0.4) / 1.8))
    draw_bar_chart(
        image, (170, 285, 1240, 770), [f"p={value:.1f}" for value in probabilities],
        list(rates), colors=(CYAN, GREEN, GOLD, CORAL), ylim=(0.0, 1.0),
        value_format=lambda value: f"{value:.3f}",
    )
    draw = ImageDraw.Draw(image)
    slot = (1240 - 170) / len(probabilities)
    x = 170 + slot * (active + 0.5)
    draw.rounded_rectangle((x - slot * 0.42, 275, x + slot * 0.42, 785), radius=8, outline=INK, width=3)
    draw.text((170, 210), "n = 16，页面抽样值", font=font(29, True), fill=MUTED)
    panel(draw, (1320, 260, 1820, 760), fill=PANEL)
    draw_formula(image, "q = p² + (1−p)²", (1360, 310), size=31, color=INK)
    draw_formula(image, "碰撞概率 ~ q^n", (1360, 400), size=36, color=GOLD)
    text_block(image, (1360, 520), "p=0.9 时\n大多数格子都是 +1\n重复行更常见", size=29, color=MUTED, spacing=45)
    draw_badge(image, "只展示趋势", (1360, 690), CORAL)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "signmatrix")
    draw = ImageDraw.Draw(image)
    index = int(local / 1.1) % 5
    matrix = random_symmetric(6, 0.5, SEED + 500 + index * 101)
    det = determinant(matrix)
    draw_matrix(image, [[display_value(int(value)) for value in row] for row in matrix], (900, 180, 1790, 830), cell_size=98, colors=symbol_colors(matrix), font_size=36)
    panel(draw, (70, 150, 810, 850), fill=(10, 17, 29), outline=GRID)
    draw_title(image, "找一个\n隐蔽的奇异", (115, 215), size=64, accent=CORAL)
    text_block(image, (120, 455), "没有重复行，也可能线性相关", size=32, color=INK, bold=True)
    draw_badge(image, "互动实验 · ±1 矩阵", (120, 555), CYAN)
    text_block(image, (120, 650), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (120, 705), "数学小白导览", size=30, color=MUTED)
    draw_badge(image, f"当前 det = {det}", (1170, 160), CORAL if det == 0 else GREEN)
    return image


RENDERERS = [
    scene_hook, scene_symmetry, scene_two_by_two, scene_duplicate_rows,
    scene_hidden, scene_probability, scene_bias, scene_cta,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, DURATION, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


EPISODE = {
    "id": "signmatrix",
    "title": "±1 矩阵什么时候奇异？",
    "duration": DURATION,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 47.0,
}
