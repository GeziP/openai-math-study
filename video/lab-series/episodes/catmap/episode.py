#!/usr/bin/env python3
"""Arnold cat map: an 82-second animation of mixing and finite periods."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BLUE, CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2,
    VIOLET, arrow, clamp, compose_frame, dashed_line, draw_badge,
    draw_formula, draw_grid, draw_header, draw_matrix, draw_polyline,
    draw_scatter, draw_title, ease, font, new_canvas, panel,
    seeded_rng, text_block,
)


SEED = 20261223
SIZE = 60
PERIOD = 60

SCENES = [
    {"start": 0.0, "end": 8.0, "subtitle": "搅匀了，却没丢失。", "narration": "拉伸、绕回，图很快变乱。继续搅拌，它又能完全恢复。"},
    {"start": 8.0, "end": 19.0, "subtitle": "保面积，但沿特征方向拉伸与压缩。", "narration": "猫映射由整数矩阵定义。它保持面积，却沿一个方向拉长、另一个方向压短，再把边界折回来。"},
    {"start": 19.0, "end": 32.0, "subtitle": "墨水被搅开，信息没有消失。", "narration": "给原图左上角涂一块墨水。它先被拉成斜条，再折回方形；几次之后，墨水几乎铺满整张图，但每一滴都还在。"},
    {"start": 32.0, "end": 45.0, "subtitle": "重叠比例趋于各自比例的乘积。", "narration": "选一条固定竖带，测量墨水落入其中的比例，再除以完全混匀时应有的比例。曲线很快在数值一附近抖动。"},
    {"start": 45.0, "end": 58.0, "subtitle": "有限网格在 Π(N) 步后精确复原。", "narration": "有限像素网格还有惊喜：六十乘六十的图搅拌六十次会精确复原，因为像素只在有限个状态中循环。"},
    {"start": 58.0, "end": 71.0, "subtitle": "连续混合不等于像素周期。", "narration": "连续猫映射不会因此周期重现。混合看区域重叠的长期比例，有限复原只是像素算术；它也不能证明高阶混合问题。"},
    {"start": 71.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：猫映射", "narration": "打开猫映射互动实验，换一张图，拖动搅拌次数，亲眼看看拉伸、折叠与复原。"},
]


@lru_cache(maxsize=1)
def source_pattern() -> np.ndarray:
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    base = np.zeros((SIZE, SIZE, 3), dtype=np.float32)
    base[:, :, 0] = 28 + 2.0 * xx
    base[:, :, 1] = 45 + 1.2 * yy
    base[:, :, 2] = 65 + 1.6 * (xx + yy)
    stripe = (yy % 9) < 3
    base[stripe] = (92, 119, 146)
    face = ((xx - 30) ** 2 / 400.0 + (yy - 32) ** 2 / 360.0) < 1.0
    base[face] = (235, 157, 70)
    left_ear = (yy < 18) & (xx > 12) & (xx < 28) & (xx + 2 * yy < 63)
    right_ear = (yy < 18) & (xx > 32) & (xx < 48) & (2 * yy - xx < 4)
    base[left_ear | right_ear] = (214, 119, 42)
    eyes = (((xx - 21) ** 2 + (yy - 30) ** 2) < 20) | (((xx - 39) ** 2 + (yy - 30) ** 2) < 20)
    base[eyes] = (245, 246, 225)
    pupils = (((xx - 21) ** 2 + (yy - 30) ** 2) < 6) | (((xx - 39) ** 2 + (yy - 30) ** 2) < 6)
    base[pupils] = (14, 26, 31)
    nose = ((xx - 30) ** 2 / 25.0 + (yy - 40) ** 2 / 16.0) < 1.0
    base[nose] = (228, 95, 122)
    rng = seeded_rng(SEED)
    base += rng.normal(0.0, 1.4, size=base.shape)
    return np.clip(base, 0, 255).astype(np.uint8)


@lru_cache(maxsize=1)
def overlap_series() -> np.ndarray:
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    x = xx.ravel().copy()
    y = yy.ravel().copy()
    in_a = ((x < SIZE // 2) & (y < SIZE // 2)).astype(np.float64)
    in_b = ((x >= 36) & (x < 48)).astype(np.float64)
    expected = float(in_a.mean() * in_b.mean())
    values = []
    for _ in range(PERIOD + 1):
        values.append(float(np.mean((in_a * in_b).reshape(SIZE, SIZE)) / expected))
        x, y = (2 * x + y) % SIZE, (x + y) % SIZE
    return np.asarray(values)


def cat_image(steps: int, ink: bool = True, band: bool = False) -> Image.Image:
    pattern = source_pattern()
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    source_x = (xx - yy) % SIZE
    source_y = (-xx + 2 * yy) % SIZE
    for _ in range(steps % PERIOD):
        source_x, source_y = (source_x - source_y) % SIZE, (-source_x + 2 * source_y) % SIZE
    result = pattern[source_y, source_x].copy()
    if ink:
        source_in_a = (source_x < SIZE // 2) & (source_y < SIZE // 2)
        result[source_in_a, 0] = 0.65 * result[source_in_a, 0] + 0.35 * 30
        result[source_in_a, 1] = 0.65 * result[source_in_a, 1] + 0.35 * 90
        result[source_in_a, 2] = 255
    if band:
        result[:, 36:48, 0] = 255
        result[:, 36:48, 1] = 209
        result[:, 36:48, 2] = 102
    return Image.fromarray(result, mode="RGB").resize((540, 540), Image.Resampling.NEAREST)


def paste_cat(image: Image.Image, steps: int, xy, ink: bool = True, band: bool = False, size: int = 540) -> None:
    picture = cat_image(steps, ink, band)
    if size != 540:
        picture = picture.resize((size, size), Image.Resampling.NEAREST)
    image.paste(picture, xy)
    ImageDraw.Draw(image).rectangle((xy[0], xy[1], xy[0] + size, xy[1] + size), outline=GRID, width=3)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "猫映射", "catmap")
    draw_title(image, "搅匀了，\n为什么没丢？", (90, 180), accent=GOLD)
    text_block(image, (98, 450), "拉伸、剪切、绕回\n每一步都可逆", size=38, color=MUTED, spacing=58)
    draw_badge(image, "有限像素会精确回来", (98, 635), CYAN)
    paste_cat(image, 0, (1050, 185), ink=False, size=560)
    paste_cat(image, 8, (1440, 330), ink=False, size=400)
    draw = ImageDraw.Draw(image)
    draw.text((1050, 155), "t = 0", font=font(30, True), fill=INK)
    draw.text((1440, 300), "t = 8", font=font(30, True), fill=CORAL)
    arrow(draw, (1590, 215), (1730, 305), GOLD, 6)
    return image


def scene_matrix(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "保面积的线性搅拌器", "catmap")
    draw_title(image, "一个方向拉长，一个方向压短", (90, 140), size=54, accent=CYAN)
    draw_matrix(image, ((2, 1), (1, 1)), (90, 285, 490, 585), cell_size=120, colors={(0, 0): CYAN, (1, 1): CYAN})
    draw_formula(image, "det A = 1", (110, 660), size=48, color=GREEN)
    draw_formula(image, "λ₊ ≈ 2.618", (110, 745), size=38, color=GOLD)
    draw_formula(image, "λ₋ ≈ 0.382", (110, 805), size=38, color=VIOLET)
    box = (650, 260, 1800, 835)
    transform = draw_grid(image, box, (0.0, 1.0), (0.0, 1.0), nx=6, ny=6)
    draw = ImageDraw.Draw(image)
    square = [transform(x, y) for x, y in ((0.05, 0.05), (0.95, 0.05), (0.95, 0.95), (0.05, 0.95), (0.05, 0.05))]
    draw.polygon(square[:-1], fill=(21, 44, 55), outline=CYAN, width=3)
    for value in np.linspace(0.1, 0.9, 8):
        first = transform(0.05, float(value))
        second = transform(0.95, float(value))
        draw.line((first, second), fill=(58, 92, 110), width=2)
    arrow(draw, transform(0.05, 0.05), transform(0.95, 0.95), GOLD, 6)
    arrow(draw, transform(0.95, 0.05), transform(0.05, 0.95), VIOLET, 6)
    draw.text((720, 290), "超出方形的部分从对边绕回", font=font(28), fill=MUTED)
    return image


def scene_ink(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "一块墨水的迭代像", "catmap")
    draw_title(image, "先拉成条，再折满方形", (90, 140), size=58, accent=VIOLET)
    steps = (0, 1, 2, 3, 5, 8)
    for index, t in enumerate(steps):
        row, column = divmod(index, 3)
        x = 100 + column * 600
        y = 285 + row * 285
        paste_cat(image, t, (x, y), ink=True, size=250)
        draw = ImageDraw.Draw(image)
        draw.text((x + 265, y + 105), f"t = {t}", font=font(30, True), fill=(CYAN, GOLD, VIOLET, CORAL)[index % 4])
    draw_badge(image, "每步都是像素的双射", (1240, 190), GREEN)
    return image


def scene_mixing(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "用重叠比例观察混合", "catmap")
    draw_title(image, "除以理论值，看它是否趋近 1", (90, 140), size=54, accent=GOLD)
    paste_cat(image, 8, (100, 285), ink=True, band=True, size=440)
    draw = ImageDraw.Draw(image)
    draw.text((100, 750), "橙框 B：宽度占 20%", font=font(26), fill=GOLD)
    transform = draw_grid(image, (680, 285, 1810, 770), (0, PERIOD), (0.0, 2.2), nx=6, ny=4, xlabel="搅拌次数 t", ylabel="重叠比例 / 0.05")
    values = overlap_series()
    draw_polyline(image, transform, zip(range(len(values)), values), CYAN, 5, clamp(local / 8.0))
    dashed_line(draw, transform(0, 1.0), transform(PERIOD, 1.0), (105, 91, 57), 3, 12)
    current = min(PERIOD, int(clamp((local - 0.5) / 10.0) * PERIOD))
    sx, sy = transform(current, values[current])
    draw.ellipse((sx - 10, sy - 10, sx + 10, sy + 10), fill=CORAL)
    draw.text((680, 825), f"当前 t={current}，比值={values[current]:.3f}；参考值 1", font=font(26), fill=MUTED)
    return image


def scene_period(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "有限网格的精确周期", "catmap")
    draw_title(image, "第 60 步，原样回来", (90, 140), size=58, accent=GREEN)
    for index, t in enumerate((0, 8, 30, 60)):
        x = 95 + index * 440
        active = min(3, int(clamp(local / 8.0) * 4)) == index
        paste_cat(image, t, (x, 330), ink=True, size=330)
        draw = ImageDraw.Draw(image)
        draw.text((x + 165, 285), f"t = {t}", font=font(30, True), fill=GREEN if active else MUTED, anchor="ma")
        if active:
            draw.rectangle((x - 5, 325, x + 335, 665), outline=GREEN, width=5)
        if index < 3:
            arrow(draw, (x + 345, 495), (x + 415, 495), GOLD, 5)
    draw_formula(image, "A^60 ≡ I  (mod 60)", (620, 740), size=52, color=CYAN)
    draw.text((620, 825), "有限置换：所有像素都回到原位置", font=font(28), fill=MUTED, anchor="ma")
    return image


def scene_boundary(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "连续与有限的区别", "catmap")
    draw_title(image, "会流动，不一定会循环", (90, 140), size=58, accent=CORAL)
    panel(draw := ImageDraw.Draw(image), (80, 270, 900, 820), fill=PANEL)
    panel(draw, (1020, 270, 1840, 820), fill=PANEL)
    draw.text((130, 305), "连续环面", font=font(34, True), fill=CYAN)
    draw.text((1070, 305), "60×60 像素置换", font=font(34, True), fill=GOLD)
    for index in range(7):
        y = 400 + index * 50
        draw.line((150, y, 830, y), fill=(48, 77, 92), width=2)
        arrow(draw, (760 + 20 * math.sin(local + index), y), (810, y), CYAN, 3, 12)
    draw_formula(image, "μ(T⁻ᵗA∩B) → μ(A)μ(B)", (145, 690), size=30, color=INK)
    paste_cat(image, 60, (1290, 380), ink=True, size=280)
    draw.text((1430, 690), "A^60 ≡ I", font=font(34, True), fill=GREEN, anchor="ma")
    draw_badge(image, "高阶混合问题不在本片证明范围内", (1050, 825), CORAL)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "catmap")
    draw = ImageDraw.Draw(image)
    paste_cat(image, 5, (1110, 250), ink=True, size=520)
    panel(draw, (70, 150, 990, 850), fill=(10, 17, 29))
    draw_title(image, "把图片\n搅匀再找回来", (120, 220), size=66, accent=GOLD)
    draw_formula(image, "(x,y) ↦ (2x+y, x+y) mod 1", (124, 465), size=30, color=CYAN)
    draw_badge(image, "互动实验 · 猫映射", (124, 575), VIOLET)
    text_block(image, (124, 680), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (124, 735), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [scene_hook, scene_matrix, scene_ink, scene_mixing, scene_period, scene_boundary, scene_cta]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS)


EPISODE = {
    "id": "catmap",
    "title": "猫映射：把图片搅匀，为什么还能找回来？",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 48.0,
}
