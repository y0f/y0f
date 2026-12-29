"""Draws into dist/. Needs LOGIN and GITHUB_TOKEN; --calendar-only leaves the banner as it is."""
import os
import sys
from pathlib import Path

from calendar_data import fetch_weeks
from common import THEMES, stack
from contributions import contributions

out = Path("dist")
out.mkdir(exist_ok=True)

weeks = fetch_weeks(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"])
for theme in THEMES:
    (out / f"contributions-{theme}.svg").write_text(contributions(theme, weeks), encoding="utf-8")

if "--calendar-only" not in sys.argv:
    from banner import banner  # needs scikit-image, which the scheduled runs do not install

    for theme in THEMES:
        (out / f"banner-{theme}.svg").write_text(banner(theme), encoding="utf-8")

for theme in THEMES:
    drawings = [(out / f"{name}-{theme}.svg").read_text(encoding="utf-8") for name in ("banner", "contributions")]
    (out / f"card-{theme}.svg").write_text(
        stack(drawings, 16, "A whale swims past above the clouds, and through the contributions of the last year"), encoding="utf-8")
