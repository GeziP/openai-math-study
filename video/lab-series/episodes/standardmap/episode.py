#!/usr/bin/env python3
"""Standard map: an 82-second animation of islands and chaotic seas."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from framework import (
    CORAL, CYAN, GOLD, GREEN, GRID, INK, MUTED, PANEL, PANEL_2, VIOLET,
    arrow, clamp, compose_frame, draw_badge, draw_formula, draw_grid,
    draw_header, draw_polyline, draw_scatter, draw_slider, draw_title,
    ease, font, new_canvas, panel, seeded_rng, text_block,
)


SEED = 20261223
TAU = 2.0 * math.pi
GRID_SIZE = 300

SCENES = [
    {"start": 0.0, "end": 8.0, "subtitle": "规则与混沌怎样一起生活？", "narration": "踢力弱时轨道整齐，增强后出现混沌海，却仍有规则小岛。"},
    {"start": 8.0, "end": 19.0, "subtitle": "先踢动量，再走一步。", "narration": "先更新角动量，再更新角度，两者都对二π取余。位置和角动量合起来，就是相空间里的点。"},
    {"start": 19.0, "end": 31.0, "subtitle": "K=0 时，动量不变，角度匀速增加。", "narration": "踢力K等于零时，角动量保持不变，角度匀速前进。把许多起点放在一起，只得到一排排水平线。"},
    {"start": 31.0, "end": 44.0, "subtitle": "最后一条贯穿曲线在数值上接近消失。", "narration": "慢慢增大K，水平线弯曲成岛链。数值上，最后一条横贯相空间的规则曲线约在K等于0.9716附近消失。"},
    {"start": 44.0, "end": 57.0, "subtitle": "λ>0 是有限时间分离的数值信号。", "narration": "混沌不只是看起来乱。比较两个几乎相同的起点，它们的距离会指数增长；李雅普诺夫指数正是测量这种增长的速度。"},
    {"start": 57.0, "end": 71.0, "subtitle": "混沌海更广，规则岛仍可能存在。", "narration": "踢力更大时，混沌区域更广，但小岛仍可能保留。相图告诉我们数值结构，却不能替代正度量熵的严格证明。"},
    {"start": 71.0, "end": 82.0, "subtitle": "数学小白导览 · 互动实验：标准映射", "narration": "打开标准映射互动实验，拖动踢力，亲手寻找规则岛与混沌海的边界。"},
]


def wrap(value):
    return value % TAU


def step(x: float, p: float, strength: float) -> tuple[float, float]:
    p = wrap(p + strength * math.sin(x))
    return wrap(x + p), p


@lru_cache(maxsize=16)
def phase_density(strength: float) -> np.ndarray:
    rng = seeded_rng(SEED)
    seeds = [(math.pi, TAU * (index + 0.5) / 24.0) for index in range(24)]
    seeds += [(float(rng.uniform(0.0, TAU)), float(rng.uniform(0.0, TAU))) for _ in range(12)]
    density = np.zeros((GRID_SIZE, GRID_SIZE), dtype=np.int32)
    for x, p in seeds:
        for iteration in range(1400):
            x, p = step(x, p, strength)
            if iteration < 80:
                continue
            ix = min(GRID_SIZE - 1, int(x / TAU * GRID_SIZE))
            iy = min(GRID_SIZE - 1, int(p / TAU * GRID_SIZE))
            density[GRID_SIZE - 1 - iy, ix] += 1
    return density


def phase_picture(strength: float) -> Image.Image:
    density = phase_density(strength)
    values = np.log1p(density).astype(np.float32)
    maximum = float(values.max()) or 1.0
    rgb = np.zeros((GRID_SIZE, GRID_SIZE, 3), dtype=np.uint8)
    rgb[:, :, 0] = (12 + 47 * values / maximum).astype(np.uint8)
    rgb[:, :, 1] = (22 + 184 * values / maximum).astype(np.uint8)
    rgb[:, :, 2] = (35 + 177 * values / maximum).astype(np.uint8)
    return Image.fromarray(rgb, mode="RGB").resize((520, 520), Image.Resampling.NEAREST)


def paste_phase(image: Image.Image, strength: float, xy, size: int = 520) -> None:
    picture = phase_picture(strength)
    if size != 520:
        picture = picture.resize((size, size), Image.Resampling.NEAREST)
    image.paste(picture, xy)
    ImageDraw.Draw(image).rectangle((xy[0], xy[1], xy[0] + size, xy[1] + size), outline=GRID, width=3)


@lru_cache(maxsize=8)
def tangent_growth(strength: float) -> tuple[np.ndarray, np.ndarray]:
    x, p = 0.8, 0.4
    dx, dp = 1.0, 0.0
    values = [0.0]
    total = 0.0
    for _ in range(80):
        cosine = strength * math.cos(x)
        dx, dp = (1.0 + cosine) * dx + dp, cosine * dx + dp
        x, p = step(x, p, strength)
        norm = math.hypot(dx, dp)
        total += math.log(norm)
        dx, dp = dx / norm, dp / norm
        values.append(total)
    return np.arange(81, dtype=np.float64), np.asarray(values)


def draw_rotor(image: Image.Image, center, radius: float, angle: float, color=CYAN) -> None:
    draw = ImageDraw.Draw(image)
    x, y = center
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), outline=GRID, width=6)
    end = (x + radius * math.cos(angle), y - radius * math.sin(angle))
    arrow(draw, center, end, color, 7, 22)
    draw.ellipse((x - 10, y - 10, x + 10, y + 10), fill=INK)


def scene_hook(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "标准映射", "standardmap")
    draw_title(image, "混沌来了，\n小岛还在", (100, 180), accent=GOLD)
    text_block(image, (108, 450), "同一个规则\n两种长期几何", size=38, color=MUTED, spacing=58)
    draw_badge(image, "规则岛 + 混沌海", (108, 635), VIOLET)
    paste_phase(image, 0.5, (980, 170), 390)
    paste_phase(image, 1.5, (1410, 310), 390)
    draw = ImageDraw.Draw(image)
    draw.text((980, 140), "K=0.5", font=font(28, True), fill=CYAN)
    draw.text((1410, 280), "K=1.5", font=font(28, True), fill=CORAL)
    arrow(draw, (1340, 375), (1400, 430), GOLD, 5)
    return image


def scene_rule(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "被周期性踢一脚的转子", "standardmap")
    draw_title(image, "先踢动量，再走一步", (90, 140), size=58, accent=CYAN)
    phase = (local % 3.0) / 3.0
    x = 0.4 + 1.2 * phase
    draw_rotor(image, (470, 520), 240, x, CYAN)
    draw = ImageDraw.Draw(image)
    draw.text((470, 820), "角度 x", font=font(30), fill=MUTED, anchor="ma")
    draw_formula(image, "p′ = p + K sin x", (880, 320), size=52, color=GOLD)
    draw_formula(image, "x′ = x + p′", (880, 430), size=52, color=CYAN)
    draw_formula(image, "两个坐标都 mod 2π", (880, 540), size=36, color=MUTED)
    strength = 0.5 + 2.5 * clamp((local - 1.0) / 8.0)
    draw_slider(image, (900, 690), 760, strength / 4.0, "踢力强度 K", f"{strength:.2f}", CORAL)
    draw_badge(image, "环面：方形的对边粘在一起", (880, 790), VIOLET)
    return image


def scene_zero(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "可积极限", "standardmap")
    draw_title(image, "K=0：一排排水平线", (90, 140), size=58, accent=GREEN)
    paste_phase(image, 0.0, (260, 275), 540)
    transform = draw_grid(image, (900, 275, 1780, 815), (0.0, TAU), (0.0, TAU), nx=6, ny=6, xlabel="角度 x", ylabel="角动量 p")
    reveal = int(1 + clamp(local / 7.0) * 23)
    for index, p in enumerate([TAU * (q + 0.5) / 24.0 for q in range(reveal)]):
        points = [(value, p) for value in np.linspace(0.0, TAU, 120)]
        draw_polyline(image, transform, points, CYAN, 2, 1.0)
    x = TAU * ((local * 0.18) % 1.0)
    p = TAU * 0.48
    sx, sy = transform(x, p)
    ImageDraw.Draw(image).ellipse((sx - 9, sy - 9, sx + 9, sy + 9), fill=GOLD)
    draw_formula(image, "p′=p，x′=x+p", (90, 860), size=30, color=GREEN)
    return image


def scene_islands(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "规则岛与混沌海", "standardmap")
    draw_title(image, "水平线弯曲成岛链", (90, 140), size=58, accent=VIOLET)
    paste_phase(image, 0.97, (160, 265), 560)
    panel(draw := ImageDraw.Draw(image), (820, 265, 1820, 825), fill=PANEL)
    draw_formula(image, "K = 0.97", (880, 320), size=60, color=GOLD)
    draw.text((880, 430), "岛链：近乎不变环面的数值痕迹", font=font(30), fill=CYAN)
    draw.text((880, 490), "混沌海：相邻点更容易分开", font=font(30), fill=CORAL)
    draw_formula(image, "K_c ≈ 0.9716", (880, 600), size=48, color=INK)
    draw.text((880, 690), "Greene 数值估计，不是本片证明的阈值", font=font(26), fill=MUTED)
    draw_badge(image, "有限起点 · 1400 步 · 固定种子", (1000, 185), GREEN)
    return image


def scene_lyapunov(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "用邻近轨道观察混沌", "standardmap")
    draw_title(image, "距离按指数增长", (90, 140), size=58, accent=CORAL)
    for index, strength in enumerate((0.5, 1.5)):
        left = 90 + index * 900
        x, p = 0.8, 0.4
        points = [(x, p)]
        for _ in range(80):
            x, p = step(x, p, strength)
            points.append((x, p))
        transform = draw_grid(image, (left + 20, 290, left + 820, 650), (0.0, TAU), (0.0, TAU), nx=4, ny=4)
        draw_scatter(image, transform, points, color=(CYAN, CORAL)[index], radius=3)
        times, growth = tangent_growth(strength)
        upper = max(12.0, math.ceil(float(growth.max()) + 1.0))
        graph = draw_grid(image, (left + 20, 720, left + 820, 880), (0, 80), (-4.0, upper), nx=4, ny=3, xlabel="步数", ylabel="log 切向长度")
        draw_polyline(image, graph, zip(times, growth), (CYAN, CORAL)[index], 4, ease(local / 6.0))
        draw = ImageDraw.Draw(image)
        draw.text((left + 20, 225), f"K={strength}", font=font(32, True), fill=(CYAN, CORAL)[index])
        draw.text((left + 20, 675), f"λ_80≈{growth[-1] / 80:.3f}", font=font(24), fill=MUTED)
    draw_badge(image, "有限时间估计 ≠ 面积测度熵证明", (1080, 185), GOLD)
    return image


def scene_coexistence(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "踢力继续增大", "standardmap")
    draw_title(image, "海变大了，岛没有必然消失", (90, 140), size=54, accent=GOLD)
    for index, strength in enumerate((0.5, 1.5, 6.5)):
        x = 90 + index * 610
        reveal = ease((local - index * 0.4) / 5.0)
        paste_phase(image, strength, (x, 320), 520)
        if reveal < 0.99:
            veil = Image.blend(phase_picture(strength), Image.new("RGB", (520, 520), (8, 13, 24)), 1.0 - reveal)
            image.paste(veil, (x, 320))
        draw = ImageDraw.Draw(image)
        draw.text((x, 255), f"K = {strength}", font=font(34, True), fill=(CYAN, VIOLET, CORAL)[index])
        label = ("规则曲线为主", "岛链与混沌海", "广混沌海，仍见小岛")[index]
        draw.text((x, 865), label, font=font(26), fill=MUTED)
    draw_badge(image, "保面积映射：混沌海不是吸收陷阱", (1090, 185), GREEN)
    return image


def scene_cta(local: float, duration: float) -> Image.Image:
    image = new_canvas()
    draw_header(image, "亲手试一次", "standardmap")
    draw = ImageDraw.Draw(image)
    paste_phase(image, 1.5, (1120, 250), 520)
    panel(draw, (70, 150, 1010, 850), fill=(10, 17, 29))
    draw_title(image, "在规则与混沌之间\n寻找边界", (120, 220), size=58, accent=GOLD)
    draw_formula(image, "p′=p+K sin x", (124, 465), size=42, color=CYAN)
    draw_badge(image, "互动实验 · 标准映射", (124, 575), VIOLET)
    text_block(image, (124, 680), "gezip.github.io/openai-math-study/", size=24, color=MUTED)
    text_block(image, (124, 735), "数学小白导览", size=30, color=MUTED)
    return image


RENDERERS = [scene_hook, scene_rule, scene_zero, scene_islands, scene_lyapunov, scene_coexistence, scene_cta]


def render_frame(time_seconds: float) -> Image.Image:
    return compose_frame(time_seconds, 82.0, SCENES, RENDERERS)


EPISODE = {
    "id": "standardmap",
    "title": "标准映射：规则与混沌怎样一起生活？",
    "duration": 82.0,
    "scenes": SCENES,
    "render": render_frame,
    "seed": SEED,
    "cover_time": 48.0,
}
