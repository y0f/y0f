"""Bands of cloud that scroll past without a visible repeat."""
import numpy as np
from skimage import measure

from common import TAU, path

GRID = 2      # pixels per sample when tracing the outline
MARGIN = 40   # how far a band runs past the edges of the picture


def union(fields, crease):
    """Merges distance fields, rounding the creases between them by about `crease` pixels."""
    top = np.max(fields, 0)
    return top + crease * np.log(sum(np.exp((field - top) / crease) for field in fields))


def outline(field):
    loops = []
    for contour in measure.find_contours(np.pad(field, 1, constant_values=-1), 0):
        points = measure.approximate_polygon((contour[:, ::-1] - 1) * GRID, .07)
        if len(points) > 8:
            loops.append(points)
    return loops


def crop(loops, right):
    """Squeezes everything outside the band onto its edge and drops the points that pile up there."""
    out = []
    for points in loops:
        points = points.copy()
        x = points[:, 0] = np.clip(points[:, 0], -MARGIN, right + MARGIN)
        keep = np.ones(len(points), bool)
        keep[1:-1] = (x[1:-1] != x[:-2]) | (x[1:-1] != x[2:])
        out.append(points[keep])
    return out


def cloud_band(view, seed, base, height, puffs, depth, colors, line, line_width, seconds):
    """One row of puffs around y=base, repeating every `view` width. The shade starts `depth` below the outline."""
    width, view_height = view
    rng = np.random.default_rng(seed)
    y_grid, x_grid = np.mgrid[0:view_height + 60:GRID, 0:width * 2 + 80:GRID].astype(float)
    spacing = width / puffs

    fields = [y_grid - base + 7]  # everything below the puffs is cloud too
    for i in range(puffs):
        x = (i + rng.uniform(.1, .9)) * spacing
        r = spacing * rng.uniform(.8, 1.05)
        swell = .5 + .5 * np.sin(x / width * TAU * 2 + seed)
        y = base - height * swell * rng.uniform(.55, 1)
        for repeat in (-1, 0, 1, 2):
            fields.append(r - np.hypot(x_grid - x - repeat * width, y_grid - y))
    cloud = path(crop(outline(union(fields, crease=1.5)), width * 2))
    fill, shade = colors
    return (f'<g><animateTransform attributeName="transform" type="translate" dur="{seconds}s" repeatCount="indefinite" from="0 0" to="{-width} 0"/>'
            f'<path fill="{fill}" stroke="{line}" stroke-width="{line_width}" stroke-linejoin="round" d="{cloud}"/>'
            f'<path fill="{shade}" transform="translate(0 {depth})" d="{cloud}"/></g>')
