#!/usr/bin/env python3
"""Reference episode skeleton.

Copy this file to episodes/<id>/episode.py, replace all scene content and math,
then run render_episode.py --self-test. Shared drawing, chart, audio, encoding,
and verification behavior lives outside the episode directory.
"""
from __future__ import annotations

from PIL import Image

from framework import (
    CYAN, GOLD, VIOLET, Transform, compose_frame, draw_bar_chart, draw_formula,
    draw_header, draw_histogram, draw_matrix, draw_network, draw_scatter,
    draw_slider, draw_title, new_canvas, point_cloud, seeded_rng,
)


SCENES = [
    {"start": 0.0, "end": 10.0, "subtitle": "用一句话提出本集问题。", "narration": "在这里写第一段中文旁白，长度必须能装进当前分镜。"},
    {"start": 10.0, "end": 23.0, "subtitle": "给出定义，并展示一个具体例子。", "narration": "在这里解释核心定义，并用一个具体数字或图形说明。"},
    {"start": 23.0, "end": 37.0, "subtitle": "让数学对象动起来。", "narration": "这里描述动画展示的规则，避免把实验趋势说成证明。"},
    {"start": 37.0, "end": 51.0, "subtitle": "比较两种状态或参数。", "narration": "这里引导观众比较动画中的两个状态，指出不变与变化。"},
    {"start": 51.0, "end": 65.0, "subtitle": "用数据或图表观察规律。", "narration": "这里解释图表，说明参数、范围和有限数据的边界。"},
    {"start": 65.0, "end": 75.0, "subtitle": "总结问题，并引导打开互动实验。", "narration": "最后回顾本集最重要的发现，邀请观众亲手实验。"},
]


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "问题", "template")
    draw_title(image, "替换为本集问题", (110, 210), accent=GOLD)
    draw_formula(image, "your formula here", (115, 430), size=46, color=CYAN)
    return image


def scene_definition(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "定义与例子", "template")
    draw_title(image, "一个具体例子", (110, 165), size=58)
    draw_matrix(image, [[1, 2], [3, 4]], (130, 300, 650, 700), cell_size=120, colors={(0, 0): CYAN})
    draw_slider(image, (850, 520), 760, 0.35 + 0.3 * local / duration, "参数", "0.65")
    return image


def scene_animation(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "自定义数学动画", "template")
    draw_title(image, "逐帧展示你的规则", (110, 165), size=58, accent=VIOLET)
    points = point_cloud(80, seed=17)
    draw_scatter(image, Transform((180, 300, 1740, 800), (0, 1), (0, 1)), points, color=VIOLET, radius=4)
    return image


def scene_comparison(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "比较", "template")
    draw_title(image, "两种状态", (110, 165), size=58)
    draw_bar_chart(image, (180, 320, 1740, 790), ["A", "B", "C"], [3, 5, 4], colors=[CYAN, GOLD, VIOLET])
    return image


def scene_data(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "数据", "template")
    draw_title(image, "图表要有明确口径", (110, 165), size=58, accent=CYAN)
    rng = seeded_rng(23)
    draw_histogram(image, (180, 320, 1100, 790), rng.normal(size=300), bins=14, xlabel="样本值", ylabel="频数")
    nodes = {"A": (0.15, 0.5), "B": (0.5, 0.15), "C": (0.5, 0.85), "D": (0.85, 0.5)}
    draw_network(image, nodes, [("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")], (1230, 330, 1760, 770))
    return image


def scene_outro(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "互动实验", "template")
    draw_title(image, "打开实验，亲手验证", (110, 260), accent=GOLD)
    return image


RENDERERS = [scene_hook, scene_definition, scene_animation, scene_comparison, scene_data, scene_outro]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 75.0, SCENES, RENDERERS)


EPISODE = {
    "id": "template",
    "title": "替换为分集标题",
    "duration": 75.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": 17,
}
