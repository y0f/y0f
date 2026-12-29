"""Colours, timing and SVG helpers shared by both drawings."""
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
LOOP = 24.0  # seconds, for both drawings
TAU = 2 * np.pi

THEMES = {
    "day": dict(
        sky="#d9d9d9", dot="#c3c3c3", moon="#f6f6f6", line="#333333", frame="#333333",
        whale="#929292", calf="#b2b2b2", far_fin="#787878", belly="#f4f4f4", groove="#8f8f8f",
        far_cloud=("#ececec", "#dcdcdc"), mid_cloud=("#fafafa", "#d2d2d2"), near_cloud=("#ffffff", "#cfcfcf"),
        fish="#333333", keyline="#ededed", rim="#f6f6f6", wind="#333333",
    ),
    "night": dict(
        sky="#1b1b1b", dot="#2b2b2b", moon="#efefef", line="#141414", frame="#8a8a8a",
        whale="#8a8a8a", calf="#a8a8a8", far_fin="#5a5a5a", belly="#dedede", groove="#8a8a8a",
        far_cloud=("#3f3f3f", "#343434"), mid_cloud=("#606060", "#4d4d4d"), near_cloud=("#828282", "#666666"),
        fish="#d2d2d2", keyline="#1b1b1b", rim="#a8a8a8", wind="#ffffff",
    ),
}

# Outlines of Zen Maru Gothic Bold (SIL Open Font License, see OFL.txt).
LETTERS = json.loads((HERE / "letters.json").read_text())


def smooth(start, end, value):
    """Ease from 0 at start to 1 at end."""
    t = np.clip((np.asarray(value, float) - start) / (end - start), 0, 1)
    return t * t * (3 - 2 * t)


def number(value):
    """Shortest way to write a number with one decimal in a path."""
    text = f"{value:.1f}".removesuffix(".0")
    if text in ("0", "-0"):
        return "0"
    if text.startswith(("0.", "-0.")):
        return text.replace("0.", ".", 1)
    return text


def path(loops, closed=True):
    """Path data for polylines, relative and rounded so that errors do not add up."""
    data = ""
    for points in loops:
        points = np.round(np.asarray(points, float), 1)
        steps = np.round(np.diff(points, axis=0), 1)
        pairs = []
        for dx, dy in steps:
            dx, dy = number(dx), number(dy)
            pairs.append(dx + dy if dy.startswith("-") else f"{dx} {dy}")
        x, y = points[0]
        data += f"M{number(x)} {number(y)}l{' '.join(pairs)}" + ("z" if closed else "")
    return data


def morph(frames, seconds, attributes, times=None, closed=True):
    """A path that changes shape: one set of polylines per frame, all with the same points."""
    shapes = [path(frame, closed) for frame in frames]
    key_times = ""
    if times is not None:
        key_times = ' keyTimes="' + ";".join(f"{t:.4f}".rstrip("0").rstrip(".") for t in times) + '"'
    return (f'<path {attributes} d="{shapes[0]}"><animate attributeName="d" dur="{seconds:g}s" '
            f'repeatCount="indefinite"{key_times} values="{";".join(shapes)}"/></path>')


def glide(positions, seconds, extra="", decimals=1):
    """Moves the enclosing element through a list of positions."""
    values = ";".join(f"{x:.{decimals}f} {y:.{decimals}f}" for x, y in positions)
    return (f'<animateTransform attributeName="transform" type="translate" dur="{seconds:g}s" '
            f'repeatCount="indefinite"{extra} values="{values}"/>')


def text(words, x, y, size, fill):
    """Text as outlines, because an SVG inside an <img> cannot load fonts."""
    scale = size / LETTERS["unitsPerEm"]
    out = ""
    for letter in words:
        width, outline = LETTERS["glyphs"][letter]
        if outline:
            out += f'<path transform="translate({x:.1f} {y:.1f}) scale({scale:.4f} {-scale:.4f})" d="{outline}"/>'
        x += width * scale
    return f'<g fill="{fill}">{out}</g>'


def panel(width, height, attributes):
    """The rounded rectangle both drawings sit in, inset by half its border."""
    return f'<rect x="3" y="3" width="{width - 6}" height="{height - 6}" rx="18" {attributes}/>'


def document(width, height, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
            f'role="img" aria-label="{label}">{body}</svg>')


def stack(drawings, gap, label):
    """Drawings below each other in one image, so that no app can scale them to different widths.

    They share one document: ids and class names have to differ between the drawings.
    """
    body, y = "", 0
    for drawing in drawings:
        width, height = map(int, re.match(r'<svg [^>]*viewBox="0 0 (\d+) (\d+)"', drawing).groups())
        body += drawing.replace("<svg ", f'<svg y="{y}" ', 1)
        y += height + gap
    return document(width, y - gap, label, body)
