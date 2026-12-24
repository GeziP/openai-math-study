#!/usr/bin/env python3
"""Fourier: an 80-second animation of partial sums and Gibbs overshoot."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BG, CONTENT_BOTTOM, CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL,
    PANEL_2, VIOLET, arrow, clamp, compose_frame, dashed_line, draw_badge,
    draw_formula, draw_grid, draw_header, draw_title, ease, font, mix,
    new_canvas, panel, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "平滑的波，怎样拼出突然的跳变？", "narration": "方波只有正一和负一，却能用平滑的正弦波拼出来吗？"},
    {"start": 7.0, "end": 17.0, "subtitle": "方波的配方：奇数次谐波，系数 4/(πk)。", "narration": "方波的傅里叶配方很简单：只取奇数次谐波，系数是四除以πk。"},
    {"start": 17.0, "end": 29.0, "subtitle": "项数增加，彩线贴近灰线，却总在跳变旁冲过头。", "narration": "从一项到三十一项，彩线越来越贴近灰线，但跳变旁总有一截冲过头。"},
    {"start": 29.0, "end": 41.0, "subtitle": "次数越大，冲出头越窄，但高度不消失。", "narration": "把次数继续加大，冲过头不会消失，只会变窄。这就是吉布斯现象。"},
    {"start": 41.0, "end": 52.0, "subtitle": "Fejér 平均给高频降权，消除冲过头，也模糊边缘。", "narration": "Fejér 平均给高频波乘上逐渐变小的权重，冲出头消失了，代价是边缘更糊。"},
    {"start": 52.0, "end": 63.0, "subtitle": "平滑截断：δ 越大，冲过头越小。", "narration": "平滑截断把权重做成渐变。δ越大，冲得过小，但不会立刻完全消失。"},
    {"start": 63.0, "end": 73.0, "subtitle": "跳变右侧趋向 1；跳变点本身总是 0。", "narration": "盯住跳变右侧，近似值会摆动着靠近一；正好在跳变处，部分和总是零。"},
    {"start": 73.0, "end": 80.0, "subtitle": "数学小白导览 · 互动实验：傅里叶合成器", "narration": "打开合成器。动画只演示现象，不代替证明。"},
]


def square_partial(x, n: int, method: str = "cut", delta: float = 1.0):
    x = np.asarray(x, dtype=np.float64)
    result = np.zeros_like(x)
    for k in range(1, n + 1, 2):
        if method == "fejer":
            weight = 1.0 - k / (n + 1.0)
        elif method == "smooth":
            weight = max(0.0, 1.0 - (k / (n + 1.0)) ** 2) ** delta
        else:
            weight = 1.0
        result += weight * (4.0 / (math.pi * k)) * np.sin(k * x)
    return result


def square_target(x):
    x = np.asarray(x)
    return np.where(x > 0.0, 1.0, np.where(x < 0.0, -1.0, 0.0))


def pi_tick(value: float) -> str:
    ratio = value / math.pi
    if abs(ratio) < 1e-9:
        return "0"
    return f"{ratio:g}π"


def draw_curve(image, box, xs, ys, xlim, ylim, color, width=4):
    left, top, right, bottom = box
    screen = [
        (
            left + (float(x) - xlim[0]) / (xlim[1] - xlim[0]) * (right - left),
            bottom - (float(y) - ylim[0]) / (ylim[1] - ylim[0]) * (bottom - top),
        )
        for x, y in zip(xs, ys, strict=True)
    ]
    ImageDraw.Draw(image).line(screen, fill=color, width=width, joint="curve")


def draw_square_target(image, box, xlim, ylim):
    left, top, right, bottom = box
    draw = ImageDraw.Draw(image)
    x0 = left + (0.0 - xlim[0]) / (xlim[1] - xlim[0]) * (right - left)
    y_plus = bottom - (1.0 - ylim[0]) / (ylim[1] - ylim[0]) * (bottom - top)
    y_minus = bottom - (-1.0 - ylim[0]) / (ylim[1] - ylim[0]) * (bottom - top)
    draw.line((left, y_minus, x0, y_minus), fill=MUTED, width=4)
    draw.line((x0, y_plus, right, y_plus), fill=MUTED, width=4)
    draw.line((x0, y_minus, x0, y_plus), fill=MUTED, width=3)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "fourier")
    draw = ImageDraw.Draw(image)
    draw_title(image, "平滑的波，\n怎样拼出跳变？", (95, 185), size=70, accent=GOLD)
    text_block(image, (100, 445), "灰线：方波\n彩线：正弦波部分和", size=34, color=MUTED, spacing=52)
    draw_badge(image, "吉布斯现象", (100, 610), CYAN)
    box = (760, 190, 1825, 790)
    draw_grid(image, box, (-math.pi, math.pi), (-1.45, 1.45), nx=6, ny=4, xlabel="x", ylabel="振幅")
    draw_square_target(image, box, (-math.pi, math.pi), (-1.45, 1.45))
    n = 3 + int(ease(local / 4.8) * 24)
    xs = np.linspace(-math.pi, math.pi, 1200)
    draw_curve(image, box, xs, square_partial(xs, n), (-math.pi, math.pi), (-1.45, 1.45), CYAN, 5)
    draw.text((770, 215), f"N = {n}", font=font(38, True), fill=CYAN)
    if local > 3.2:
        draw.text((770, 720), "跳变旁：冲出一小截", font=font(30, True), fill=CORAL)
    return image


def scene_recipe(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "谐波配方", "fourier")
    draw = ImageDraw.Draw(image)
    draw_title(image, "方波 = 奇次谐波的叠加", (85, 135), size=56, accent=CYAN)
    harmonics = ((1, 4.0 / math.pi), (3, 4.0 / (3.0 * math.pi)), (5, 4.0 / (5.0 * math.pi)))
    for index, (k, coefficient) in enumerate(harmonics):
        top = 245 + index * 175
        box = (100, top, 980, top + 130)
        draw_grid(
            image, box, (-math.pi, math.pi), (-1.35, 1.35), nx=4, ny=2,
            label_size=18, xticks=(-math.pi, -math.pi / 2.0, 0.0, math.pi / 2.0, math.pi),
            xformat=pi_tick,
        )
        xs = np.linspace(-math.pi, math.pi, 600)
        draw_curve(image, box, xs, coefficient * np.sin(k * xs), (-math.pi, math.pi), (-1.35, 1.35), (CYAN, GOLD, VIOLET)[index], 4)
        draw.text((110, top + 8), f"k={k}", font=font(25, True), fill=(CYAN, GOLD, VIOLET)[index])
    panel(draw, (1070, 245, 1825, 795), fill=PANEL)
    draw_formula(image, "b_k = 4/(πk)", (1120, 300), size=58, color=GOLD)
    draw.text((1120, 395), "k = 1, 3, 5, ...", font=font(36), fill=INK)
    draw_formula(image, "S_N(x) = Σ b_k sin(kx)", (1120, 485), size=35, color=CYAN)
    text_block(image, (1120, 590), "只保留前 N 个谐波\n就叫部分和", size=31, color=MUTED, spacing=48)
    return image


def scene_accumulation(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "逐项叠加", "fourier")
    draw_title(image, "越来越像，冲过头却还在", (85, 130), size=54, accent=VIOLET)
    box = (110, 255, 1810, 790)
    xlim, ylim = (-math.pi, math.pi), (-1.45, 1.45)
    draw_grid(
        image, box, xlim, ylim, nx=8, ny=4, xlabel="x", ylabel="振幅",
        xticks=(-math.pi, -math.pi / 2.0, 0.0, math.pi / 2.0, math.pi),
        xformat=pi_tick,
    )
    draw_square_target(image, box, xlim, ylim)
    stages = (1, 3, 7, 15, 31)
    index = min(len(stages) - 1, int(local / (duration / len(stages))))
    n = stages[index]
    xs = np.linspace(-math.pi, math.pi, 1600)
    values = square_partial(xs, n)
    draw_curve(image, box, xs, values, xlim, ylim, CYAN, 5)
    peak = float(np.max(values))
    draw = ImageDraw.Draw(image)
    draw.text((130, 180), f"N = {n}", font=font(54, True), fill=GOLD)
    draw.text((1440, 180), f"最高 {peak:.3f}", font=font(42, True), fill=CORAL)
    draw.text((1440, 245), "目标最高 1.000", font=font(28), fill=MUTED)
    return image


def scene_gibbs(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "放大跳变", "fourier")
    draw_title(image, "冲出头变窄，不死", (85, 125), size=58, accent=CORAL)
    xlim, ylim = (-0.75, 0.75), (0.55, 1.32)
    xs = np.linspace(xlim[0], xlim[1], 1200)
    for index, n in enumerate((15, 45, 99)):
        top = 235 + index * 205
        box = (210, top, 1815, top + 160)
        draw_grid(image, box, xlim, ylim, nx=4, ny=2, label_size=18)
        draw = ImageDraw.Draw(image)
        _, target_y = (box[0], box[3] - (1.0 - ylim[0]) / (ylim[1] - ylim[0]) * (box[3] - box[1]))
        dashed_line(draw, (box[0], target_y), (box[2], target_y), MUTED, 2, 10)
        values = square_partial(xs, n)
        draw_curve(image, box, xs, values, xlim, ylim, (CYAN, GOLD, CORAL)[index], 4)
        peak = float(np.max(values))
        draw.text((90, top + 48), f"N={n}", font=font(34, True), fill=(CYAN, GOLD, CORAL)[index])
        draw.text((1815, top + 8), f"峰值 {peak:.3f}", font=font(24, True), fill=INK, anchor="ra")
    draw.text((210, 875), "极限约 1.179 = 1 + 0.179", font=font(30, True), fill=CORAL)
    return image


def scene_fejer(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "给高频降权", "fourier")
    draw_title(image, "Fejér 平均：不冲，但更糊", (85, 125), size=56, accent=GREEN)
    draw = ImageDraw.Draw(image)
    xlim, ylim = (-math.pi, math.pi), (-1.35, 1.35)
    xs = np.linspace(-math.pi, math.pi, 1400)
    n = 31
    for index, (method, label, color) in enumerate((("cut", "直接截断", CORAL), ("fejer", "Fejér 平均", GREEN))):
        left = 90 + index * 910
        box = (left, 250, left + 840, 650)
        draw_grid(
            image, box, xlim, ylim, nx=6, ny=4, xlabel="x", ylabel="振幅",
            xticks=(-math.pi, -math.pi / 2.0, 0.0, math.pi / 2.0, math.pi),
            xformat=pi_tick,
        )
        draw_square_target(image, box, xlim, ylim)
        values = square_partial(xs, n, method)
        draw_curve(image, box, xs, values, xlim, ylim, color, 5)
        peak = float(np.max(values))
        draw.text((left + 20, 205), label, font=font(38, True), fill=color)
        draw.text((left + 20, 675), f"最高 {peak:.3f}", font=font(30, True), fill=INK)
    weight_box = (170, 785, 1750, 875)
    draw_grid(image, weight_box, (0, 32), (0, 1.05), nx=4, ny=2, label_size=18)
    ks = np.arange(1, n + 1)
    draw_curve(image, weight_box, ks, np.ones_like(ks), (0, 32), (0, 1.05), CORAL, 3)
    draw_curve(image, weight_box, ks, 1.0 - ks / (n + 1.0), (0, 32), (0, 1.05), GREEN, 4)
    draw.text((1760, 790), "权重", font=font(24), fill=MUTED, anchor="ra")
    return image


def scene_smooth(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "平滑截断", "fourier")
    draw_title(image, "把硬边改成渐变", (85, 125), size=58, accent=GOLD)
    xlim, ylim = (-0.55, 0.55), (0.72, 1.27)
    xs = np.linspace(xlim[0], xlim[1], 1200)
    box = (120, 255, 1280, 800)
    draw_grid(image, box, xlim, ylim, nx=5, ny=4, xlabel="靠近跳变的 x", ylabel="峰值附近")
    draw = ImageDraw.Draw(image)
    _, target_y = box[0], box[3] - (1.0 - ylim[0]) / (ylim[1] - ylim[0]) * (box[3] - box[1])
    dashed_line(draw, (box[0], target_y), (box[2], target_y), MUTED, 2, 10)
    for delta, color in ((0.0, CORAL), (2.0, GOLD), (4.0, GREEN)):
        values = square_partial(xs, 99, "smooth", delta)
        draw_curve(image, box, xs, values, xlim, ylim, color, 4)
        peak = float(np.max(values))
        draw.text((1340, 300 + int(delta) * 105), f"δ={delta:g}", font=font(36, True), fill=color)
        draw.text((1340, 350 + int(delta) * 105), f"最高 {peak:.3f}", font=font(28), fill=INK)
    draw_formula(image, "w_k=(1-k²/R²)^δ", (1340, 690), size=30, color=CYAN)
    draw.text((1340, 755), "R = N + 1", font=font(26), fill=MUTED)
    return image


def scene_pointwise(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "盯住一个点", "fourier")
    draw_title(image, "收敛，要先说清在哪里", (85, 125), size=56, accent=CYAN)
    box = (150, 260, 1780, 790)
    ns = np.arange(1, 101)
    near = np.array([float(square_partial(0.5, int(n))) for n in ns])
    at_jump = np.zeros_like(ns, dtype=np.float64)
    draw_grid(image, box, (1, 100), (-0.25, 1.25), nx=5, ny=4, xlabel="N", ylabel="S_N(x₀)")
    draw = ImageDraw.Draw(image)
    _, target_y = box[0], box[3] - (1.0 + 0.25) / 1.5 * (box[3] - box[1])
    dashed_line(draw, (box[0], target_y), (box[2], target_y), GREEN, 3, 12)
    draw_curve(image, box, ns, near, (1, 100), (-0.25, 1.25), GOLD, 4)
    draw_curve(image, box, ns, at_jump, (1, 100), (-0.25, 1.25), CYAN, 5)
    draw.text((170, 205), "x₀=0.5：摆动靠近 1", font=font(32, True), fill=GOLD)
    draw.text((1050, 205), "x₀=0：始终为 0", font=font(32, True), fill=CYAN)
    draw.text((170, 825), "跳变点取左右极限的中点", font=font(28), fill=MUTED)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "fourier")
    draw = ImageDraw.Draw(image)
    draw_title(image, "波形会骗人，\n口径要清楚", (90, 175), size=68, accent=GOLD)
    cards = (("跳变", "吉布斯冲过头", CORAL), ("权重", "Fejér 与平滑截断", GREEN), ("逐点", "收敛先说位置", CYAN))
    for index, (label, detail, color) in enumerate(cards):
        top = 220 + index * 180
        panel(draw, (760, top, 1810, top + 145), fill=PANEL, outline=color)
        draw.text((800, top + 28), label, font=font(38, True), fill=color)
        draw.text((960, top + 35), detail, font=font(32), fill=INK)
    draw_badge(image, "互动实验 · 傅里叶合成器", (95, 590), CYAN)
    text_block(image, (95, 675), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    text_block(image, (95, 730), "实验演示不代替证明", size=30, color=CORAL, bold=True)
    return image


RENDERERS = [
    scene_hook, scene_recipe, scene_accumulation, scene_gibbs,
    scene_fejer, scene_smooth, scene_pointwise, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 80.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    xs = np.linspace(-0.4, 0.4, 4001)
    assert np.allclose(square_partial(np.array([0.0]), 99), 0.0)
    assert 1.17 < float(np.max(square_partial(xs, 99))) < 1.19
    assert float(np.max(square_partial(xs, 99, "fejer"))) <= 1.0 + 1e-9
    assert float(np.max(square_partial(xs, 99, "smooth", 4.0))) < 1.01
    assert abs(float(square_partial(0.5, 99)) - 1.0) < 0.02


EPISODE = {
    "id": "fourier",
    "title": "傅里叶合成器：平滑的波怎样拼出跳变？",
    "duration": 80.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 34.0,
    "self_test": self_test,
}
