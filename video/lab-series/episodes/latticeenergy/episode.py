#!/usr/bin/env python3
"""Lattice energy: an 82-second animation of area-one lattice shapes."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BLUE, CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    compose_frame, draw_badge, draw_formula, draw_grid, draw_header,
    draw_title, font, new_canvas, panel, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "同样的密度，哪种点阵最放松？", "narration": "同样密度的点阵，有的挤，有的松。谁的能量最低？"},
    {"start": 7.0, "end": 17.0, "subtitle": "面积固定为 1，用 τ=x+iy 描述格子的形状。", "narration": "每个格子面积都固定为一。形状由复数τ决定，比较才算公平。"},
    {"start": 17.0, "end": 28.0, "subtitle": "高斯势的热图：谷底落在三角格。", "narration": "把每种形状的排斥能量画成热图。蓝色谷底，落在三角格所在的角上。"},
    {"start": 28.0, "end": 39.0, "subtitle": "三角格有六个最近邻，正方格只有四个。", "narration": "三角格每个点有六个最近邻，正方格只有四个。邻居排得更均匀，能量也更低。"},
    {"start": 39.0, "end": 50.0, "subtitle": "幂函数势越只看近邻，三角格的优势越明显。", "narration": "换成幂函数势，最近邻越来越重要。扫描三、四、六、十次方，谷底仍是三角格。"},
    {"start": 50.0, "end": 61.0, "subtitle": "窄井 r₀=1：正方格的四个邻居踩在井底。", "narration": "窄井势只喜欢某个距离。井底半径等于一时，正方格四个邻居刚好踩中，能量反超。"},
    {"start": 61.0, "end": 72.0, "subtitle": "窄井 r₀≈1.0746：三角格六个邻居一起踩中。", "narration": "把井底移到三角格的最近邻距离，六个邻居一起踩中，最低点又搬回三角格。"},
    {"start": 72.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：格点能量地图", "narration": "打开能量地图，换势函数、找最小值。格点实验不证明任意点布的普适最优性。"},
]


def lattice_energy(x: float, y: float, kind: str = "gauss", parameter: float = 1.0) -> float:
    scale = 1.0 / math.sqrt(y)
    vertical = scale * y
    if kind == "gauss":
        radius = math.sqrt(14.0 / parameter)
        tail = 0.0
    elif kind == "riesz":
        radius = 9.0
        tail = 2.0 * math.pi * radius ** (2.0 - parameter) / (parameter - 2.0)
    elif kind == "well":
        radius = parameter + 6.0 * 0.07
        tail = 0.0
    else:
        raise ValueError(kind)
    nmax = math.ceil(radius / vertical) + 1
    total = 0.0
    for n in range(-nmax, nmax + 1):
        vy = vertical * n
        if abs(vy) > radius:
            continue
        half = math.sqrt(max(0.0, radius * radius - vy * vy))
        mlo = math.ceil(-half / scale - n * x)
        mhi = math.floor(half / scale - n * x)
        for m in range(mlo, mhi + 1):
            if m == 0 and n == 0:
                continue
            vx = scale * (m + n * x)
            r2 = vx * vx + vy * vy
            if kind == "gauss":
                total += math.exp(-math.pi * parameter * r2)
            elif kind == "riesz":
                total += r2 ** (-parameter / 2.0)
            else:
                total -= math.exp(-((math.sqrt(r2) - parameter) / 0.07) ** 2)
    return total + tail


def lattice_points(x: float, y: float, extent: float = 2.2):
    scale = 1.0 / math.sqrt(y)
    vertical = scale * y
    points = []
    for n in range(-6, 7):
        for m in range(-6, 7):
            vx = scale * (m + n * x)
            vy = vertical * n
            if abs(vx) <= extent and abs(vy) <= extent:
                points.append((vx, vy, math.hypot(vx, vy)))
    return points


@lru_cache(maxsize=8)
def heatmap(kind: str, parameter: float, width: int = 72, height: int = 64) -> Image.Image:
    values = np.full((height, width), np.nan, dtype=np.float64)
    for row in range(height):
        y = 1.7 - (row + 0.5) / height * 0.9
        for column in range(width):
            x = -0.5 + (column + 0.5) / width
            if x * x + y * y >= 1.0:
                values[row, column] = lattice_energy(x, y, kind, parameter)
    finite = values[np.isfinite(values)]
    low, high = float(np.min(finite)), float(np.max(finite))
    rgb = np.zeros((height, width, 3), dtype=np.uint8)
    rgb[:] = (14, 23, 36)
    for row in range(height):
        for column in range(width):
            value = values[row, column]
            if not math.isfinite(value):
                continue
            amount = (value - low) / max(1e-12, high - low)
            first = np.asarray(BLUE, dtype=np.float64)
            second = np.asarray(CORAL, dtype=np.float64)
            rgb[row, column] = np.clip(first * (1.0 - amount) + second * amount, 0, 255).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB")


def draw_lattice_panel(image, box, x: float, y: float, color, title: str, ring: float | None = None):
    left, top, right, bottom = box
    draw = ImageDraw.Draw(image)
    center = ((left + right) / 2.0, (top + bottom) / 2.0)
    scale = min(right - left, bottom - top) / 5.4
    draw.rectangle(box, fill=PANEL, outline=GRID, width=2)
    for radius in (1.0, 2.0):
        draw.ellipse((center[0] - radius * scale, center[1] - radius * scale, center[0] + radius * scale, center[1] + radius * scale), outline=GRID, width=1)
    if ring is not None:
        draw.ellipse((center[0] - ring * scale, center[1] - ring * scale, center[0] + ring * scale, center[1] + ring * scale), outline=GOLD, width=5)
    points = lattice_points(x, y)
    distances = [point[2] for point in points if point[2] > 1e-9]
    nearest = min(distances)
    for vx, vy, distance in points:
        sx, sy = center[0] + vx * scale, center[1] - vy * scale
        if distance <= nearest * 1.01:
            draw.line((center, (sx, sy)), fill=color, width=3)
    for vx, vy, distance in points:
        sx, sy = center[0] + vx * scale, center[1] - vy * scale
        radius = 7 if distance <= nearest * 1.01 else 4
        draw.ellipse((sx - radius, sy - radius, sx + radius, sy + radius), fill=color if distance <= nearest * 1.01 else MUTED)
    draw.ellipse((center[0] - 9, center[1] - 9, center[0] + 9, center[1] + 9), fill=GOLD)
    draw.text((left + 18, top + 14), title, font=font(29, True), fill=color)
    count = sum(distance <= nearest * 1.01 for distance in distances)
    draw.text((left + 18, bottom - 48), f"最近邻 {count} 个", font=font(26, True), fill=INK)
    return nearest, count


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "latticeenergy")
    draw = ImageDraw.Draw(image)
    draw_title(image, "同样密度，\n谁最放松？", (90, 180), size=70, accent=GOLD)
    text_block(image, (95, 445), "蓝：三角格\n橙：正方格", size=36, color=MUTED, spacing=56)
    draw_badge(image, "面积固定为 1", (95, 635), CYAN)
    draw_lattice_panel(image, (720, 190, 1220, 800), 0.5, math.sqrt(3.0) / 2.0, CYAN, "三角格")
    draw_lattice_panel(image, (1300, 190, 1800, 800), 0.0, 1.0, CORAL, "正方格")
    draw.text((745, 825), "E = 0.1596", font=font(32, True), fill=CYAN)
    draw.text((1325, 825), "E = 0.1803", font=font(32, True), fill=CORAL)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "格子与能量", "latticeenergy")
    draw_title(image, "先固定面积，再比较形状", (85, 125), size=56, accent=CYAN)
    draw_lattice_panel(image, (90, 250, 790, 800), 0.0, 1.0, CORAL, "τ = i")
    draw_lattice_panel(image, (850, 250, 1550, 800), 0.5, math.sqrt(3.0) / 2.0, CYAN, "τ = 1/2 + √3i/2")
    panel(draw := ImageDraw.Draw(image), (1610, 250, 1825, 800), fill=PANEL)
    draw_formula(image, "Λ", (1640, 300), size=58, color=GOLD)
    text_block(image, (1640, 390), "mb₁+nb₂\nm,n∈Z", size=27, color=INK, spacing=44)
    draw_formula(image, "E=Σ f(|v|²)", (1640, 545), size=27, color=CYAN)
    draw_formula(image, "v≠0", (1640, 610), size=30, color=MUTED)
    draw.text((1640, 710), "密度 = 1", font=font(28, True), fill=GOLD)
    return image


def scene_gaussian(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "高斯势热图", "latticeenergy")
    draw_title(image, "谷底在三角格", (85, 125), size=58, accent=BLUE)
    box = (520, 235, 1760, 805)
    left, top, right, bottom = box
    image.paste(heatmap("gauss", 1.0).resize((right - left, bottom - top), Image.Resampling.BILINEAR), (left, top))
    transform = draw_grid(image, box, (-0.5, 0.5), (0.8, 1.7), nx=4, ny=4, xlabel="Re τ", ylabel="Im τ", label_size=21)
    draw = ImageDraw.Draw(image)
    for x, y, label, color in ((0.5, math.sqrt(3.0) / 2.0, "三角格", CYAN), (0.0, 1.0, "正方格", CORAL)):
        sx, sy = transform(x, y)
        draw.ellipse((sx - 12, sy - 12, sx + 12, sy + 12), outline=INK, width=4)
        draw.text((sx + 18, sy - 18), label, font=font(26, True), fill=color)
    panel(draw, (70, 250, 450, 805), fill=PANEL)
    draw_formula(image, "f=e^(−παr²)", (100, 300), size=31, color=GOLD)
    draw.text((100, 390), "α = 1", font=font(36, True), fill=INK)
    tri = lattice_energy(0.5, math.sqrt(3.0) / 2.0, "gauss", 1.0)
    square = lattice_energy(0.0, 1.0, "gauss", 1.0)
    draw.text((100, 500), f"三角格 {tri:.4f}", font=font(28, True), fill=CYAN)
    draw.text((100, 560), f"正方格 {square:.4f}", font=font(28, True), fill=CORAL)
    text_block(image, (100, 665), "蓝：低能量\n红：高能量", size=27, color=MUTED, spacing=42)
    return image


def scene_nearest(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "最近邻", "latticeenergy")
    draw_title(image, "四个邻居，还是六个？", (85, 125), size=58, accent=GREEN)
    draw_lattice_panel(image, (100, 250, 900, 790), 0.0, 1.0, CORAL, "正方格")
    draw_lattice_panel(image, (1020, 250, 1820, 790), 0.5, math.sqrt(3.0) / 2.0, CYAN, "三角格")
    square = lattice_energy(0.0, 1.0, "gauss", 1.0)
    tri = lattice_energy(0.5, math.sqrt(3.0) / 2.0, "gauss", 1.0)
    draw = ImageDraw.Draw(image)
    draw.text((120, 820), f"E = {square:.4f}", font=font(34, True), fill=CORAL)
    draw.text((1040, 820), f"E = {tri:.4f}", font=font(34, True), fill=CYAN)
    draw.text((960, 450), "→", font=font(70, True), fill=GOLD, anchor="mm")
    return image


def scene_power(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "幂函数势", "latticeenergy")
    draw_title(image, "越只看近邻，优势越大", (85, 125), size=56, accent=VIOLET)
    box = (150, 260, 1770, 790)
    exponents = (3, 4, 6, 10)
    square_values = [lattice_energy(0.0, 1.0, "riesz", float(s)) for s in exponents]
    tri_values = [lattice_energy(0.5, math.sqrt(3.0) / 2.0, "riesz", float(s)) for s in exponents]
    ymax = max(max(square_values), max(tri_values)) * 1.18
    draw_grid(image, box, (0, 4), (0, ymax), nx=4, ny=5, xlabel="指数 s", ylabel="能量 E", label_size=21)
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    slot = (right - left) / 4.0
    for index, s in enumerate(exponents):
        center = left + slot * (index + 0.5)
        for offset, value, color in ((-75, square_values[index], CORAL), (75, tri_values[index], CYAN)):
            x0, x1 = center + offset - 48, center + offset + 48
            y = bottom - value / ymax * (bottom - top)
            draw.rounded_rectangle((x0, y, x1, bottom), radius=6, fill=color)
            draw.text(((x0 + x1) / 2, y - 12), f"{value:.3f}", font=font(23, True), fill=INK, anchor="mb")
        draw.text((center, bottom + 18), f"s={s}", font=font(26, True), fill=MUTED, anchor="ma")
    draw.text((150, 205), "橙：正方格", font=font(28, True), fill=CORAL)
    draw.text((400, 205), "青：三角格", font=font(28, True), fill=CYAN)
    draw.text((150, 835), "四个 s 值的最低点都在三角格", font=font(29, True), fill=GREEN)
    return image


def scene_well_square(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "窄井势 · 正方格", "latticeenergy")
    draw_title(image, "井底半径 = 1", (85, 125), size=58, accent=GOLD)
    draw_lattice_panel(image, (100, 250, 900, 790), 0.0, 1.0, CORAL, "正方格：4 个邻居踩中", ring=1.0)
    draw_lattice_panel(image, (1020, 250, 1820, 790), 0.5, math.sqrt(3.0) / 2.0, CYAN, "三角格：没有踩中", ring=1.0)
    square = lattice_energy(0.0, 1.0, "well", 1.0)
    tri = lattice_energy(0.5, math.sqrt(3.0) / 2.0, "well", 1.0)
    draw = ImageDraw.Draw(image)
    draw.text((120, 820), f"E = {square:.3f}", font=font(36, True), fill=CORAL)
    draw.text((1040, 820), f"E = {tri:.3f}", font=font(36, True), fill=CYAN)
    draw.text((960, 450), "<", font=font(70, True), fill=GOLD, anchor="mm")
    return image


def scene_well_triangular(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "窄井势 · 三角格", "latticeenergy")
    draw_title(image, "井底半径 ≈ 1.0746", (85, 125), size=58, accent=GOLD)
    radius = math.sqrt(2.0 / math.sqrt(3.0))
    draw_lattice_panel(image, (100, 250, 900, 790), 0.0, 1.0, CORAL, "正方格：没有踩中", ring=radius)
    draw_lattice_panel(image, (1020, 250, 1820, 790), 0.5, math.sqrt(3.0) / 2.0, CYAN, "三角格：6 个邻居踩中", ring=radius)
    square = lattice_energy(0.0, 1.0, "well", radius)
    tri = lattice_energy(0.5, math.sqrt(3.0) / 2.0, "well", radius)
    draw = ImageDraw.Draw(image)
    draw.text((120, 820), f"E = {square:.3f}", font=font(36, True), fill=CORAL)
    draw.text((1040, 820), f"E = {tri:.3f}", font=font(36, True), fill=CYAN)
    draw.text((960, 450), ">", font=font(70, True), fill=GOLD, anchor="mm")
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "边界与互动", "latticeenergy")
    draw = ImageDraw.Draw(image)
    draw_title(image, "格点里的规律，\n不是全部答案", (90, 175), size=66, accent=GOLD)
    cards = (
        ("已知", "完全单调势的格点比较", CYAN),
        ("反例", "窄井势让谷底搬家", GOLD),
        ("更强", "任意点布的普适最优性", CORAL),
    )
    for index, (label, detail, color) in enumerate(cards):
        top = 220 + index * 180
        panel(draw, (780, top, 1815, top + 145), fill=PANEL, outline=color)
        draw.text((820, top + 28), label, font=font(38, True), fill=color)
        draw.text((970, top + 35), detail, font=font(30), fill=INK)
    draw_badge(image, "互动实验 · 格点能量地图", (95, 570), CYAN)
    text_block(image, (95, 655), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    text_block(image, (95, 720), "实验演示不代替证明", size=30, color=CORAL, bold=True)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_gaussian, scene_nearest,
    scene_power, scene_well_square, scene_well_triangular, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    tri = (0.5, math.sqrt(3.0) / 2.0)
    square = (0.0, 1.0)
    assert abs(lattice_energy(*tri, "gauss", 1.0) - 0.1596) < 0.001
    assert abs(lattice_energy(*square, "gauss", 1.0) - 0.1803) < 0.001
    assert abs(lattice_energy(*tri, "riesz", 4.0) - 5.783) < 0.02
    assert abs(lattice_energy(*square, "riesz", 4.0) - 6.027) < 0.02
    assert abs(lattice_energy(*square, "well", 1.0) + 4.0) < 1e-6
    assert lattice_energy(*square, "well", 1.0) < lattice_energy(*tri, "well", 1.0)
    radius = math.sqrt(2.0 / math.sqrt(3.0))
    assert lattice_energy(*tri, "well", radius) < lattice_energy(*square, "well", radius)
    assert heatmap("gauss", 1.0).size == (72, 64)


EPISODE = {
    "id": "latticeenergy",
    "title": "格点能量地图：谁是最放松的队形？",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 34.0,
    "self_test": self_test,
}
