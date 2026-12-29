"""The banner: the character from the profile picture above the clouds, and a whale passing by."""
import numpy as np

from clouds import cloud_band
from common import LOOP, TAU, THEMES, document, glide, panel
from portrait import GUST, portrait
from whale import Whale

W, H = VIEW = 1280, 400
CRATERS = [(788, 118, 20), (826, 80, 9), (986, 150, 24), (951, 88, 11), (776, 215, 13)]  # x, y, radius
STREAKS = [(58, 330, 5, .1), (104, 210, 4, .45), (150, 400, 6, 0), (206, 240, 4, .6), (244, 300, 5, .25)]  # y, length, thickness, delay


def halftone(color):
    """Manga screentone: rows of dots that shrink towards the horizon."""
    rows = ""
    for i, y in enumerate(range(4, 236, 9)):
        size = 8.2 * (1 - y / 240) ** .8
        rows += f'<path d="M{-(i % 2) * 5.5 - 4} {y}H{W + 10}" stroke-width="{size:.1f}"/>'
    return f'<g stroke="{color}" stroke-linecap="round" stroke-dasharray="0 11" fill="none">{rows}</g>'


def stars():
    rng = np.random.default_rng(8)
    out = ""
    for _ in range(46):
        x, y = rng.uniform(10, W - 10), rng.uniform(8, 250)
        r = rng.choice([1.6, 2, 2.6, 4.5], p=[.4, .3, .2, .1])
        if r > 4:
            tip = f"{r * 2.6:.1f}"
            shape = f"M0-{tip}Q0 0 {tip} 0Q0 0 0 {tip}Q0 0-{tip} 0Q0 0 0-{tip}z"
        else:
            shape = f"M{-r} 0a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0{-2 * r} 0"
        seconds, offset = rng.choice([3, 4, 6]), rng.uniform(0, 6)
        out += (f'<path transform="translate({x:.0f} {y:.0f})" d="{shape}"><animate attributeName="opacity" dur="{seconds}s" '
                f'begin="{-offset:.1f}s" repeatCount="indefinite" values="1;.25;1"/></path>')
    return f'<g fill="#e6e6e6">{out}</g>'


def wind(color):
    """Tapered streaks thrown back by the whale's tail."""
    out = ""
    for y, length, thickness, delay in STREAKS:
        start, end = (GUST - .1 + delay) / LOOP, (GUST + .75 + delay) / LOOP
        middle = f"{length * .35:.0f}"
        times = f' keyTimes="0;{start:.4f};{start:.4f};{end:.4f};{end:.4f};1"'
        waiting = (-900, y)
        flight = glide([waiting, waiting, (1300, y - 8), (-460, y + 10), waiting, waiting], LOOP, times, decimals=0)
        out += f'<path d="M0 0Q{middle}{-thickness - 9} {length} -6Q{middle}{thickness // 2 - 9} 0 0z" transform="translate(-900 {y})">{flight}</path>'
    return f'<g fill="{color}" fill-opacity=".42">{out}</g>'


def swim(x_start, x_end, y, rise):
    """Crosses the picture once per loop, in a shallow arc with a little bobbing."""
    t = np.linspace(0, 1, 33)
    x = x_start + (x_end - x_start) * t
    height = y - rise * np.sin(np.pi * t) + 8 * np.sin(TAU * t * 3)
    return glide(zip(x, height), LOOP)


def fish_shape(bend):
    return f"M15 0Q4-8-10-1L-20{-7 + bend}Q-16 {bend * .5:.1f}-20 {7 + bend}L-10 1Q4 8 15 0z"


def school(fill, keyline):
    rng = np.random.default_rng(12)
    out, placed = "", []
    for i in range(20):
        size = rng.uniform(.55, 1.15)
        while True:  # no two fish on top of each other
            behind, above = -rng.gamma(2.2, 72), rng.normal(0, 42)
            if all(np.hypot((behind - x) / 46, (above - y) / 20) > 1 for x, y in placed):
                break
        placed.append((behind, above))
        t = np.linspace(0, 1, 25)
        x = -140 + (W + 700) * t + behind + 24 * np.sin(TAU * t * 3 + i)
        y = 116 + above + 30 * np.sin(TAU * t * 2 - behind * .008) + 4 * np.sin(TAU * t * 5 + i * 2.1)
        beat = rng.uniform(.32, .5)
        out += (f'<g>{glide(zip(x, y), LOOP, decimals=0)}<path transform="scale({size:.2f})" fill="{fill}" stroke="{keyline}" '
                f'stroke-width="{2.6 / size:.1f}" paint-order="stroke" d="{fish_shape(0)}"><animate attributeName="d" dur="{beat:.2f}s" '
                f'repeatCount="indefinite" values="{fish_shape(3)};{fish_shape(-3)};{fish_shape(3)}"/></path></g>')
    return out


def banner(theme):
    c = THEMES[theme]
    night = theme == "night"
    whale = Whale(900, 1.0, 78, 4.0, phase=.8)  # keeps the tail low while it passes behind the hair
    calf = Whale(250, .30, 30, 2.0, keys=12, line=4.5, detail=False)

    scene = f'<path fill="{c["sky"]}" d="M0 0h{W}v{H}H0z"/>' + halftone(c["dot"])
    if night:
        scene += stars()
    scene += f'<circle cx="881" cy="176" r="150" fill="{c["moon"]}"/>'
    if night:
        craters = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in CRATERS)
        scene += f'<g fill="#d8d8d8">{craters}</g>'
    scene += cloud_band(VIEW, seed=4, base=330, height=80, puffs=17, depth=34, colors=c["far_cloud"], line="none", line_width=0, seconds=96)
    scene += wind(c["wind"])
    scene += f'<g>{swim(-60, W + 1130, 215, 22)}{whale.svg(c)}</g>'
    scene += school(c["fish"], c["keyline"])
    scene += f'<g>{swim(-560, W + 630, 268, 18)}{calf.svg(c, skin="calf")}</g>'
    scene += cloud_band(VIEW, seed=9, base=376, height=40, puffs=20, depth=26, colors=c["mid_cloud"], line=c["line"], line_width=5, seconds=48)
    breathe = glide([(0, 0), (0, 5), (0, 0)], 4, ' calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"', decimals=0)
    scene += f'<g transform="translate(713 20) scale(.75)"><g>{breathe}{portrait(c["rim"])}</g></g>'
    scene += cloud_band(VIEW, seed=17, base=420, height=22, puffs=19, depth=30, colors=c["near_cloud"], line=c["line"], line_width=6, seconds=24)

    return document(W, H, "A bored character above the clouds while a whale swims past",
                    f'<clipPath id="a">{panel(W, H, "")}</clipPath><g clip-path="url(#a)">{scene}</g>'
                    + panel(W, H, f'fill="none" stroke="{c["frame"]}" stroke-width="5"'))
