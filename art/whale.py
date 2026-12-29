"""A whale built around a bending spine.

Points on the body are given as (along, across): along runs from 0 at the nose to 1 at the
tail, across from -1 on the back to 1 on the belly. `beat` is the angle of the tail beat.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator

from common import TAU, glide, morph, smooth

# Thickness above and below the spine, from nose to tail.
BACK = PchipInterpolator([0, .03, .08, .16, .3, .5, .7, .85, .95, 1], [6, 30, 50, 68, 82, 74, 46, 25, 14, 7])
BELLY = PchipInterpolator([0, .03, .08, .16, .3, .45, .6, .75, .9, 1], [10, 40, 66, 92, 108, 94, 66, 40, 18, 7])

LAG = 5.2  # how far the tail trails the head in the beat, in radians

# One half of the tail fin as (backwards, sideways), from the root around the tip to the notch.
FLUKE = [(18, 18), (36, 50), (60, 92), (92, 130), (116, 153), (126, 152), (121, 128), (104, 92), (92, 58), (90, 28), (78, 5)]


def jaw(along):
    """The line of the mouth, which carries on as the edge of the white belly."""
    return .12 + .42 * smooth(0, .2, along) + .46 * smooth(.2, .8, along) ** .8


def curve(start, control, end):
    t = np.linspace(0, 1, 8)[:, None]
    return (1 - t) ** 2 * start + 2 * t * (1 - t) * control + t ** 2 * end


def soften(points):
    """Cuts the corners of an open line, twice."""
    for _ in range(2):
        a, b = points[:-1], points[1:]
        cut = np.stack([a * .75 + b * .25, a * .25 + b * .75], 1).reshape(-1, 2)
        points = np.concatenate([points[:1], cut, points[-1:]])
    return points


def rotate(points, angle):
    cos, sin = np.cos(angle), np.sin(angle)
    return points @ np.array([[cos, sin], [-sin, cos]])


def flipper(root, angle, length, width, bend):
    # Cosine spacing puts more points at the ends, where the outline turns.
    t = (1 - np.cos(np.linspace(0, np.pi, 40))) / 2
    half = width * np.sin(np.pi * t ** .62) ** .62 * (1 - .55 * t)
    x, y = t * length, bend * t ** 2 * length
    outline = np.concatenate([np.stack([x, y - half], -1), np.stack([x, y + half * .9], -1)[::-1]])
    return rotate(outline, angle) + root


class Whale:
    def __init__(self, length, scale, swing, period, keys=16, line=6, detail=True, phase=0.0):
        self.length = length
        self.scale = scale    # thickness, 1 being the big whale
        self.swing = swing    # how far the tail moves up and down
        self.period = period  # seconds per tail beat
        self.line = line
        self.detail = detail  # throat grooves, spots and long flippers
        self.beats = phase + np.linspace(0, TAU, keys + 1)

    def spine(self, along, beat):
        along = np.asarray(along, float)
        swing = self.swing * (.06 + np.maximum(along, 0) ** 1.9)
        steady = self.swing * .10 * np.sin(beat)
        return np.stack([-along * self.length, swing * np.sin(beat - LAG * along) - steady], -1)

    def at(self, along, across, beat):
        along, across = np.broadcast_arrays(np.asarray(along, float), np.asarray(across, float))
        forward = self.spine(along - 1e-3, beat) - self.spine(along + 1e-3, beat)
        forward /= np.linalg.norm(forward, axis=-1, keepdims=True)
        normal = np.stack([-forward[..., 1], forward[..., 0]], -1)
        rounded = np.sqrt(np.clip(along / .02, 0, 1))
        thickness = np.where(across < 0, BACK(along), BELLY(along)) * self.scale * rounded
        return self.spine(along, beat) + normal * (across * thickness)[..., None]

    def body(self, beat):
        """Body and tail fin as one outline."""
        along = np.concatenate([[0, .0004, .0015, .0035, .0065, .01, .015, .03, .05], np.linspace(.08, .95, 48)])
        back, belly = self.at(along, -1, beat), self.at(along[::-1], 1, beat)
        tail = soften(np.concatenate([back[-2:], self.fluke(beat), belly[:2]]))
        return [np.concatenate([back[:-2], tail, belly[2:]])]

    def belly(self, beat):
        along = np.concatenate([np.linspace(.004, .2, 18), np.linspace(.2, .8, 32)[1:]])
        back = np.linspace(.8, .004, 52)
        return [np.concatenate([self.at(along, jaw(along), beat), self.at(back, 1, beat)])]

    def mouth(self, beat):
        along = np.linspace(.004, .205, 18)
        corner = .10 * smooth(.17, .205, along)
        return [self.at(along, np.minimum(jaw(along), .54) + corner, beat)]

    def grooves(self, beat):
        lines = []
        for i, depth in enumerate(np.linspace(.2, .86, 6)):
            along = np.linspace(.035 + .012 * i, .56 - .05 * abs(i - 2), 30)
            edge = jaw(along)
            # Stop where the lines would run together, each at a slightly different point.
            gap = (1 - edge) * BELLY(along) * self.scale * .132
            narrowest = 3.2 + (along > .25) * [1, 2.6, 1.5, 3.2, 1.9, 2.9][i]
            lines.append(self.at(along, edge + (1 - edge) * depth, beat)[gap > narrowest])
        return lines

    def near_flipper(self, beat):
        root = self.at(.27, .40, beat)
        return [self.flipper(root, np.radians(124 + 17 * np.sin(beat + .4)), beat)]

    def far_flipper(self, beat):
        root = self.at(.245, .8, beat)
        return [self.flipper(root, np.radians(112 + 17 * np.sin(beat + 1)), beat)]

    def flipper(self, root, angle, beat):
        if self.detail:
            return flipper(root, angle, 250 * self.scale, 31 * self.scale, .22 + .12 * np.sin(beat - .7))
        return flipper(root, angle + .3, 135 * self.scale, 27 * self.scale, .18 + .1 * np.sin(beat - .7))

    def near_flipper_edge(self, beat):
        """The outline without the shoulder, so the flipper grows out of the body."""
        outline = self.near_flipper(beat)[0]
        return [outline[4:-9]]

    def dorsal(self, beat):
        front, rise, tip = self.at(.665, -.9, beat), self.at(.70, -1.7, beat), self.at(.76, -2.0, beat)
        hollow, back = self.at(.735, -1.4, beat), self.at(.75, -.85, beat)
        return [np.concatenate([curve(front, rise, tip), curve(tip, hollow, back)[1:]])]

    def fluke(self, beat):
        root = self.spine(.985, beat)
        backwards = self.spine(1.0, beat) - self.spine(.93, beat)
        backwards /= np.linalg.norm(backwards)
        follow = np.sin(beat - LAG - .9)  # the fin trails the tail that swings it
        backwards = rotate(backwards, .55 * follow)
        sideways = np.array([.30, .62 + .16 * follow])
        shape = [(b, -s) for b, s in FLUKE] + FLUKE[::-1]
        return np.array([root + (backwards * b + sideways * s) * self.scale for b, s in shape])

    def spots(self, beat):
        rng = np.random.default_rng(3)
        head = [(rng.uniform(.03, .16), rng.uniform(-.8, -.25), rng.uniform(2.5, 5)) for _ in range(9)]
        flank = [(rng.uniform(.3, .62), rng.uniform(-.8, -.3), rng.uniform(2.5, 6)) for _ in range(12)]
        angles = np.linspace(0, TAU, 11)[:-1]
        circle = np.stack([np.cos(angles), np.sin(angles)], -1)
        return [self.at(along, across, beat) + radius * circle for along, across, radius in head + flank]

    def eye(self, line):
        """Half closed, like the eyes in the portrait."""
        positions = [self.at(.187, .20, beat) for beat in self.beats]
        x, y = positions[0]
        brow = 6 / self.scale ** .5
        return (f'<g transform="translate({x:.1f} {y:.1f})">{glide(positions, self.period)}<g transform="scale({self.scale})">'
                f'<ellipse rx="13" ry="12" cy="2" fill="{line}"/>'
                f'<path d="M-19-7Q0-13 19-5" fill="none" stroke="{line}" stroke-width="{brow:.1f}" stroke-linecap="round"/>'
                '<ellipse cx="3" cy="2" rx="3" ry="6" fill="#fcfcfc"/></g></g>')

    def part(self, shape, attributes, closed=True):
        return morph([shape(beat) for beat in self.beats], self.period, attributes, closed=closed)

    def svg(self, colors, skin="whale"):
        skin, line = colors[skin], colors["line"]
        stroke = f'stroke="{line}" stroke-width="{self.line}" stroke-linejoin="round" stroke-linecap="round"'

        out = self.part(self.far_flipper, f'fill="{colors["far_fin"]}" {stroke}')
        # Ink under both parts first, then their fill: the joint between them disappears.
        silhouette = (self.dorsal, self.body)
        for shape in silhouette:
            out += self.part(shape, f'fill="{line}" stroke="{line}" stroke-width="{self.line * 2 - 2}" stroke-linejoin="round"')
        for shape in silhouette:
            out += self.part(shape, f'fill="{skin}" stroke="{skin}" stroke-width="1"')

        out += self.part(self.belly, f'fill="{colors["belly"]}"')
        if self.detail:
            groove = f'fill="none" stroke="{colors["groove"]}" stroke-width="{self.line / 2}" stroke-linecap="round"'
            out += self.part(self.grooves, groove, closed=False)
        out += self.part(self.mouth, f'fill="none" {stroke}', closed=False)
        out += self.part(self.near_flipper, f'fill="{skin}"')
        out += self.part(self.near_flipper_edge, f'fill="none" {stroke}', closed=False)
        out += self.eye(line)
        if self.detail:
            out += self.part(self.spots, f'fill="{colors["belly"]}" fill-opacity=".75"')
        return out
