#!/usr/bin/env python3
"""Billiards: an 82-second animation of reflection, caustics, and unfolding."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, VIOLET,
    arrow, clamp, compose_frame, dashed_line, draw_badge, draw_formula,
    draw_header, draw_title, ease, font, new_canvas, panel, text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "同一颗球，三种命运？", "narration": "同一颗球，换张桌子，轨迹为什么变混乱？"},
    {"start": 7.0, "end": 16.0, "subtitle": "入射角等于反射角。", "narration": "碰到桌边，入射角等于反射角；只翻转速度的法向分量。"},
    {"start": 16.0, "end": 27.0, "subtitle": "圆：弦切同心小圆。", "narration": "圆桌里，每条弦到圆心的距离都相同。路径围出一圈小圆焦散，规则被一层层保存下来。"},
    {"start": 27.0, "end": 39.0, "subtitle": "椭圆：共焦焦散线。", "narration": "椭圆里，路径与共焦椭圆或双曲线相切。用多个反弹点拟合焦散，可以看到整齐的包络。"},
    {"start": 39.0, "end": 50.0, "subtitle": "体育场：规则轨道与混沌并存。", "narration": "体育场把直边和半圆接在一起。许多轨道不再贴合同一条焦散，长期轨迹更容易混在一起。"},
    {"start": 50.0, "end": 61.0, "subtitle": "微扰圆：边界有序，内部复杂。", "narration": "轻扰圆桌，近边界轨道还能有序，内部却先出现混沌。"},
    {"start": 61.0, "end": 72.0, "subtitle": "展开：折线变直线。", "narration": "三角形可镜像展开，折线变直线；无理角弱混合不是有限动画能证明的。"},
    {"start": 72.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：台球桌", "narration": "打开台球桌实验，换形状、拖方向，看轨道怎样活下来或散开。"},
]


def cross2(first: np.ndarray, second: np.ndarray) -> float:
    return float(first[0] * second[1] - first[1] * second[0])


def screen_point(point, center, scale):
    return center[0] + float(point[0]) * scale, center[1] - float(point[1]) * scale


def reflect(velocity: np.ndarray, normal: np.ndarray) -> np.ndarray:
    normal = normal / np.linalg.norm(normal)
    result = velocity - 2.0 * float(np.dot(velocity, normal)) * normal
    return result / np.linalg.norm(result)


@lru_cache(maxsize=1)
def circle_path() -> np.ndarray:
    position = np.array((0.12, 0.08), dtype=np.float64)
    velocity = np.array((0.82, 0.57), dtype=np.float64)
    velocity /= np.linalg.norm(velocity)
    points = [position.copy()]
    for _ in range(90):
        projection = float(np.dot(position, velocity))
        constant = float(np.dot(position, position) - 1.0)
        distance = -projection + math.sqrt(max(0.0, projection * projection - constant))
        position = position + distance * velocity
        points.append(position.copy())
        velocity = reflect(velocity, position)
    return np.asarray(points)


@lru_cache(maxsize=1)
def circle_caustic_radius() -> float:
    points = circle_path()
    distances = [abs(cross2(a, b)) / np.linalg.norm(b - a) for a, b in zip(points[1:-1], points[2:])]
    return float(np.median(distances))


@lru_cache(maxsize=1)
def ellipse_path() -> tuple[np.ndarray, float, float]:
    semi_a, semi_b = 1.0, 0.58
    position = np.array((0.12567548302245743, 0.8002246874374321))
    velocity = np.array((0.7006507902769289, -0.7135043588404454))
    velocity /= np.linalg.norm(velocity)
    points = [position.copy()]
    for _ in range(90):
        quadratic = (velocity[0] / semi_a) ** 2 + (velocity[1] / semi_b) ** 2
        linear = 2.0 * (position[0] * velocity[0] / semi_a**2 + position[1] * velocity[1] / semi_b**2)
        constant = (position[0] / semi_a) ** 2 + (position[1] / semi_b) ** 2 - 1.0
        distance = (-linear + math.sqrt(linear * linear - 4.0 * quadratic * constant)) / (2.0 * quadratic)
        position = position + distance * velocity
        points.append(position.copy())
        normal = np.array((position[0] / semi_a**2, position[1] / semi_b**2))
        velocity = reflect(velocity, normal)
    points = np.asarray(points)
    lines = []
    for first, second in zip(points[1:-1], points[2:]):
        tangent = second - first
        normal = np.array((-tangent[1], tangent[0]))
        normal /= np.linalg.norm(normal)
        lines.append((normal[0], normal[1], -float(np.dot(normal, first))))
    lines = np.asarray(lines)
    matrix = np.column_stack((lines[:, 0] ** 2, lines[:, 1] ** 2))
    squared_axes = np.linalg.lstsq(matrix, lines[:, 2] ** 2, rcond=None)[0]
    return points, math.sqrt(max(0.0, squared_axes[0])), math.sqrt(max(0.0, squared_axes[1]))


@lru_cache(maxsize=1)
def stadium_path() -> np.ndarray:
    half_length = 1.0
    position = np.array((-0.15, 0.12), dtype=np.float64)
    velocity = np.array((0.93, 0.37), dtype=np.float64)
    velocity /= np.linalg.norm(velocity)
    points = [position.copy()]
    for _ in range(110):
        candidates = []
        if velocity[1] > 1e-12:
            distance = (1.0 - position[1]) / velocity[1]
            hit_x = position[0] + distance * velocity[0]
            if -half_length <= hit_x <= half_length:
                candidates.append((distance, np.array((0.0, 1.0))))
        if velocity[1] < -1e-12:
            distance = (-1.0 - position[1]) / velocity[1]
            hit_x = position[0] + distance * velocity[0]
            if -half_length <= hit_x <= half_length:
                candidates.append((distance, np.array((0.0, -1.0))))
        for center_x in (-half_length, half_length):
            offset = position - np.array((center_x, 0.0))
            projection = float(np.dot(offset, velocity))
            constant = float(np.dot(offset, offset) - 1.0)
            discriminant = projection * projection - constant
            if discriminant < 0.0:
                continue
            distance = -projection + math.sqrt(max(0.0, discriminant))
            hit_x = position[0] + distance * velocity[0]
            if distance > 1e-8 and ((center_x > 0 and hit_x >= half_length) or (center_x < 0 and hit_x <= -half_length)):
                hit = position + distance * velocity - np.array((center_x, 0.0))
                candidates.append((distance, hit))
        distance, normal = min(candidates, key=lambda item: item[0])
        position = position + distance * velocity
        points.append(position.copy())
        velocity = reflect(velocity, normal)
    return np.asarray(points)


def bumpy_radius(theta: float, epsilon: float) -> float:
    return 1.0 + epsilon * math.cos(3.0 * theta)


@lru_cache(maxsize=4)
def bumpy_path(epsilon: float) -> np.ndarray:
    position = np.array((0.66, 0.22), dtype=np.float64)
    velocity = np.array((0.76, 0.65), dtype=np.float64)
    velocity /= np.linalg.norm(velocity)
    points = [position.copy()]
    for _ in range(85):
        def boundary_distance(distance: float) -> float:
            point = position + distance * velocity
            theta = math.atan2(point[1], point[0])
            return float(np.linalg.norm(point) - bumpy_radius(theta, epsilon))

        low, high = 1e-9, 3.0
        while boundary_distance(high) < 0.0:
            high *= 2.0
        for _ in range(55):
            middle = (low + high) / 2.0
            if boundary_distance(middle) < 0.0:
                low = middle
            else:
                high = middle
        position = position + ((low + high) / 2.0) * velocity
        points.append(position.copy())
        theta = math.atan2(position[1], position[0])
        radius = bumpy_radius(theta, epsilon)
        derivative = (bumpy_radius(theta + 1e-5, epsilon) - bumpy_radius(theta - 1e-5, epsilon)) / 2e-5
        cosine, sine = math.cos(theta), math.sin(theta)
        normal = np.array((cosine + derivative / radius * sine, sine - derivative / radius * cosine))
        velocity = reflect(velocity, normal)
    return np.asarray(points)


def boundary_points(kind: str, epsilon: float = 0.04) -> np.ndarray:
    theta = np.linspace(0.0, 2.0 * math.pi, 360)
    if kind == "circle":
        return np.column_stack((np.cos(theta), np.sin(theta)))
    if kind == "ellipse":
        return np.column_stack((np.cos(theta), 0.58 * np.sin(theta)))
    if kind == "bumpy":
        radius = 1.0 + epsilon * np.cos(3.0 * theta)
        return np.column_stack((radius * np.cos(theta), radius * np.sin(theta)))
    half_length = 1.0
    top = np.column_stack((np.linspace(-half_length, half_length, 50), np.ones(50)))
    right_angle = np.linspace(math.pi / 2.0, -math.pi / 2.0, 70)
    right = np.column_stack((half_length + np.cos(right_angle), np.sin(right_angle)))
    bottom = np.column_stack((np.linspace(half_length, -half_length, 50), -np.ones(50)))
    left_angle = np.linspace(-math.pi / 2.0, -3.0 * math.pi / 2.0, 70)
    left = np.column_stack((-half_length + np.cos(left_angle), np.sin(left_angle)))
    return np.vstack((top, right, bottom, left))


def draw_boundary(image: Image.Image, kind: str, center, scale: float, color=MUTED, width: int = 4, epsilon: float = 0.04) -> None:
    points = [screen_point(point, center, scale) for point in boundary_points(kind, epsilon)]
    ImageDraw.Draw(image).line(points, fill=color, width=width, joint="curve")


def draw_path(image: Image.Image, points: np.ndarray, center, scale: float, color=CYAN, width: int = 4, progress: float = 1.0) -> None:
    progress = clamp(progress)
    count = max(2, int(math.ceil(len(points) * progress)))
    screen = [screen_point(point, center, scale) for point in points[:count]]
    ImageDraw.Draw(image).line(screen, fill=color, width=width, joint="curve")


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题：形状改变动力学", "billiard")
    draw = ImageDraw.Draw(image)
    draw_title(image, "同一颗球，\n三种命运？", (90, 175), size=72, accent=GOLD)
    text_block(image, (96, 420), "反射定律不变\n桌面边界改变", size=34, color=MUTED, spacing=52)
    kinds = ("circle", "ellipse", "stadium")
    colors = (CYAN, GOLD, CORAL)
    for index, (kind, color) in enumerate(zip(kinds, colors)):
        left = 650 + index * 410
        panel(draw, (left, 190, left + 370, 820), fill=PANEL)
        center = (left + 185, 505)
        draw_boundary(image, kind, center, 145, color=color, width=5)
        path = {"circle": circle_path(), "ellipse": ellipse_path()[0], "stadium": stadium_path()}[kind]
        draw_path(image, path[:45], center, 145, color=color, width=3, progress=ease((local - index * 0.45) / 4.2))
        draw.text((left + 185, 760), ("圆", "椭圆", "体育场")[index], font=font(30, True), fill=color, anchor="mm")
    return image


def scene_reflection(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "规则：反射", "billiard")
    draw = ImageDraw.Draw(image)
    draw_title(image, "只翻转法向分量", (85, 150), size=60, accent=CYAN)
    draw_formula(image, "v′ = v − 2(v·n)n", (90, 320), size=43, color=INK)
    text_block(image, (92, 420), "n：法线\nt：切线\nv·t 保持不变", size=31, color=MUTED, spacing=52)
    center, scale = (1240, 470), 300.0
    start = np.array((-1.55, -1.05))
    hit = np.array((0.0, 0.0))
    end = np.array((1.55, -1.05))
    boundary_left, boundary_right = screen_point((-1.9, 0), center, scale), screen_point((1.9, 0), center, scale)
    draw.line((boundary_left, boundary_right), fill=MUTED, width=7)
    dashed_line(draw, screen_point((0, -1.45), center, scale), screen_point((0, 1.25), center, scale), GOLD, 3, 13)
    draw.text(screen_point((0.08, 1.18), center, scale), "n", font=font(30, True), fill=GOLD)
    draw.text(screen_point((1.72, 0.12), center, scale), "t", font=font(30, True), fill=CYAN)
    phase = clamp(local / 5.0)
    if phase < 0.5:
        position = start + (hit - start) * ease(phase * 2.0)
    else:
        position = hit + (end - hit) * ease((phase - 0.5) * 2.0)
    arrow(draw, screen_point(start, center, scale), screen_point(hit, center, scale), CORAL, 6)
    arrow(draw, screen_point(hit, center, scale), screen_point(end, center, scale), CYAN, 6)
    ball = screen_point(position, center, scale)
    draw.ellipse((ball[0] - 14, ball[1] - 14, ball[0] + 14, ball[1] + 14), fill=INK, outline=GOLD, width=4)
    draw.text((1120, 805), "入射角 = 反射角", font=font(36, True), fill=INK, anchor="mm")
    return image


def scene_circle(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "圆桌：不变焦散", "billiard")
    draw = ImageDraw.Draw(image)
    draw_title(image, "弦，始终\n贴着同一圈", (85, 170), size=64, accent=CYAN)
    draw_formula(image, "dist(O, chord) = const", (90, 405), size=34, color=MUTED)
    center, scale = (1270, 510), 315.0
    draw_boundary(image, "circle", center, scale, color=MUTED, width=5)
    if local > 4.0:
        radius = circle_caustic_radius() * scale
        draw.ellipse((center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius), outline=GOLD, width=5)
        draw.text((center[0], center[1]), "焦散圆", font=font(30, True), fill=GOLD, anchor="mm")
    draw_path(image, circle_path(), center, scale, color=CYAN, width=4, progress=ease(local / 8.2))
    draw_badge(image, "90 次反弹 · 固定初始状态", (90, 650), CYAN)
    return image


def scene_ellipse(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "椭圆：切线包络", "billiard")
    draw = ImageDraw.Draw(image)
    draw_title(image, "路径与焦散\n相切", (85, 170), size=64, accent=GOLD)
    draw_formula(image, "x²/A² + y²/B² = 1", (90, 405), size=37, color=MUTED)
    text_block(image, (92, 490), "多个轨迹直线\n拟合公共包络", size=30, color=MUTED, spacing=48)
    center, scale = (1260, 510), 330.0
    draw_boundary(image, "ellipse", center, scale, color=MUTED, width=5)
    points, semi_a, semi_b = ellipse_path()
    if local > 4.5:
        theta = np.linspace(0.0, 2.0 * math.pi, 240)
        caustic = np.column_stack((semi_a * np.cos(theta), semi_b * np.sin(theta)))
        draw_path(image, caustic, center, scale, color=GOLD, width=5)
    draw_path(image, points, center, scale, color=CYAN, width=4, progress=ease(local / 8.4))
    draw_badge(image, f"拟合焦散：A={semi_a:.3f}, B={semi_b:.3f}", (90, 690), GOLD)
    return image


def scene_stadium(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "体育场：混沌桌面", "billiard")
    draw = ImageDraw.Draw(image)
    draw_title(image, "直边与半圆\n把轨道搅散", (85, 170), size=62, accent=CORAL)
    text_block(image, (92, 420), "少数特殊轨道仍有规律\n一般轨迹更难分层", size=30, color=MUTED, spacing=50)
    center, scale = (1260, 510), 300.0
    draw_boundary(image, "stadium", center, scale, color=MUTED, width=5)
    draw_path(image, stadium_path(), center, scale, color=CORAL, width=3, progress=ease(local / 8.7))
    if local > 6.0:
        for index in range(0, len(stadium_path()) - 1, 9):
            point = screen_point(stadium_path()[index], center, scale)
            draw.ellipse((point[0] - 3, point[1] - 3, point[0] + 3, point[1] + 3), fill=GOLD)
    draw_badge(image, "110 次反弹 · 同一确定性规则", (90, 670), CORAL)
    return image


def scene_bumpy(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "微扰圆：稳定与混沌共存", "billiard")
    draw_title(image, "轻轻一推，层次改变", (85, 135), size=58, accent=VIOLET)
    draw = ImageDraw.Draw(image)
    epsilons = (0.0, 0.02, 0.04)
    colors = (CYAN, GOLD, CORAL)
    for index, (epsilon, color) in enumerate(zip(epsilons, colors)):
        left = 90 + index * 600
        panel(draw, (left, 265, left + 550, 825), fill=PANEL)
        center = (left + 275, 545)
        draw_boundary(image, "bumpy", center, 205, color=MUTED, width=4, epsilon=epsilon)
        draw_path(image, bumpy_path(epsilon), center, 205, color=color, width=3, progress=ease((local - index * 0.35) / 7.3))
        draw.text((left + 275, 770), f"ε = {epsilon:.2f}", font=font(30, True), fill=color, anchor="mm")
    draw.text((1830, 205), "近边界结构可延续，内部可先变得复杂", font=font(27), fill=MUTED, anchor="ra")
    return image


def reflect_point(point: np.ndarray, first: np.ndarray, second: np.ndarray) -> np.ndarray:
    direction = second - first
    projection = first + float(np.dot(point - first, direction) / np.dot(direction, direction)) * direction
    return 2.0 * projection - point


@lru_cache(maxsize=1)
def unfolded_triangles() -> tuple[tuple[np.ndarray, ...], int]:
    height = 2.0 / math.sqrt(3.0)
    original = np.array(((-1.0, -height / 2.0), (1.0, -height / 2.0), (-1.0, height / 2.0)))
    output = []
    seen = set()

    def visit(triangle: np.ndarray, depth: int) -> None:
        key = tuple(np.round(np.mean(triangle, axis=0), 3))
        if key in seen:
            return
        seen.add(key)
        output.append(triangle)
        if depth == 0:
            return
        for first, second in ((0, 1), (1, 2), (2, 0)):
            reflected = triangle.copy()
            third = 3 - first - second
            reflected[third] = reflect_point(triangle[third], triangle[first], triangle[second])
            visit(reflected, depth - 1)

    visit(original, 2)
    return tuple(output), len(seen)


def scene_unfolding(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "三角形：展开", "billiard")
    draw = ImageDraw.Draw(image)
    draw_title(image, "把折线，\n摊成直线", (85, 170), size=64, accent=GREEN)
    text_block(image, (92, 420), "沿碰撞边镜像复制\n每次反射变成穿越边", size=30, color=MUTED, spacing=50)
    draw_badge(image, "有理角：30°–60°–90°", (92, 640), GREEN)
    text_block(image, (92, 725), "无理角与弱混合\n不能由有限动画判定", size=27, color=CORAL, spacing=42)
    center, scale = (1270, 510), 245.0
    triangles, _ = unfolded_triangles()
    reveal = int(clamp((local - 0.4) / 5.2) * len(triangles))
    for index, triangle in enumerate(triangles[:reveal]):
        points = [screen_point(point, center, scale) for point in triangle]
        color = (22, 62, 57) if index % 2 == 0 else (45, 39, 24)
        draw.polygon(points, fill=color)
        draw.line(points + [points[0]], fill=GREEN if index == 0 else GRID, width=4 if index == 0 else 2)
    progress = ease((local - 4.0) / 5.5)
    start, end = np.array((-2.25, -1.15)), np.array((2.25, 1.15))
    shown = start + (end - start) * progress
    arrow(draw, screen_point(start, center, scale), screen_point(shown, center, scale), GOLD, 6)
    draw.text((1830, 205), "展开图中的直线 = 原桌中的折线轨迹", font=font(27), fill=MUTED, anchor="ra")
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "billiard")
    draw = ImageDraw.Draw(image)
    draw_title(image, "换一张桌子，\n换一种长期行为", (90, 175), size=68, accent=GOLD)
    text_block(image, (96, 430), "去实验里拖出方向\n看轨迹留下什么", size=36, color=INK, spacing=56)
    draw_badge(image, "互动实验 · 台球桌", (96, 625), CYAN)
    text_block(image, (96, 710), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    for index, kind in enumerate(("circle", "ellipse", "stadium")):
        center = (1430, 330 + index * 190)
        draw_boundary(image, kind, center, 92, color=(CYAN, GOLD, CORAL)[index], width=4)
        path = {"circle": circle_path(), "ellipse": ellipse_path()[0], "stadium": stadium_path()}[kind]
        draw_path(image, path[:60], center, 92, color=(CYAN, GOLD, CORAL)[index], width=2, progress=ease(local / 4.0))
    return image


RENDERERS = [
    scene_hook, scene_reflection, scene_circle, scene_ellipse,
    scene_stadium, scene_bumpy, scene_unfolding, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    assert len(SCENES) == len(RENDERERS) == 8
    assert circle_path().shape == (91, 2)
    assert 0.0 < circle_caustic_radius() < 1.0
    points, semi_a, semi_b = ellipse_path()
    assert points.shape == (91, 2) and 0.0 < semi_b < semi_a < 1.0
    assert stadium_path().shape == (111, 2)
    assert all(bumpy_path(value).shape == (86, 2) for value in (0.0, 0.02, 0.04))
    assert unfolded_triangles()[1] >= 9
    print("billiard self-test passed: reflection, caustics, stadium, perturbation, unfolding")


EPISODE = {
    "id": "billiard",
    "title": "台球桌：规则相同，命运不同",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 31.0,
    "self_test": self_test,
}
