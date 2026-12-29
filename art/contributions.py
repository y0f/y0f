"""A year of contributions as manga tiles, parting around a whale."""
from datetime import date

import numpy as np

from common import LOOP, TAU, THEMES, document, panel, smooth, text
from whale import Whale

W, H = 1280, 286
PITCH, TILE = 23, 19
LEFT, TOP = 34, 80

# The whale enters on the right while the one in the banner leaves there, if both images started together.
LENGTH = 290
START, CROSSING = 17.5, 17.0
X_START, X_END = W + 70, -LENGTH - 90
SPEED = (X_START - X_END) / CROSSING
TURN = 2  # degrees between two kinds of tile, which each have their own animation
TURNS = 7

THEME_TILES = {
    "day": dict(
        panel="#e6e6e6", frame="#333333", stitch="#b4b4b4", label="#333333",
        empty="#efefef", empty_edge="#cdcdcd", paper="#ffffff", edge="#333333", tone="#333333", full="#333333", eye="#ffffff",
    ),
    "night": dict(
        panel="#1b1b1b", frame="#8a8a8a", stitch="#444444", label="#dedede",
        empty="#212121", empty_edge="#333333", paper="#101010", edge="#8f8f8f", tone="#b8b8b8", full="#f2f2f2", eye="#1b1b1b",
    ),
}


def level_of(weeks):
    """Ranks days against each other, because a few huge days would flatten a linear scale.

    Roughly: 30% light, 28% medium, 24% dense, 13% dark, and the top 5% get a face.
    """
    counts = [day["contributionCount"] for week in weeks for day in week["contributionDays"]]
    active = [count for count in counts if count]
    limits = np.quantile(active, [.3, .58, .82, .95]) if active else np.zeros(4)
    return lambda count: 1 + int(np.sum(count > limits)) if count else 0


def tile_shapes(c):
    half = TILE / 2

    def tile(level, fill, edge, inside="", edge_width=1.8):
        return (f'<g id="t{level}"><rect x="{-half}" y="{-half}" width="{TILE}" height="{TILE}" rx="4.5" fill="{fill}" '
                f'stroke="{edge}" stroke-width="{edge_width}"/>{inside}</g>')

    def dots(points, color, size):
        data = "".join(f"M{x:g} {y:g}h0" for x, y in points)
        return f'<path d="{data}" stroke="{color}" stroke-width="{size}" stroke-linecap="round"/>'

    five = [(0, 0), (-4.4, -4.4), (4.4, -4.4), (-4.4, 4.4), (4.4, 4.4)]
    thirteen = [(x * 2.7, y * 2.7) for y in range(-2, 3) for x in range(-2, 3) if (x + y) % 2 == 0]
    # The busiest days are as tired as the portrait.
    face = (f'<g stroke="{c["eye"]}" stroke-linecap="round"><path d="M-6.2-2.6h4.6M1.6-2.6h4.6" stroke-width="1.5"/>'
            '<path class="blink" d="M-3.9-1.6v3.4M3.9-1.6v3.4" stroke-width="2.6"/><path d="M-1.2 5.4h2.4" stroke-width="1.2"/></g>')
    return (tile(0, c["empty"], c["empty_edge"], edge_width=1.6)
            + tile(1, c["paper"], c["edge"], dots(five, c["tone"], 2))
            + tile(2, c["paper"], c["edge"], dots(thirteen, c["tone"], 2.3))
            + tile(3, c["paper"], c["edge"], dots(thirteen, c["tone"], 3.4))
            + tile(4, c["tone"], c["edge"], dots(thirteen, c["paper"], 1.9))
            + tile(5, c["full"], c["full"], face))


def course(x):
    """Height of the whale's path."""
    return TOP + 3.5 * PITCH + 20 * np.sin(x / W * TAU * 1.15 + .5)


def wake():
    """How far a tile is pushed (0 to 1), by seconds since the nose reached it."""
    passing = LENGTH / SPEED
    seconds = np.concatenate([np.arange(-.9, passing + .4, .15), np.arange(passing + .4, 7.6, .2)])
    along = seconds / passing  # part of the whale that is next to the tile
    push = smooth(-.24, .14, along) * (1 - .15 * smooth(.38, .98, along)) * (1 - smooth(1.12, 1.42, along))
    after = np.maximum(seconds - 1.2 * passing, 0)
    wobble = -.26 * np.sin(after * 4.6) * np.exp(-after * .95) * smooth(0, .3, after) * (1 - smooth(4, 5, after))
    return seconds, push + wobble


def styles(seconds, push):
    """Tiles move by one unit of a group that is scaled to their own distance.

    Browsers spend a third more time on the same movement with var() and calc() in it.
    """
    part = ""
    for turn in range(TURNS):
        steps = "".join(f"{time / LOOP * 100:.2f}%{{transform:translate(0,{p:.3f}px) rotate({turn * TURN * p:.2f}deg) scale({1 - .14 * abs(p):.3f})}}"
                        for time, p in zip(seconds - seconds[0], push))
        part += f".turn{turn}{{animation-name:part{turn}}}@keyframes part{turn}{{{steps}to{{transform:none}}}}"
    swim = ""
    for done in np.linspace(0, 1, 41):
        x = X_START + (X_END - X_START) * done
        nose, tail = course(x), course(x + LENGTH)  # both ends stay on the path
        swim += (f"{done * CROSSING / LOOP * 100:.2f}%{{transform:translate({x:.1f}px,{nose:.1f}px) "
                 f"rotate({np.degrees(np.arctan((tail - nose) / LENGTH)):.1f}deg)}}")
    return (f".tile{{animation:{LOOP:g}s linear infinite}}{part}"
            f".whale{{animation:swim {LOOP:g}s linear {START - LOOP:g}s infinite}}@keyframes swim{{{swim}to{{transform:translate({X_END}px,0)}}}}"
            ".blink{animation:blink 6s linear infinite;transform-origin:0 -1.6px}"
            "@keyframes blink{0%,95%,to{transform:none}96%,98%{transform:scaleY(.1)}}")


def month_labels(weeks, color):
    """Names the first full column of each month. The first and last column may be too short for one."""
    months = [date.fromisoformat(week["contributionDays"][0]["date"]) for week in weeks]
    out = ""
    for i in range(1, len(weeks) - 1):
        if months[i].month != months[i - 1].month:
            out += text(months[i].strftime("%b").lower(), LEFT + i * PITCH, TOP - 35, 21, color)
    return out


def tiles(weeks, first_push):
    level = level_of(weeks)
    out = ""
    for i, week in enumerate(weeks):
        x = LEFT + i * PITCH + TILE / 2
        delay = (START + (X_START - x) / SPEED + first_push) % LOOP - LOOP
        for day in week["contributionDays"]:
            y = TOP + day["weekday"] * PITCH + TILE / 2
            below = y - course(x)
            room = 42 if below > 0 else -34  # the belly needs more than the back
            shift = room * np.exp(-abs(below) / 110)
            turn = shift * .3 * np.sin(i * 2.4 + day["weekday"])
            kind = min(round(abs(turn) / TURN), TURNS - 1)
            across = -abs(shift) if turn < 0 else abs(shift)  # mirrored, a tile turns the other way
            out += (f'<g transform="translate({x:g} {y:g}) scale({across:.1f} {shift:.1f})"><g class="tile turn{kind}" style="animation-delay:{delay:.2f}s">'
                    f'<use href="#t{level(day["contributionCount"])}" transform="scale({1 / across:.4f} {1 / shift:.4f})"/></g></g>')
    return out


def contributions(theme, weeks):
    c = THEME_TILES[theme]
    seconds, push = wake()
    whale = Whale(LENGTH, .32, 9, 2.0, keys=12, line=4, detail=False)
    stitches = (f'<rect x="13" y="13" width="{W - 26}" height="{H - 26}" rx="10" fill="none" stroke="{c["stitch"]}" '
                'stroke-width="2.5" stroke-linecap="round" stroke-dasharray="9 8"/>')
    return document(W, H, "Contributions over the last year",
                    f'<style>{styles(seconds, push)}</style><defs>{tile_shapes(c)}<clipPath id="tiles">{panel(W, H, "")}</clipPath></defs>'
                    + panel(W, H, f'fill="{c["panel"]}"') + stitches
                    + f'<g clip-path="url(#tiles)">{month_labels(weeks, c["label"])}{tiles(weeks, seconds[0])}'
                    + f'<g class="whale"><g transform="scale(-1 1)">{whale.svg(THEMES[theme])}</g></g></g>'
                    + panel(W, H, f'fill="none" stroke="{c["frame"]}" stroke-width="5"'))
