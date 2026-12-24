#!/usr/bin/env python3
"""Crossing number: an 84-second animation of layouts and edge intersections."""
from __future__ import annotations

import math
from itertools import combinations

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    BLUE, CORAL, CYAN, GOLD, GREEN, INK, MUTED, PANEL, VIOLET,
    compose_frame, draw_badge, draw_formula, draw_header, draw_title, ease,
    font, mix, new_canvas, panel,
    text_block,
)


SCENES = [
    {"start": 0.0, "end": 7.0, "subtitle": "K5：还能更少吗？", "narration": "五个点两两相连，最少交叉几次？"},
    {"start": 7.0, "end": 17.0, "subtitle": "cr(K5)=cr(K3,3)=1。", "narration": "交叉数是所有画法的最小值；两个经典障碍图都至少一次。"},
    {"start": 17.0, "end": 28.0, "subtitle": "K5：5 → 1。", "narration": "把五边形的顶点移到新位置，交叉从五次降到一次。图没有变，几何位置改变了计数。"},
    {"start": 28.0, "end": 39.0, "subtitle": "K6：15 → 3。", "narration": "六个顶点的完全图，圆周画法有十五次交叉。好的摆位能降到三次，但搜索不一定自动找到。"},
    {"start": 39.0, "end": 50.0, "subtitle": "圆周画法：C(n,4)。", "narration": "圆周上每选四个点，就有一个交叉，所以是 n 选四；却远非最优。"},
    {"start": 50.0, "end": 61.0, "subtitle": "K3,3：9 → 1。", "narration": "三栋房子、三口井，两列画法有九个交叉。换成扎兰基维茨式摆位，可以降到一次。"},
    {"start": 61.0, "end": 72.0, "subtitle": "K8：直线 19；弯边 18。", "narration": "还要注意边能不能弯。八个顶点的完全图，直线边最少十九次；公式里的十八次，需要弯曲的边。"},
    {"start": 72.0, "end": 84.0, "subtitle": "数学小白导览 · 互动实验：交叉数游戏", "narration": "打开交叉数游戏，拖动顶点，和公式比一比。找到更少交叉时，也检查有没有点重叠或压在边上。"},
]


K5_TARGET = np.array([
    (0.7063875419525427, -0.6103495968029118),
    (0.32984454387799444, -0.27920028241675054),
    (0.6367986100104239, 0.3527498413356198),
    (0.9321466550351154, -0.8432789505404701),
    (0.40939400376846025, -0.1829684404370746),
])
K6_TARGET = np.array([
    (-0.7971498442895302, -0.7565775897350016),
    (0.3712473061867272, 0.0781432327772984),
    (-0.8391020752398695, 0.698849498850151),
    (0.7601939867661276, 0.08819026441524613),
    (-0.23524548082947905, 0.20056018604237735),
    (-0.5355770488354998, -0.376374465766971),
])
K33_TARGET = np.array([
    (-0.35463943673050746, 0.43132688750283177),
    (-0.5931798230249985, 0.7668355865897143),
    (0.6072816474163487, -0.890385475250633),
    (-0.5926187664772107, -0.9310470466939909),
    (0.17745902582617057, 0.02451536833526277),
    (-0.3400695187185674, -0.2872559963352017),
])


def complete_edges(n: int) -> tuple[tuple[int, int], ...]:
    return tuple(combinations(range(n), 2))


def bipartite_edges(m: int, n: int) -> tuple[tuple[int, int], ...]:
    return tuple((left, m + right) for left in range(m) for right in range(n))


def regular_polygon(n: int, radius: float = 0.86) -> np.ndarray:
    angles = np.linspace(-math.pi / 2.0, 3.0 * math.pi / 2.0, n, endpoint=False)
    return np.column_stack((radius * np.cos(angles), radius * np.sin(angles)))


def orientation(first: np.ndarray, second: np.ndarray, third: np.ndarray) -> float:
    return float((second[0] - first[0]) * (third[1] - first[1]) - (second[1] - first[1]) * (third[0] - first[0]))


def intersections(points: np.ndarray, edges: tuple[tuple[int, int], ...]) -> list[tuple[float, float]]:
    found = []
    for first_index, second_index in combinations(range(len(edges)), 2):
        a, b = edges[first_index]
        c, d = edges[second_index]
        if {a, b} & {c, d}:
            continue
        first, second, third, fourth = points[a], points[b], points[c], points[d]
        o1 = orientation(first, second, third)
        o2 = orientation(first, second, fourth)
        o3 = orientation(third, fourth, first)
        o4 = orientation(third, fourth, second)
        if o1 * o2 >= 0.0 or o3 * o4 >= 0.0:
            continue
        delta1, delta2 = second - first, fourth - third
        denominator = delta1[0] * delta2[1] - delta1[1] * delta2[0]
        if abs(denominator) < 1e-12:
            continue
        offset = third - first
        parameter = (offset[0] * delta2[1] - offset[1] * delta2[0]) / denominator
        found.append((float(first[0] + parameter * delta1[0]), float(first[1] + parameter * delta1[1])))
    return found


def screen_point(point, center, scale):
    return center[0] + float(point[0]) * scale, center[1] - float(point[1]) * scale


def draw_graph(image: Image.Image, points: np.ndarray, edges, center, scale: float, groups: list[int] | None = None, edge_width: int = 3, show_crossings: bool = True) -> list[tuple[float, float]]:
    draw = ImageDraw.Draw(image)
    for first, second in edges:
        draw.line((screen_point(points[first], center, scale), screen_point(points[second], center, scale)), fill=(119, 139, 163), width=edge_width)
    crossings = intersections(points, edges) if show_crossings else []
    if show_crossings:
        for point in crossings:
            x, y = screen_point(point, center, scale)
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=GOLD, outline=INK, width=1)
    palette = (CORAL, BLUE, GREEN)
    for index, point in enumerate(points):
        x, y = screen_point(point, center, scale)
        color = palette[groups[index]] if groups else CYAN
        draw.ellipse((x - 13, y - 13, x + 13, y + 13), fill=color, outline=INK, width=2)
    return crossings


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题：最少交叉几次", "crossing")
    draw = ImageDraw.Draw(image)
    draw_title(image, "边一多，\n交叉就像打结", (85, 165), size=66, accent=GOLD)
    text_block(image, (92, 420), "图不变\n摆法改变计数", size=34, color=MUTED, spacing=54)
    points = regular_polygon(5)
    panel(draw, (760, 175, 1830, 825), fill=PANEL)
    crossings = draw_graph(image, points, complete_edges(5), (1295, 500), 300, edge_width=4)
    draw.text((1295, 235), "K5 · 圆周画法", font=font(31, True), fill=CYAN, anchor="mm")
    draw.text((1295, 755), f"当前交叉 {len(crossings)}", font=font(36, True), fill=GOLD, anchor="mm")
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "定义：交叉数", "crossing")
    draw_title(image, "所有画法里的最小值", (85, 135), size=58, accent=CYAN)
    draw = ImageDraw.Draw(image)
    panel(draw, (80, 275, 920, 825), fill=PANEL)
    panel(draw, (1000, 275, 1840, 825), fill=PANEL)
    first = draw_graph(image, K5_TARGET, complete_edges(5), (500, 550), 220, edge_width=3)
    second = draw_graph(image, K33_TARGET, bipartite_edges(3, 3), (1420, 550), 210, groups=[0, 0, 0, 1, 1, 1], edge_width=3)
    draw.text((500, 320), "K5", font=font(40, True), fill=CYAN, anchor="mm")
    draw.text((1420, 320), "K3,3", font=font(40, True), fill=CYAN, anchor="mm")
    draw.text((500, 770), f"交叉 {len(first)}", font=font(30, True), fill=GOLD, anchor="mm")
    draw.text((1420, 770), f"交叉 {len(second)}", font=font(30, True), fill=GOLD, anchor="mm")
    draw_formula(image, "cr(G) = min #crossings", (930, 205), size=34, color=INK, anchor="ma")
    return image


def morph_scene(local: float, duration: float, n: int, target: np.ndarray, accent) -> Image.Image:
    image = new_canvas()
    draw_header(image, f"K{n}：移动顶点", "crossing")
    draw = ImageDraw.Draw(image)
    draw_title(image, "图没变，摆法变了", (85, 135), size=58, accent=accent)
    start = regular_polygon(n)
    amount = ease((local - 0.8) / 7.2)
    points = start + (target - start) * amount
    edges = complete_edges(n)
    panel(draw, (740, 220, 1830, 850), fill=PANEL)
    crossings = draw_graph(image, points, edges, (1285, 535), 285, edge_width=4 if n == 5 else 3)
    start_count = len(intersections(start, edges))
    draw.text((130, 300), "圆周画法", font=FONTS_SMALL, fill=MUTED)
    draw.text((130, 355), str(start_count), font=FONTS_BIG, fill=MUTED)
    draw.text((130, 520), "当前画法", font=FONTS_SMALL, fill=accent)
    draw.text((130, 575), str(len(crossings)), font=FONTS_BIG, fill=accent)
    draw_badge(image, "固定优化坐标 · 逐帧求交", (95, 760), accent)
    return image


FONTS_SMALL = font(29, True)
FONTS_BIG = font(96, True)


def scene_k5(local: float, duration: float) -> Image.Image:
    return morph_scene(local, duration, 5, K5_TARGET, GOLD)


def scene_k6(local: float, duration: float) -> Image.Image:
    return morph_scene(local, duration, 6, K6_TARGET, CORAL)


def scene_circle_formula(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "圆周画法：一个组合恒等式", "crossing")
    draw_title(image, "每四个点，贡献一个交叉", (85, 130), size=56, accent=CYAN)
    draw = ImageDraw.Draw(image)
    draw_formula(image, "C(n,4) = n(n−1)(n−2)(n−3) / 24", (90, 285), size=34, color=INK)
    points = regular_polygon(6, 0.7)
    panel(draw, (80, 385, 720, 825), fill=PANEL)
    draw_graph(image, points, complete_edges(6), (400, 605), 175, edge_width=2)
    draw.text((400, 430), "K6：15 个交叉", font=font(29, True), fill=GOLD, anchor="mm")
    panel(draw, (780, 385, 1840, 825), fill=PANEL)
    ns = [5, 6, 7, 8, 9, 10]
    circle_values = [math.comb(n, 4) for n in ns]
    rect_values = [1, 3, 9, 19, 36, 62]
    left, right, top, bottom = 850, 1780, 455, 735
    maximum = max(circle_values)
    slot = (right - left) / len(ns)
    for index, (n, circle_value, rect_value) in enumerate(zip(ns, circle_values, rect_values)):
        x = left + index * slot + 18
        circle_height = circle_value / maximum * (bottom - top)
        rect_height = rect_value / maximum * (bottom - top)
        draw.rectangle((x, bottom - circle_height, x + 42, bottom), fill=CYAN)
        draw.rectangle((x + 48, bottom - rect_height, x + 90, bottom), fill=GOLD)
        draw.text((x + 45, bottom + 18), str(n), font=font(22), fill=MUTED, anchor="ma")
    draw.line((left, bottom, right, bottom), fill=MUTED, width=2)
    draw.text((850, 420), "青：圆周 C(n,4)    金：直线边最优", font=font(23), fill=MUTED)
    draw_badge(image, "简单，但远非最优", (90, 840), CORAL)
    return image


def scene_k33(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "K3,3：三栋房子与三口井", "crossing")
    draw = ImageDraw.Draw(image)
    draw_title(image, "两列太挤，换一种摆位", (85, 135), size=58, accent=VIOLET)
    start = np.array(((-0.82, 0.72), (-0.82, 0.0), (-0.82, -0.72), (0.82, 0.72), (0.82, 0.0), (0.82, -0.72)))
    amount = ease((local - 0.8) / 7.0)
    points = start + (K33_TARGET - start) * amount
    edges = bipartite_edges(3, 3)
    panel(draw, (740, 220, 1830, 850), fill=PANEL)
    crossings = draw_graph(image, points, edges, (1285, 535), 285, groups=[0, 0, 0, 1, 1, 1], edge_width=4)
    draw.text((130, 300), "两列画法", font=FONTS_SMALL, fill=MUTED)
    draw.text((130, 355), "9", font=FONTS_BIG, fill=MUTED)
    draw.text((130, 520), "当前画法", font=FONTS_SMALL, fill=VIOLET)
    draw.text((130, 575), str(len(crossings)), font=FONTS_BIG, fill=VIOLET)
    draw_badge(image, "Zarankiewicz 式布局", (95, 760), VIOLET)
    return image


def bezier(first: np.ndarray, control: np.ndarray, second: np.ndarray, count: int = 100) -> np.ndarray:
    parameter = np.linspace(0.0, 1.0, count)[:, None]
    return (1.0 - parameter) ** 2 * first + 2.0 * (1.0 - parameter) * parameter * control + parameter**2 * second


def polyline_segment_intersections(polyline: np.ndarray, first: np.ndarray, second: np.ndarray) -> list[tuple[float, float]]:
    found = []
    for a, b in zip(polyline[:-1], polyline[1:]):
        o1 = orientation(a, b, first)
        o2 = orientation(a, b, second)
        o3 = orientation(first, second, a)
        o4 = orientation(first, second, b)
        if o1 * o2 >= 0.0 or o3 * o4 >= 0.0:
            continue
        delta1, delta2 = b - a, second - first
        denominator = delta1[0] * delta2[1] - delta1[1] * delta2[0]
        if abs(denominator) < 1e-12:
            continue
        offset = first - a
        parameter = (offset[0] * delta2[1] - offset[1] * delta2[0]) / denominator
        point = a + parameter * delta1
        found.append((float(point[0]), float(point[1])))
    return found


def scene_curved(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "K8：直线边与曲线边", "crossing")
    draw = ImageDraw.Draw(image)
    draw_title(image, "允许边弯曲，可能性改变", (85, 130), size=56, accent=GOLD)
    panel(draw, (80, 270, 1160, 825), fill=PANEL)
    center, scale = (620, 545), 260.0
    first, second = np.array((-1.0, -0.15)), np.array((1.0, -0.15))
    third, fourth = np.array((0.0, -0.85)), np.array((0.0, 0.85))
    amount = ease((local - 1.0) / 6.0)
    control = np.array((0.0, mix(-0.15, 2.1, amount)))
    curve = bezier(first, control, second)
    curve_screen = [screen_point(point, center, scale) for point in curve]
    ImageDraw.Draw(image).line(curve_screen, fill=CYAN, width=6)
    ImageDraw.Draw(image).line((screen_point(third, center, scale), screen_point(fourth, center, scale)), fill=CORAL, width=6)
    crossings = polyline_segment_intersections(curve, third, fourth)
    for point in crossings:
        x, y = screen_point(point, center, scale)
        draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill=GOLD)
    for point, color in ((first, CYAN), (second, CYAN), (third, CORAL), (fourth, CORAL)):
        x, y = screen_point(point, center, scale)
        draw.ellipse((x - 13, y - 13, x + 13, y + 13), fill=color, outline=INK, width=2)
    draw.text((620, 320), "一条边绕开另一条边", font=font(29, True), fill=MUTED, anchor="mm")
    draw.text((620, 780), f"示意交叉数：{len(crossings)}", font=font(29, True), fill=GOLD, anchor="mm")
    panel(draw, (1200, 270, 1840, 825), fill=PANEL)
    draw.text((1520, 360), "K8", font=font(54, True), fill=CYAN, anchor="mm")
    draw.text((1520, 500), "直线边最优", font=font(28), fill=MUTED, anchor="mm")
    draw.text((1520, 575), "19", font=FONTS_BIG, fill=CORAL, anchor="mm")
    draw.text((1520, 690), "允许弯边", font=font(28), fill=MUTED, anchor="mm")
    draw.text((1520, 760), "18", font=font(66, True), fill=GOLD, anchor="mm")
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "crossing")
    draw = ImageDraw.Draw(image)
    draw_title(image, "拖一拖，\n少一个交叉", (90, 175), size=68, accent=GOLD)
    text_block(image, (96, 430), "和公式比一比\n也检查点是否压在边上", size=34, color=INK, spacing=54)
    draw_badge(image, "互动实验 · 交叉数游戏", (96, 625), CYAN)
    text_block(image, (96, 710), "gezip.github.io/openai-math-study/", size=25, color=MUTED)
    examples = ((regular_polygon(5), complete_edges(5), None), (K6_TARGET, complete_edges(6), None), (K33_TARGET, bipartite_edges(3, 3), [0, 0, 0, 1, 1, 1]))
    for index, (points, edges, groups) in enumerate(examples):
        center = (1430, 280 + index * 210)
        draw_graph(image, points, edges, center, 80, groups=groups, edge_width=2)
    return image


RENDERERS = [
    scene_hook, scene_definition, scene_k5, scene_k6,
    scene_circle_formula, scene_k33, scene_curved, scene_outro,
]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 84.0, SCENES, RENDERERS, transition=0.42, fade_in=0.35, fade_out=0.35)


def self_test() -> None:
    assert len(SCENES) == len(RENDERERS) == 8
    assert len(intersections(regular_polygon(5), complete_edges(5))) == 5
    assert len(intersections(regular_polygon(6), complete_edges(6))) == 15
    assert len(intersections(K5_TARGET, complete_edges(5))) == 1
    assert len(intersections(K6_TARGET, complete_edges(6))) == 3
    assert len(intersections(K33_TARGET, bipartite_edges(3, 3))) == 1
    assert [math.comb(n, 4) for n in range(5, 11)] == [5, 15, 35, 70, 126, 210]
    print("crossing self-test passed: segment intersections, optimized layouts, binomial count")


EPISODE = {
    "id": "crossing",
    "title": "交叉数游戏：把图画得尽量少交叉",
    "duration": 84.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 20261223,
    "cover_time": 22.0,
    "self_test": self_test,
}
