"""The character from the profile picture, with hair that moves in the wind.

portrait.json holds the picture as traced polygons in its original 460 x 460 pixels.
"""
import json

import numpy as np

from common import HERE, LOOP, TAU, morph, path, smooth

GUST = 18.6  # seconds into the loop, when the whale's tail passes

INK = "#333333"
TONES = {"white": "#fcfcfc", "shirt": "#cccccc", "hair": "#adadad", "tee": "#6f6f6f"}
PUPILS = (10, 11)  # the two white slits, which look around

FACE = 240, 205       # centre of the part that keeps still
LOCK_ROOT = 262, 76   # where the single upright lock grows from
LOCK_X, LOCK_REACH = 256, 60

LOOK = [(0, 0), (.08, 0), (.2, -9), (.5, -1), (.8, 9), (.9, 9), (1, 0)]  # (part of the loop, sideways): follows the whale
BLINKS = [(2.6, .13), (8.9, .13), (9.25, .13), (15.4, .13), (GUST + .15, .75), (22.6, .13)]  # (start, seconds)


def gust(time):
    """Strength of the wind: sudden start, slow fade."""
    since = time - GUST
    if since < 0:
        return 0.0
    return (1 - np.exp(-since * 5)) * np.exp(-max(since - .9, 0) * 1.5)


def sway(points, time):
    """Where the points of the drawing are at a given time."""
    x, y = points[:, 0], points[:, 1]
    from_face = np.hypot((x - FACE[0]) / 150, (y - FACE[1]) / 125)
    loose = smooth(.78, 1.5, from_face) * (1 - smooth(318, 392, y))  # hair tips yes, face and shirt no
    lock = np.abs(x - LOCK_X) < LOCK_REACH
    breeze = TAU * time / 4
    wind = gust(time)
    push = wind * (1 - .62 * smooth(250, 340, x))  # less on the sheltered side, where locks would fold up

    dx = -5 + 6 * np.sin(breeze - y * .014 + x * .008) - push * 34 + push * 11 * np.sin(9.5 * time - y * .035 + x * .02)
    dy = 3.5 * np.sin(breeze + 1.1 + x * .017) - push * 15 + push * 9 * np.sin(8.3 * time + x * .04)
    dx *= 1 - .7 * smooth(80, 40, y) * lock
    moved = points + np.stack([dx, dy], -1) * loose[:, None]

    # The upright lock swings around its root and springs back after the gust.
    since = max(time - GUST, 0)
    spring = 20 * np.exp(-since * .95) * np.sin(since * 7.5)
    angle = np.radians(5 * np.sin(breeze + .6) - 20 * wind + spring) * smooth(80, 20, y) * lock
    from_root = moved - LOCK_ROOT
    cos, sin = np.cos(angle), np.sin(angle)
    return LOCK_ROOT + np.stack([from_root[:, 0] * cos - from_root[:, 1] * sin,
                                 from_root[:, 0] * sin + from_root[:, 1] * cos], -1)


def key_times():
    """Close together during the gust, further apart in the calm."""
    return np.concatenate([np.arange(0, 18.5, .5), np.arange(185, 230) / 10, np.arange(23, LOOP + .01, .25)])


def eyes(slits):
    look_times = ";".join(f"{t:g}" for t, _ in LOOK)
    look = ";".join(f"{x} 0" for _, x in LOOK)
    ease = ";".join([".4 0 .6 1"] * (len(LOOK) - 1))
    blink_times, closed = [0], [0]
    for start, seconds in BLINKS:
        blink_times += [start, start + seconds]
        closed += [1, 0]
    return (f'<g><animateTransform attributeName="transform" type="translate" dur="{LOOP:g}s" repeatCount="indefinite" '
            f'calcMode="spline" keyTimes="{look_times}" keySplines="{ease}" values="{look}"/>'
            f'<path fill="{TONES["white"]}" d="{path(slits)}"/></g>'
            f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" dur="{LOOP:g}s" repeatCount="indefinite" '
            f'keyTimes="{";".join(f"{t / LOOP:.4f}" for t in blink_times)}" values="{";".join(map(str, closed))}"/>'
            f'<path fill="{TONES["white"]}" d="M144 258q24-5 51 0q2 46-27 46t-24-46zM262 258q24-5 48 0q3 46-24 46t-24-46z"/>'
            f'<path d="M144 283q23 9 46 0M264 283q24 9 47 0" fill="none" stroke="{INK}" stroke-width="8" stroke-linecap="round"/></g>')


def portrait(rim):
    traced = json.loads((HERE / "portrait.json").read_text())
    regions = {}
    for fill in traced["fills"]:
        regions.setdefault((fill["id"], fill["tone"]), []).append(np.array(fill["pts"]))
    slits = [points for (region, _), loops in regions.items() if region in PUPILS for points in loops]

    times = key_times()

    def draw(loops, attributes):
        frames = [[sway(points, time) for points in loops] for time in times]
        if max(np.abs(a - b).max() for frame in frames for a, b in zip(frame, loops)) < .25:
            return f'<path {attributes} d="{path(loops)}"/>'
        return morph(frames, LOOP, attributes, times=times / LOOP)

    # The rim keeps the figure apart from the whale behind it and from the night.
    out = f'<use href="#h" stroke="{rim}" stroke-width="9" stroke-linejoin="round"/>'
    out += draw([np.array(points) for points in traced["line"]], f'id="h" fill="{INK}"')
    for (region, tone), loops in regions.items():
        if region not in PUPILS:
            out += draw(loops, f'fill="{TONES[tone]}" fill-rule="evenodd"')
    return out + eyes(slits)
