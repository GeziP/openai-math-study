#!/usr/bin/env python3
"""Mahler: an 80-second animation of convex bodies and their polars."""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    compose_frame, dashed_line, draw_badge, draw_formula, draw_grid,
    draw_header, draw_title, ease, font, mix, new_canvas, panel, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "一个形状变大，它的对偶一定变小吗？", "narration": "形状和它的对偶，一个变大，另一个会变小吗？"},
    {"start": 7.0, "end": 17.0, "subtitle": "极体 K°：所有满足 ⟨x,y⟩≤1 的点 y。", "narration": "极体由一条约束定义：对K里的每个x，点y与x的内积都不超过一。"},
    {"start": 17.0, "end": 28.0, "subtitle": "拉伸和剪切改变面积，却保持面积乘积。", "narration": "把正方形拉伸、剪切，K的面积变了，极体的面积反向变化，乘积始终是八。"},
    {"start": 28.0, "end": 39.0, "subtitle": "正 n 边形的乘积：n²sin²(π/n)。", "narration": "对正n边形，面积乘积有公式：n平方乘sin平方π除以n。边数越多，乘积越接近π平方。"},
    {"start": 39.0, "end": 50.0, "subtitle": "对称图形中，平行四边形给出最小值 8。", "narration": "二维中心对称图形中，最小值是八，由平行四边形取到。圆则趋近九点八七。"},
    {"start": 50.0, "end": 61.0, "subtitle": "去掉对称要求，三角形把最小值降到 6.75。", "narration": "去掉中心对称，三角形只有六点七五。把三角形和镜像拼成六边形，又回到九。"},
    {"start": 61.0, "end": 71.0, "subtitle": "边数增加，乘积从下方趋近 π²。", "narration": "把正多边形的边数一路增加，它们越来越像圆，乘积也从下方趋近π平方。"},
    {"start": 71.0, "end": 80.0, "subtitle": "数学小白导览 · 互动实验：正多边形与它的对偶", "narration": "打开实验，拖顶点、看极体。二维动画不能证明高维Mahler猜想。"},
]


def regular_polygon(n: int, radius: float = 1.5, phase: float = math.pi / 2.0) -> np.ndarray:
    angles = phase + 2.0 * math.pi * np.arange(n) / n
    return np.column_stack((radius * np.cos(angles), radius * np.sin(angles)))


def square() -> np.ndarray:
    return np.asarray(((-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)))


def polygon_area(vertices) -> float:
    values = np.asarray(vertices, dtype=np.float64)
    return abs(float(np.dot(values[:, 0], np.roll(values[:, 1], -1)) - np.dot(values[:, 1], np.roll(values[:, 0], -1)))) / 2.0


def polar(vertices, center=(0.0, 0.0)) -> np.ndarray:
    values = np.asarray(vertices, dtype=np.float64)
    origin = np.asarray(center, dtype=np.float64)
    result = []
    for index in range(len(values)):
        edge = values[(index + 1) % len(values)] - values[index]
        length = float(np.linalg.norm(edge))
        normal = np.asarray((edge[1], -edge[0])) / length
        distance = float(np.dot(normal, values[index] - origin))
        if distance <= 1e-10:
            raise ValueError("Polar requires the origin to be strictly inside")
        result.append(normal / distance)
    return np.asarray(result)


def affine(vertices, amount: float) -> np.ndarray:
    matrix = np.asarray(((1.0 + 0.35 * amount, 0.55 * amount), (0.0, 1.0 - 0.12 * amount)))
    return np.asarray(vertices) @ matrix.T


def draw_shape_pair(image, box, vertices, dual, center=(0.0, 0.0), xlim=(-2.2, 2.2), ylim=(-2.2, 2.2)):
    left, top, right, bottom = box

    def project(point):
        x, y = point
        return (
            left + (x - xlim[0]) / (xlim[1] - xlim[0]) * (right - left),
            bottom - (y - ylim[0]) / (ylim[1] - ylim[0]) * (bottom - top),
        )

    draw = ImageDraw.Draw(image)
    dual_points = [project(point + np.asarray(center)) for point in dual]
    body_points = [project(point) for point in vertices]
    draw.polygon(dual_points, fill=(56, 35, 39))
    draw.line(dual_points + [dual_points[0]], fill=CORAL, width=5, joint="curve")
    draw.polygon(body_points, fill=(18, 58, 64))
    draw.line(body_points + [body_points[0]], fill=CYAN, width=5, joint="curve")
    for point in body_points:
        x, y = point
        draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=INK)
    for point in dual_points:
        x, y = point
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=CORAL)
    cx, cy = project(center)
    draw.line((cx - 12, cy, cx + 12, cy), fill=INK, width=2)
    draw.line((cx, cy - 12, cx, cy + 12), fill=INK, width=2)


def metrics(vertices, center=(0.0, 0.0)):
    dual = polar(vertices, center)
    area = polygon_area(vertices)
    dual_area = polygon_area(dual)
    return dual, area, dual_area, area * dual_area


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "mahler")
    draw = ImageDraw.Draw(image)
    draw_title(image, "一个变大，\n另一个变小？", (90, 180), size=70, accent=GOLD)
    text_block(image, (95, 445), "蓝：K\n橙：极体 K°", size=36, color=MUTED, spacing=56)
    draw_badge(image, "Mahler 体积", (95, 635), CYAN)
    amount = 0.5 - 0.5 * math.cos(local * 0.9)
    vertices = affine(square(), amount)
    dual, area, dual_area, product = metrics(vertices)
    draw_shape_pair(image, (720, 165, 1825, 825), vertices, dual, xlim=(-1.9, 2.0), ylim=(-1.8, 1.8))
    draw.text((760, 175), f"|K|={area:.3f}", font=font(32, True), fill=CYAN)
    draw.text((760, 225), f"|K°|={dual_area:.3f}", font=font(32, True), fill=CORAL)
    draw.text((760, 775), f"乘积 {product:.3f}", font=font(38, True), fill=GOLD)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "极体定义", "mahler")
    draw_title(image, "用一条约束，造出对偶形状", (85, 130), size=54, accent=CYAN)
    vertices = square()
    dual, area, dual_area, product = metrics(vertices)
    draw_shape_pair(image, (110, 245, 1050, 825), vertices, dual)
    panel(draw := ImageDraw.Draw(image), (1120, 235, 1825, 825), fill=PANEL)
    draw_formula(image, "K°={y: ⟨x,y⟩≤1}", (1170, 290), size=39, color=INK)
    draw.text((1170, 365), "对所有 x∈K 成立", font=font(29), fill=MUTED)
    draw_formula(image, "|K| = 4", (1170, 465), size=48, color=CYAN)
    draw_formula(image, "|K°| = 2", (1170, 545), size=48, color=CORAL)
    draw_formula(image, "乘积 = 8", (1170, 650), size=56, color=GOLD)
    draw.text((150, 780), "正方形", font=font(30, True), fill=CYAN)
    draw.text((150, 825), "极体是转了 45° 的正方形", font=font(25), fill=CORAL)
    return image


def scene_affine(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "仿射不变性", "mahler")
    draw_title(image, "拉伸、剪切，乘积不动", (85, 125), size=58, accent=VIOLET)
    amount = ease(local / duration)
    vertices = affine(square(), amount)
    dual, area, dual_area, product = metrics(vertices)
    draw_shape_pair(image, (100, 235, 1180, 820), vertices, dual, xlim=(-1.8, 2.1), ylim=(-1.7, 1.7))
    panel(draw := ImageDraw.Draw(image), (1260, 250, 1825, 815), fill=PANEL)
    draw_formula(image, "|AK|=|det A||K|", (1300, 300), size=31, color=CYAN)
    draw_formula(image, "|(AK)°|=|K°|/|det A|", (1300, 375), size=28, color=CORAL)
    draw.text((1300, 485), f"|K|   {area:.3f}", font=font(38, True), fill=CYAN)
    draw.text((1300, 555), f"|K°|  {dual_area:.3f}", font=font(38, True), fill=CORAL)
    draw.text((1300, 665), f"乘积 {product:.3f}", font=font(48, True), fill=GOLD)
    draw.text((1300, 755), "平行四边形都取 8", font=font(27), fill=MUTED)
    return image


def scene_regular(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "正多边形", "mahler")
    draw_title(image, "边数越多，越接近圆", (85, 125), size=58, accent=GOLD)
    stages = (3, 4, 6, 12, 48)
    index = min(len(stages) - 1, int(local / (duration / len(stages))))
    n = stages[index]
    vertices = regular_polygon(n)
    dual, area, dual_area, product = metrics(vertices)
    draw_shape_pair(image, (100, 240, 1180, 825), vertices, dual)
    panel(draw := ImageDraw.Draw(image), (1260, 250, 1825, 815), fill=PANEL)
    draw.text((1300, 300), f"n = {n}", font=font(58, True), fill=GOLD)
    draw_formula(image, "n² sin²(π/n)", (1300, 405), size=37, color=CYAN)
    draw.text((1300, 510), f"|K|   {area:.3f}", font=font(34, True), fill=CYAN)
    draw.text((1300, 575), f"|K°|  {dual_area:.3f}", font=font(34, True), fill=CORAL)
    draw.text((1300, 680), f"乘积 {product:.4f}", font=font(44, True), fill=INK)
    return image


def scene_symmetric(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "对称情形", "mahler")
    draw_title(image, "中心对称：最小是 8", (85, 125), size=58, accent=GREEN)
    examples = (("平行四边形", square(), 8.0, CYAN), ("正六边形", regular_polygon(6), 9.0, GOLD), ("圆（48 边形）", regular_polygon(48), None, VIOLET))
    for index, (label, vertices, expected, color) in enumerate(examples):
        left = 70 + index * 620
        dual, area, dual_area, product = metrics(vertices)
        draw_shape_pair(image, (left, 285, left + 560, 735), vertices, dual)
        draw = ImageDraw.Draw(image)
        draw.text((left + 20, 220), label, font=font(31, True), fill=color)
        draw.text((left + 20, 770), f"乘积 {product:.4f}", font=font(32, True), fill=INK)
        if expected is not None:
            draw.text((left + 20, 825), f"理论值 {expected:g}", font=font(25), fill=MUTED)
    return image


def scene_general(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "去掉对称", "mahler")
    draw_title(image, "三角形更小：6.75", (85, 125), size=58, accent=CORAL)
    triangle = regular_polygon(3)
    hull = regular_polygon(6)
    dual_tri, area_tri, dual_area_tri, product_tri = metrics(triangle)
    dual_hex, area_hex, dual_area_hex, product_hex = metrics(hull)
    draw_shape_pair(image, (90, 250, 880, 805), triangle, dual_tri)
    draw_shape_pair(image, (1010, 250, 1800, 805), hull, dual_hex)
    draw = ImageDraw.Draw(image)
    draw.text((110, 205), "一般图形：三角形", font=font(34, True), fill=CYAN)
    draw.text((1030, 205), "补上镜像：正六边形", font=font(34, True), fill=GOLD)
    draw.text((110, 825), f"|K||K°| = {product_tri:.2f}", font=font(38, True), fill=CORAL)
    draw.text((1030, 825), f"|K||K°| = {product_hex:.2f}", font=font(38, True), fill=GOLD)
    return image


def scene_upper(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "上界", "mahler")
    draw_title(image, "圆给出最大值 π²", (85, 125), size=58, accent=VIOLET)
    ns = np.arange(3, 97)
    products = ns.astype(np.float64) ** 2 * np.sin(math.pi / ns) ** 2
    box = (150, 260, 1780, 790)
    draw_grid(image, box, (3, 96), (6.5, 10.1), nx=6, ny=4, xlabel="正多边形的边数 n", ylabel="面积乘积", label_size=22)
    draw = ImageDraw.Draw(image)
    _, pi_y = box[0], box[3] - (math.pi ** 2 - 6.5) / 3.6 * (box[3] - box[1])
    dashed_line(draw, (box[0], pi_y), (box[2], pi_y), GOLD, 3, 12)
    progress = ease(local / duration)
    count = max(2, int(len(ns) * progress))
    points = [
        (
            box[0] + (float(n) - 3.0) / 93.0 * (box[2] - box[0]),
            box[3] - (float(value) - 6.5) / 3.6 * (box[3] - box[1]),
        )
        for n, value in zip(ns[:count], products[:count], strict=True)
    ]
    draw.line(points, fill=CYAN, width=5, joint="curve")
    draw.text((160, 205), f"n={ns[count - 1]}，乘积 {products[count - 1]:.4f}", font=font(32, True), fill=CYAN)
    draw.text((1770, pi_y - 38), "π² ≈ 9.8696", font=font(30, True), fill=GOLD, anchor="ra")
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "mahler")
    draw = ImageDraw.Draw(image)
    draw_title(image, "形状与对偶，\n一起变化", (90, 175), size=68, accent=GOLD)
    cards = (("仿射", "乘积不变", CYAN), ("对称", "最小值 8", GREEN), ("一般", "三角形 6.75", CORAL))
    for index, (label, detail, color) in enumerate(cards):
        top = 220 + index * 180
        panel(draw, (760, top, 1810, top + 145), fill=PANEL, outline=color)
        draw.text((800, top + 28), label, font=font(38, True), fill=color)
        draw.text((960, top + 35), detail, font=font(32), fill=INK)
    draw_badge(image, "互动实验 · 正多边形与它的对偶", (95, 570), CYAN)
    text_block(image, (95, 655), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    text_block(image, (95, 720), "二维演示不证明高维猜想", size=30, color=CORAL, bold=True)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_affine, scene_regular,
    scene_symmetric, scene_general, scene_upper, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 80.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    dual, area, dual_area, product = metrics(square())
    assert abs(area - 4.0) < 1e-9 and abs(dual_area - 2.0) < 1e-9
    assert abs(product - 8.0) < 1e-9
    assert abs(metrics(affine(square(), 0.8))[3] - 8.0) < 1e-9
    assert abs(metrics(regular_polygon(3))[3] - 6.75) < 1e-9
    assert abs(metrics(regular_polygon(6))[3] - 9.0) < 1e-9
    for n in (4, 8, 12, 40):
        assert abs(metrics(regular_polygon(n))[3] - n * n * math.sin(math.pi / n) ** 2) < 1e-9


EPISODE = {
    "id": "mahler",
    "title": "正多边形与它的对偶：Mahler 体积",
    "duration": 80.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 33.0,
    "self_test": self_test,
}
