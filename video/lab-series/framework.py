#!/usr/bin/env python3
"""Shared Pillow primitives for the 1080p30 lab-video series."""
from __future__ import annotations

import math
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont


W, H = 1920, 1080
FPS = 30
CONTENT_BOTTOM = 930

BG = (8, 13, 24)
PANEL = (14, 23, 36)
PANEL_2 = (18, 30, 45)
GRID = (28, 42, 60)
INK = (242, 247, 250)
MUTED = (151, 169, 188)
CYAN = (69, 220, 215)
CORAL = (255, 112, 128)
GOLD = (255, 209, 102)
VIOLET = (173, 140, 255)
GREEN = (117, 227, 157)
BLUE = (96, 165, 250)
WHITE = (255, 255, 255)

FONT_REGULAR = Path(os.environ.get("LAB_FONT_REGULAR", r"C:\Windows\Fonts\msyh.ttc"))
FONT_BOLD = Path(os.environ.get("LAB_FONT_BOLD", r"C:\Windows\Fonts\msyhbd.ttc"))


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def mix(first: float, second: float, amount: float) -> float:
    return first + (second - first) * amount


@lru_cache(maxsize=64)
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold else FONT_REGULAR
    if not path.exists():
        raise FileNotFoundError(f"Required Chinese font not found: {path}")
    return ImageFont.truetype(str(path), size=size)


FONTS = {
    "title": font(76, True),
    "big": font(92, True),
    "h2": font(52, True),
    "h3": font(42, True),
    "body": font(36),
    "small": font(28),
    "tiny": font(22),
    "subtitle": font(42),
    "number": font(104, True),
}


@lru_cache(maxsize=1)
def background() -> Image.Image:
    """Return the cached static background; callers must copy before drawing."""
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    for x in range(0, W, 80):
        draw.line((x, 0, x, CONTENT_BOTTOM), fill=(13, 21, 34), width=1)
    for y in range(0, CONTENT_BOTTOM, 80):
        draw.line((0, y, W, y), fill=(13, 21, 34), width=1)
    for x in range(40, W, 80):
        for y in range(40, CONTENT_BOTTOM, 80):
            draw.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(29, 44, 63))
    return image


def new_canvas() -> Image.Image:
    return background().copy()


def panel(draw: ImageDraw.ImageDraw, box: tuple[float, float, float, float], fill=PANEL, outline=GRID) -> None:
    draw.rounded_rectangle(box, radius=8, fill=fill, outline=outline, width=2)


def draw_header(image: Image.Image, section: str, episode: str | None = None) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, W, 92), fill=(7, 12, 22))
    draw.line((0, 92, W, 92), fill=GRID, width=2)
    draw.text((70, 28), "数学小白导览", font=FONTS["small"], fill=MUTED)
    if episode:
        draw.text((292, 28), f"/  {episode}", font=FONTS["small"], fill=CYAN)
    draw.text((W - 70, 28), section, font=FONTS["small"], fill=MUTED, anchor="ra")


def wrap_text(draw: ImageDraw.ImageDraw, text: str, text_font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        if char == "\n":
            lines.append(current)
            current = ""
            continue
        trial = current + char
        if current and draw.textlength(trial, font=text_font) > max_width:
            lines.append(current)
            current = char
        else:
            current = trial
    if current:
        lines.append(current)
    return lines


def text_block(
    image: Image.Image,
    xy: tuple[float, float],
    text: str,
    size: int = 36,
    color=INK,
    bold: bool = False,
    max_width: int | None = None,
    spacing: int | None = None,
    anchor: str = "la",
) -> int:
    draw = ImageDraw.Draw(image)
    text_font = font(size, bold)
    lines = wrap_text(draw, text, text_font, max_width) if max_width else text.split("\n")
    spacing = spacing or int(size * 1.35)
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=text_font, fill=color, anchor=anchor)
        y += spacing
    return y


def draw_title(
    image: Image.Image,
    text: str,
    xy: tuple[int, int] = (110, 180),
    color=INK,
    size: int = 76,
    max_width: int = 1680,
    accent: str | None = None,
) -> None:
    text_block(image, xy, text, size=size, color=color, bold=True, max_width=max_width, spacing=int(size * 1.28))
    if accent:
        x, y = xy
        ImageDraw.Draw(image).rectangle((x, y + size + 18, x + 96, y + size + 25), fill=accent)


def draw_counter(image: Image.Image, value: str | int, label: str, xy: tuple[int, int], color=CYAN) -> None:
    draw = ImageDraw.Draw(image)
    x, y = xy
    draw.text((x, y), str(value), font=FONTS["number"], fill=color)
    draw.text((x + 4, y + 126), label, font=FONTS["h3"], fill=MUTED)


def draw_formula(image: Image.Image, text: str, xy: tuple[int, int], size: int = 48, color=INK, anchor: str = "la") -> None:
    ImageDraw.Draw(image).text(xy, text, font=font(size, True), fill=color, anchor=anchor)


def draw_subtitle(image: Image.Image, text: str, progress: float) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, CONTENT_BOTTOM, W, H), fill=(5, 9, 18))
    draw.line((70, CONTENT_BOTTOM, W - 70, CONTENT_BOTTOM), fill=(45, 61, 82), width=2)
    draw.line((70, CONTENT_BOTTOM, 70 + (W - 140) * clamp(progress), CONTENT_BOTTOM), fill=CYAN, width=4)
    lines = wrap_text(draw, text, FONTS["subtitle"], W - 180)
    if len(lines) > 2:
        raise ValueError(f"Subtitle exceeds two lines: {text}")
    total_height = len(lines) * 54
    y = 960 + (110 - total_height) // 2
    for line in lines:
        draw.text((W // 2, y), line, font=FONTS["subtitle"], fill=INK, anchor="ma")
        y += 54


def arrow(draw: ImageDraw.ImageDraw, start, end, color=CYAN, width: int = 6, head: int = 20) -> None:
    x0, y0 = start
    x1, y1 = end
    draw.line((x0, y0, x1, y1), fill=color, width=width)
    angle = math.atan2(y1 - y0, x1 - x0)
    left = (x1 - head * math.cos(angle - 0.45), y1 - head * math.sin(angle - 0.45))
    right = (x1 - head * math.cos(angle + 0.45), y1 - head * math.sin(angle + 0.45))
    draw.polygon(((x1, y1), left, right), fill=color)


def dashed_line(draw: ImageDraw.ImageDraw, start, end, color=GRID, width: int = 3, dash: int = 14) -> None:
    x0, y0 = start
    x1, y1 = end
    length = math.hypot(x1 - x0, y1 - y0)
    if length == 0:
        return
    ux, uy = (x1 - x0) / length, (y1 - y0) / length
    position = 0.0
    while position < length:
        stop = min(length, position + dash)
        draw.line((x0 + ux * position, y0 + uy * position, x0 + ux * stop, y0 + uy * stop), fill=color, width=width)
        position += dash * 1.8


def crossfade(first: Image.Image, second: Image.Image, amount: float) -> Image.Image:
    return Image.blend(first.convert("RGB"), second.convert("RGB"), ease(amount))


def seeded_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def point_cloud(count: int, seed: int = 0, low: float = 0.0, high: float = 1.0, dimensions: int = 2) -> np.ndarray:
    return seeded_rng(seed).uniform(low, high, size=(count, dimensions))


@dataclass(frozen=True)
class Transform:
    box: tuple[float, float, float, float]
    xlim: tuple[float, float]
    ylim: tuple[float, float]
    log_x: bool = False
    log_y: bool = False

    def __call__(self, x: float, y: float) -> tuple[float, float]:
        left, top, right, bottom = self.box
        x0, x1 = self.xlim
        y0, y1 = self.ylim
        if self.log_x:
            x, x0, x1 = math.log10(x), math.log10(x0), math.log10(x1)
        if self.log_y:
            y, y0, y1 = math.log10(y), math.log10(y0), math.log10(y1)
        return left + (x - x0) / (x1 - x0) * (right - left), bottom - (y - y0) / (y1 - y0) * (bottom - top)


def draw_grid(
    image: Image.Image,
    box: tuple[float, float, float, float],
    xlim: tuple[float, float] = (0, 1),
    ylim: tuple[float, float] = (0, 1),
    nx: int = 6,
    ny: int = 5,
    xlabel: str = "",
    ylabel: str = "",
    xformat: Callable[[float], str] | None = None,
    yformat: Callable[[float], str] | None = None,
    label_size: int = 22,
    xlog: bool = False,
    ylog: bool = False,
    xticks: Sequence[float] | None = None,
    yticks: Sequence[float] | None = None,
) -> Transform:
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    transform = Transform(box, xlim, ylim, xlog, ylog)
    xformat = xformat or (lambda value: f"{value:g}")
    yformat = yformat or (lambda value: f"{value:g}")
    xvalues = list(xticks) if xticks is not None else [
        math.exp(mix(math.log(xlim[0]), math.log(xlim[1]), index / nx)) if xlog else mix(xlim[0], xlim[1], index / nx)
        for index in range(nx + 1)
    ]
    yvalues = list(yticks) if yticks is not None else [
        math.exp(mix(math.log(ylim[0]), math.log(ylim[1]), index / ny)) if ylog else mix(ylim[0], ylim[1], index / ny)
        for index in range(ny + 1)
    ]
    for value in xvalues:
        x, _ = transform(value, ylim[0])
        draw.line((x, top, x, bottom), fill=GRID, width=1)
        draw.text((x, bottom + 12), xformat(value), font=font(label_size), fill=MUTED, anchor="ma")
    for value in yvalues:
        _, y = transform(xlim[0], value)
        draw.line((left, y, right, y), fill=GRID, width=1)
        draw.text((left - 14, y), yformat(value), font=font(label_size), fill=MUTED, anchor="rm")
    draw.line((left, top, left, bottom, right, bottom), fill=(78, 96, 120), width=2)
    if xlabel:
        draw.text(((left + right) / 2, bottom + 48), xlabel, font=font(label_size + 2), fill=MUTED, anchor="ma")
    if ylabel:
        draw.text((left - 92, (top + bottom) / 2), ylabel, font=font(label_size + 2), fill=MUTED, anchor="mm")
    return transform


def draw_scatter(
    image: Image.Image,
    transform: Transform,
    points: Iterable[tuple[float, float]],
    color=CYAN,
    radius: float = 4,
    colors: Sequence | None = None,
    outline=None,
) -> None:
    draw = ImageDraw.Draw(image)
    for index, (x, y) in enumerate(points):
        sx, sy = transform(x, y)
        point_color = colors[index] if colors is not None else color
        draw.ellipse((sx - radius, sy - radius, sx + radius, sy + radius), fill=point_color, outline=outline)


def draw_polyline(
    image: Image.Image,
    transform: Transform,
    points: Iterable[tuple[float, float]],
    color=CYAN,
    width: int = 4,
    progress: float = 1.0,
) -> None:
    values = list(points)
    if len(values) < 2:
        return
    count = max(2, int(math.ceil(len(values) * clamp(progress))))
    screen = [transform(x, y) for x, y in values[:count]]
    ImageDraw.Draw(image).line(screen, fill=color, width=width, joint="curve")


def draw_graph(
    image: Image.Image,
    box: tuple[float, float, float, float],
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    points: Iterable[tuple[float, float]],
    color=CYAN,
    width: int = 4,
    nx: int = 6,
    ny: int = 5,
    xlabel: str = "",
    ylabel: str = "",
    grid: bool = True,
) -> Transform:
    transform = Transform(box, xlim, ylim)
    if grid:
        draw_grid(image, box, xlim, ylim, nx, ny, xlabel, ylabel)
    else:
        ImageDraw.Draw(image).line((box[0], box[1], box[0], box[3], box[2], box[3]), fill=(78, 96, 120), width=2)
    draw_polyline(image, transform, points, color, width)
    return transform


def draw_bar_chart(
    image: Image.Image,
    box: tuple[float, float, float, float],
    labels: Sequence[str],
    values: Sequence[float],
    colors: Sequence | None = None,
    ylim: tuple[float, float] | None = None,
    value_format: Callable[[float], str] | None = None,
    show_values: bool = True,
) -> None:
    if len(labels) != len(values) or not values:
        raise ValueError("Bar-chart labels and values must be nonempty and equal in length")
    ymax = ylim[1] if ylim else max(values) * 1.15
    ymin = ylim[0] if ylim else 0.0
    transform = draw_grid(image, box, (0, len(values)), (ymin, ymax), nx=len(values), ny=4)
    draw = ImageDraw.Draw(image)
    slot = (box[2] - box[0]) / len(values)
    value_format = value_format or (lambda value: f"{value:g}")
    for index, (label, value) in enumerate(zip(labels, values)):
        left = box[0] + slot * index + slot * 0.22
        right = box[0] + slot * (index + 1) - slot * 0.22
        _, top = transform(index + 0.5, value)
        color = colors[index] if colors else CYAN
        draw.rounded_rectangle((left, top, right, box[3]), radius=6, fill=color)
        draw.text(((left + right) / 2, box[3] + 12), label, font=font(22), fill=MUTED, anchor="ma")
        if show_values:
            draw.text(((left + right) / 2, top - 12), value_format(value), font=font(26, True), fill=INK, anchor="mb")


def draw_histogram(
    image: Image.Image,
    box: tuple[float, float, float, float],
    values: Iterable[float],
    bins: int = 12,
    color=VIOLET,
    xlabel: str = "",
    ylabel: str = "",
) -> None:
    counts, edges = np.histogram(list(values), bins=bins)
    transform = draw_grid(image, box, (float(edges[0]), float(edges[-1])), (0, max(counts) * 1.15), nx=bins, ny=4, xlabel=xlabel, ylabel=ylabel)
    draw = ImageDraw.Draw(image)
    for index, count in enumerate(counts):
        left, _ = transform(edges[index], 0)
        right, top = transform(edges[index + 1], count)
        draw.rectangle((left + 1, top, right - 1, box[3]), fill=color)


def draw_matrix(
    image: Image.Image,
    rows: Sequence[Sequence],
    box: tuple[int, int, int, int],
    cell_size: int = 92,
    colors: dict[tuple[int, int], tuple] | None = None,
    font_size: int = 34,
    brackets: bool = True,
) -> None:
    draw = ImageDraw.Draw(image)
    colors = colors or {}
    left, top, right, bottom = box
    width = len(rows[0]) * cell_size
    height = len(rows) * cell_size
    origin_x = (left + right - width) // 2
    origin_y = (top + bottom - height) // 2
    for row_index, row in enumerate(rows):
        for column_index, value in enumerate(row):
            x = origin_x + column_index * cell_size
            y = origin_y + row_index * cell_size
            fill = colors.get((row_index, column_index), PANEL_2)
            draw.rectangle((x + 3, y + 3, x + cell_size - 3, y + cell_size - 3), fill=fill, outline=GRID, width=2)
            draw.text((x + cell_size / 2, y + cell_size / 2), str(value), font=font(font_size, True), fill=INK, anchor="mm")
    if brackets:
        for x, direction in ((origin_x - 18, 1), (origin_x + width + 18, -1)):
            draw.line((x + direction * 14, origin_y - 8, x, origin_y - 8, x, origin_y + height + 8, x + direction * 14, origin_y + height + 8), fill=MUTED, width=4)


def draw_network(
    image: Image.Image,
    nodes: dict,
    edges: Iterable[tuple],
    box: tuple[int, int, int, int],
    node_radius: int = 22,
    edge_color=GRID,
    node_colors: dict | None = None,
    labels: bool = True,
) -> dict:
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = box
    screen = {key: (left + value[0] * (right - left), top + value[1] * (bottom - top)) for key, value in nodes.items()}
    node_colors = node_colors or {}
    for first, second in edges:
        draw.line((screen[first], screen[second]), fill=edge_color, width=4)
    for key, (x, y) in screen.items():
        color = node_colors.get(key, CYAN)
        draw.ellipse((x - node_radius, y - node_radius, x + node_radius, y + node_radius), fill=color, outline=INK, width=2)
        if labels:
            draw.text((x, y), str(key), font=font(22, True), fill=BG, anchor="mm")
    return screen


def draw_slider(
    image: Image.Image,
    xy: tuple[int, int],
    width: int,
    value: float,
    label: str,
    value_label: str | None = None,
    color=CYAN,
) -> None:
    draw = ImageDraw.Draw(image)
    x, y = xy
    draw.text((x, y - 48), label, font=FONTS["body"], fill=MUTED)
    if value_label:
        draw.text((x + width, y - 48), value_label, font=font(30, True), fill=color, anchor="ra")
    draw.rounded_rectangle((x, y, x + width, y + 12), radius=6, fill=GRID)
    knob = x + width * clamp(value)
    draw.rounded_rectangle((x, y, knob, y + 12), radius=6, fill=color)
    draw.ellipse((knob - 16, y - 10, knob + 16, y + 22), fill=INK, outline=color, width=4)


def draw_badge(image: Image.Image, text: str, xy: tuple[int, int], color=CYAN) -> None:
    draw = ImageDraw.Draw(image)
    text_font = font(24, True)
    width = int(draw.textlength(text, font=text_font)) + 36
    x, y = xy
    draw.rounded_rectangle((x, y, x + width, y + 44), radius=8, fill=PANEL_2, outline=color, width=2)
    draw.text((x + width / 2, y + 22), text, font=text_font, fill=color, anchor="mm")


def finish_frame(image: Image.Image, subtitle: str, progress: float, fade: float = 1.0) -> Image.Image:
    result = image.convert("RGB")
    draw_subtitle(result, subtitle, progress)
    if fade < 1.0:
        result = Image.blend(Image.new("RGB", (W, H), BG), result, ease(fade))
    return result


def compose_frame(
    time_seconds: float,
    duration: float,
    scenes: Sequence[dict],
    renderers: Sequence[Callable[[float, float], Image.Image]],
    transition: float = 0.42,
    fade_in: float = 0.35,
    fade_out: float = 0.35,
) -> Image.Image:
    if len(scenes) != len(renderers):
        raise ValueError("Scene metadata and renderer counts differ")
    time_seconds = clamp(time_seconds, 0.0, duration - 1.0 / FPS)
    index = len(scenes) - 1
    for candidate, scene in enumerate(scenes):
        if time_seconds < scene["end"]:
            index = candidate
            break
    scene = scenes[index]
    local = time_seconds - scene["start"]
    image = renderers[index](local, scene["end"] - scene["start"]).convert("RGB")
    if index + 1 < len(scenes) and time_seconds > scene["end"] - transition:
        next_scene = scenes[index + 1]
        next_image = renderers[index + 1](0.0, next_scene["end"] - next_scene["start"]).convert("RGB")
        image = crossfade(image, next_image, (time_seconds - (scene["end"] - transition)) / transition)
    fade = 1.0
    if time_seconds < fade_in:
        fade = time_seconds / fade_in
    if time_seconds > duration - fade_out:
        fade = (duration - time_seconds) / fade_out
    if fade < 1.0:
        image = Image.blend(Image.new("RGB", (W, H), BG), image, ease(fade))
    return finish_frame(image, scene["subtitle"], time_seconds / duration)
