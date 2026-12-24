#!/usr/bin/env python3
"""Propeller: an 80-second animation of Gaussian partition moments."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    arrow, clamp, compose_frame, draw_badge, draw_formula, draw_grid,
    draw_header, draw_title, ease, font, mix, new_canvas, panel, seeded_rng,
    text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "把高斯云切成三块，怎样让重心最“偏”？", "narration": "把高斯云切成三块，怎样让重心最偏？"},
    {"start": 7.0, "end": 17.0, "subtitle": "目标：Σ|zᵢ|²，zᵢ 是第 i 块的第一矩。", "narration": "每块算一个重心向量，也就是位置按概率加权后的第一矩。再把三个长度的平方加起来。"},
    {"start": 17.0, "end": 28.0, "subtitle": "张角 θ 的扇形：|z|=sin(θ/2)/√(2π)。", "narration": "对张角为θ的扇形，极坐标积分给出重心长度：sin二分之θ，除以根号二π。"},
    {"start": 28.0, "end": 39.0, "subtitle": "三个 120° 扇形，恰好取到 9/(8π)。", "narration": "三个张角都是一百二十度时，总和恰好是九除以八π，约零点三五八一。"},
    {"start": 39.0, "end": 49.0, "subtitle": "两个半平面只有 1/π，低于螺旋桨。", "narration": "如果切成两个半平面，总和只有π分之一，约零点三一八三，明显更低。"},
    {"start": 49.0, "end": 59.0, "subtitle": "平均切成 k 块，k=3 恰好最高。", "narration": "平均切成k块时，三块的数值最高。四块、五块都重新下降。"},
    {"start": 59.0, "end": 70.0, "subtitle": "沃罗诺伊切法更自由，但网格积分与爬山都有误差。", "narration": "换成三个种子点的沃罗诺伊切法，边界更自由。可是网格积分有误差，爬山也可能卡住。"},
    {"start": 70.0, "end": 80.0, "subtitle": "数学小白导览 · 互动实验：螺旋桨游戏", "narration": "打开游戏，拖射线、看重心。平面三块演示不能验证任意维数猜想。"},
]


SECTOR_COLORS = (CYAN, CORAL, GOLD)


@lru_cache(maxsize=1)
def gaussian_cloud() -> np.ndarray:
    return seeded_rng(20261223).normal(size=(1100, 2))


def sector_info(angles):
    normalized = sorted(float(angle) % (2.0 * math.pi) for angle in angles)
    widths = [
        normalized[1] - normalized[0],
        normalized[2] - normalized[1],
        2.0 * math.pi - normalized[2] + normalized[0],
    ]
    midpoints = [
        normalized[0] + widths[0] / 2.0,
        normalized[1] + widths[1] / 2.0,
        normalized[2] + widths[2] / 2.0,
    ]
    vectors = []
    for width, midpoint in zip(widths, midpoints, strict=True):
        length = math.sin(width / 2.0) / math.sqrt(2.0 * math.pi)
        vectors.append((length * math.cos(midpoint), length * math.sin(midpoint)))
    value = sum(math.sin(width / 2.0) ** 2 for width in widths) / (2.0 * math.pi)
    return normalized, widths, vectors, value


def sector_label(x: float, y: float, boundaries) -> int:
    angle = math.atan2(y, x) % (2.0 * math.pi)
    if angle < boundaries[0]:
        return 2
    if angle < boundaries[1]:
        return 0
    if angle < boundaries[2]:
        return 1
    return 2


def nearest_seed(x: float, y: float, seeds) -> int:
    distances = [(x - seed[0]) ** 2 + (y - seed[1]) ** 2 for seed in seeds]
    return int(np.argmin(distances))


@lru_cache(maxsize=2)
def voronoi_eval(seeds_tuple, grid_size: int = 120):
    seeds = np.asarray(seeds_tuple, dtype=np.float64)
    extent = 4.5
    step = 2.0 * extent / grid_size
    zx = np.zeros(3, dtype=np.float64)
    zy = np.zeros(3, dtype=np.float64)
    mass = np.zeros(3, dtype=np.float64)
    labels = np.empty((grid_size, grid_size), dtype=np.uint8)
    for row in range(grid_size):
        y = -extent + (row + 0.5) * step
        for column in range(grid_size):
            x = -extent + (column + 0.5) * step
            label = nearest_seed(x, y, seeds)
            labels[row, column] = label
            weight = math.exp(-(x * x + y * y) / 2.0) / (2.0 * math.pi) * step * step
            zx[label] += x * weight
            zy[label] += y * weight
            mass[label] += weight
    vectors = np.column_stack((zx, zy))
    value = float(np.sum(zx * zx + zy * zy))
    return vectors, mass, value, labels


def sector_polygon(center, radius, start, width, steps=48):
    points = [center]
    for index in range(steps + 1):
        angle = start + width * index / steps
        points.append((center[0] + radius * math.cos(angle), center[1] - radius * math.sin(angle)))
    return points


def cloud_box(box):
    left, top, right, bottom = box
    center = ((left + right) / 2.0, (top + bottom) / 2.0)
    scale = min(right - left, bottom - top) / 10.0
    return center, scale


def draw_gaussian_cloud(image, box, angles=None, seeds=None, vectors=None, show_arrows=True, fill_box=True):
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    center, scale = cloud_box(box)
    if fill_box:
        draw.rectangle(box, fill=PANEL, outline=GRID, width=2)
    else:
        draw.rectangle(box, outline=GRID, width=2)
    for radius in (1.0, 2.0, 3.0):
        draw.ellipse((center[0] - radius * scale, center[1] - radius * scale, center[0] + radius * scale, center[1] + radius * scale), outline=GRID, width=1)
    if angles is not None:
        boundaries, widths, sector_vectors, _ = sector_info(angles)
        starts = boundaries
        for index in range(3):
            fill = ((16, 55, 61), (62, 31, 42), (62, 52, 24))[index]
            points = sector_polygon(center, 4.6 * scale, starts[index], widths[index])
            draw.polygon(points, fill=fill)
        for boundary in boundaries:
            end = (center[0] + 4.6 * scale * math.cos(boundary), center[1] - 4.6 * scale * math.sin(boundary))
            draw.line((center, end), fill=INK, width=3)
    for x, y in gaussian_cloud():
        if angles is not None:
            label = sector_label(float(x), float(y), boundaries)
        else:
            label = nearest_seed(float(x), float(y), seeds)
        sx, sy = center[0] + float(x) * scale, center[1] - float(y) * scale
        draw.rectangle((sx - 1, sy - 1, sx + 1, sy + 1), fill=SECTOR_COLORS[label])
    draw.ellipse((center[0] - 7, center[1] - 7, center[0] + 7, center[1] + 7), fill=INK)
    if seeds is not None:
        for index, (x, y) in enumerate(seeds):
            sx, sy = center[0] + x * scale, center[1] - y * scale
            draw.ellipse((sx - 10, sy - 10, sx + 10, sy + 10), fill=SECTOR_COLORS[index], outline=INK, width=2)
    if vectors is not None and show_arrows:
        for vector, color in zip(vectors, SECTOR_COLORS, strict=True):
            end = (center[0] + float(vector[0]) * 7.0 * scale, center[1] - float(vector[1]) * 7.0 * scale)
            arrow(draw, center, end, color, width=6, head=18)
    return center, scale


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "propeller")
    draw = ImageDraw.Draw(image)
    draw_title(image, "把高斯云，\n切成三片", (90, 180), size=70, accent=GOLD)
    text_block(image, (95, 445), "让三块的重心\n尽量远离中心", size=36, color=MUTED, spacing=56)
    draw_badge(image, "螺旋桨", (95, 635), CYAN)
    angles = (math.pi / 2.0, math.pi / 2.0 + 2.0 * math.pi / 3.0, math.pi / 2.0 + 4.0 * math.pi / 3.0)
    _, _, vectors, value = sector_info(angles)
    draw_gaussian_cloud(image, (720, 165, 1825, 850), angles=angles, vectors=vectors)
    draw.text((750, 175), f"Σ|zᵢ|² = {value:.4f}", font=font(36, True), fill=GOLD)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "第一矩", "propeller")
    draw_title(image, "每块的重心向量", (85, 125), size=58, accent=CYAN)
    angles = (math.pi / 2.0, math.pi / 2.0 + 2.0 * math.pi / 3.0, math.pi / 2.0 + 4.0 * math.pi / 3.0)
    _, _, vectors, value = sector_info(angles)
    draw_gaussian_cloud(image, (90, 250, 1120, 830), angles=angles, vectors=vectors)
    panel(draw := ImageDraw.Draw(image), (1190, 250, 1825, 830), fill=PANEL)
    draw_formula(image, "z_i=∫_{A_i} x dγ(x)", (1230, 305), size=34, color=INK)
    draw_formula(image, "Σ |z_i|²", (1230, 415), size=52, color=GOLD)
    text_block(image, (1230, 535), "γ：标准高斯测度\nA_i：第 i 块\n箭头为显示放大 7 倍", size=28, color=MUTED, spacing=48)
    draw.text((1230, 755), f"当前 {value:.4f}", font=font(32, True), fill=CYAN)
    return image


def scene_formula(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "扇形公式", "propeller")
    draw_title(image, "一个扇形，能算清楚", (85, 125), size=58, accent=GOLD)
    draw = ImageDraw.Draw(image)
    center = (440, 520)
    radius = 250
    theta = math.radians(120.0)
    points = sector_polygon(center, radius, -theta / 2.0, theta)
    draw.polygon(points, fill=(18, 58, 64))
    draw.line(points + [points[0]], fill=CYAN, width=5, joint="curve")
    length = math.sin(theta / 2.0) / math.sqrt(2.0 * math.pi)
    end = (center[0], center[1] - length * 2.8 * radius)
    arrow(draw, center, end, GOLD, width=7, head=20)
    draw.text((center[0] + 20, center[1] - 90), "z", font=font(36, True), fill=GOLD)
    draw.text((center[0] - 100, center[1] - radius - 55), "θ", font=font(38, True), fill=CYAN)
    panel(draw, (850, 235, 1825, 825), fill=PANEL)
    draw_formula(image, "|z|=sin(θ/2)/√(2π)", (900, 285), size=41, color=GOLD)
    draw_formula(image, "Σ |z_i|²", (900, 405), size=46, color=INK)
    draw_formula(image, "=Σ sin²(θ_i/2)/(2π)", (900, 485), size=34, color=CYAN)
    draw_formula(image, "θ₁+θ₂+θ₃=2π", (900, 595), size=38, color=MUTED)
    text_block(image, (900, 700), "极坐标积分\n先沿半径，再沿角度", size=28, color=MUTED, spacing=44)
    return image


def scene_propeller(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "螺旋桨", "propeller")
    draw_title(image, "三片相等，总和最大", (85, 125), size=58, accent=GREEN)
    amount = ease(local / (duration * 0.45))
    offset = math.radians(-20.0) * (1.0 - amount)
    angles = (math.pi / 2.0 + offset, math.pi / 2.0 + 2.0 * math.pi / 3.0, math.pi / 2.0 + 4.0 * math.pi / 3.0)
    boundaries, widths, vectors, value = sector_info(angles)
    draw_gaussian_cloud(image, (90, 250, 1250, 830), angles=angles, vectors=vectors)
    panel(draw := ImageDraw.Draw(image), (1320, 250, 1825, 830), fill=PANEL)
    degrees = [math.degrees(width) for width in widths]
    draw.text((1360, 300), "张角", font=font(30), fill=MUTED)
    for index, angle in enumerate(degrees):
        draw.text((1360, 365 + index * 70), f"θ{index + 1} = {angle:.1f}°", font=font(33, True), fill=SECTOR_COLORS[index])
    draw.text((1360, 620), f"总和 {value:.4f}", font=font(40, True), fill=GOLD)
    draw.text((1360, 710), "9/(8π) ≈ 0.3581", font=font(29, True), fill=GREEN)
    return image


def scene_halfplanes(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "两个半平面", "propeller")
    draw_title(image, "少一片，反而更低", (85, 125), size=58, accent=CORAL)
    angles = (0.0, math.pi, math.pi)
    _, _, vectors, value = sector_info(angles)
    draw_gaussian_cloud(image, (90, 250, 1120, 830), angles=angles, vectors=vectors)
    panel(draw := ImageDraw.Draw(image), (1190, 250, 1825, 830), fill=PANEL)
    draw_formula(image, "2 × 1/(2π)", (1230, 320), size=42, color=CYAN)
    draw_formula(image, "= 1/π", (1230, 415), size=58, color=GOLD)
    draw.text((1230, 540), f"{value:.4f}", font=font(56, True), fill=INK)
    draw.text((1230, 650), "螺旋桨 0.3581", font=font(32, True), fill=GREEN)
    draw.text((1230, 720), "第三块为空", font=font(28), fill=MUTED)
    return image


def scene_k_sectors(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "平均切 k 块", "propeller")
    draw_title(image, "三块刚好最高", (85, 125), size=58, accent=VIOLET)
    ks = (2, 3, 4, 5)
    values = [k * math.sin(math.pi / k) ** 2 / (2.0 * math.pi) for k in ks]
    box = (170, 270, 1750, 790)
    draw_grid(image, box, (0, 4), (0.0, 0.40), nx=4, ny=4, xlabel="k", ylabel="Σ|zᵢ|²", label_size=22)
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    slot = (right - left) / 4.0
    for index, (k, value) in enumerate(zip(ks, values, strict=True)):
        x0 = left + slot * index + slot * 0.28
        x1 = left + slot * (index + 1) - slot * 0.28
        y = bottom - value / 0.40 * (bottom - top)
        color = GREEN if k == 3 else CYAN
        draw.rounded_rectangle((x0, y, x1, bottom), radius=7, fill=color)
        draw.text(((x0 + x1) / 2, y - 16), f"{value:.4f}", font=font(30, True), fill=INK, anchor="mb")
        draw.text(((x0 + x1) / 2, bottom + 20), f"k={k}", font=font(30, True), fill=color, anchor="ma")
    draw.text((170, 205), "公式：k sin²(π/k)/(2π)", font=font(31, True), fill=GOLD)
    return image


def scene_voronoi(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "沃罗诺伊", "propeller")
    draw_title(image, "更自由，也更难算", (85, 125), size=58, accent=CYAN)
    seeds = ((0.0, 2.2), (-1.9053, -1.1), (1.9053, -1.1))
    vectors, mass, value, labels = voronoi_eval(seeds, 120)
    box = (90, 250, 1120, 830)
    left, top, right, bottom = box
    rgb = np.zeros((120, 120, 3), dtype=np.uint8)
    palette = (np.asarray((16, 55, 61)), np.asarray((62, 31, 42)), np.asarray((62, 52, 24)))
    for row in range(120):
        for column in range(120):
            rgb[119 - row, column] = palette[int(labels[row, column])]
    image.paste(Image.fromarray(rgb, mode="RGB").resize((right - left, bottom - top), Image.Resampling.NEAREST), (left, top))
    draw_gaussian_cloud(image, box, seeds=seeds, vectors=vectors, fill_box=False)
    panel(draw := ImageDraw.Draw(image), (1190, 250, 1825, 830), fill=PANEL)
    draw_formula(image, "最近种子点", (1230, 305), size=38, color=CYAN)
    draw_formula(image, "120×120 网格积分", (1230, 405), size=30, color=MUTED)
    draw.text((1230, 515), f"数值 {value:.5f}", font=font(42, True), fill=GOLD)
    draw.text((1230, 605), "精确 0.35810", font=font(30, True), fill=GREEN)
    text_block(image, (1230, 690), "网格误差 ≈ 10⁻⁴\n爬山可能卡在局部", size=27, color=CORAL, spacing=44)
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "边界与互动", "propeller")
    draw = ImageDraw.Draw(image)
    draw_title(image, "三片叶子，\n一个极大值", (90, 175), size=68, accent=GOLD)
    cards = (("扇形", "解析公式", CYAN), ("沃罗诺伊", "网格积分", VIOLET), ("猜想", "任意形状与维数", CORAL))
    for index, (label, detail, color) in enumerate(cards):
        top = 220 + index * 180
        panel(draw, (760, top, 1810, top + 145), fill=PANEL, outline=color)
        draw.text((800, top + 28), label, font=font(38, True), fill=color)
        draw.text((990, top + 35), detail, font=font(31), fill=INK)
    draw_badge(image, "互动实验 · 螺旋桨游戏", (95, 570), CYAN)
    text_block(image, (95, 655), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    text_block(image, (95, 720), "实验演示不代替证明", size=30, color=CORAL, bold=True)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_formula, scene_propeller,
    scene_halfplanes, scene_k_sectors, scene_voronoi, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 80.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    equal = (math.pi / 2.0, math.pi / 2.0 + 2.0 * math.pi / 3.0, math.pi / 2.0 + 4.0 * math.pi / 3.0)
    assert abs(sector_info(equal)[3] - 9.0 / (8.0 * math.pi)) < 1e-12
    assert abs(sector_info((0.0, math.pi, math.pi))[3] - 1.0 / math.pi) < 1e-12
    values = [k * math.sin(math.pi / k) ** 2 / (2.0 * math.pi) for k in (2, 3, 4, 5)]
    assert values[1] == max(values)
    seeds = ((0.0, 2.2), (-1.9053, -1.1), (1.9053, -1.1))
    _, _, value, _ = voronoi_eval(seeds, 120)
    assert abs(value - 9.0 / (8.0 * math.pi)) < 1e-4
    assert np.array_equal(gaussian_cloud(), gaussian_cloud())


EPISODE = {
    "id": "propeller",
    "title": "螺旋桨游戏：分割高斯云",
    "duration": 80.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 33.0,
    "self_test": self_test,
}
