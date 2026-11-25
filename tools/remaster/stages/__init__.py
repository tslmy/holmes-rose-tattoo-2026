"""Stage registry, in pipeline order."""

from __future__ import annotations

from . import (assemble, baseline, brief, clean_plates, delegate, extract, geometry, hero_poses, hero_walks, npcs, prepare, props, qa, redraw_bg, selftest,
               sprite_test)
from .stubs import STUBS

_ORDER = ["extract", "prepare", "brief", "baseline", "redraw-bg", "cast", "redraw-sprites", "geometry",
          "interpolate", "qa", "sprite-test", "hero-walks", "hero-poses", "props", "npcs", "clean-plates", "assemble", "smoke", "delegate"]

STAGES = {stage.NAME: stage for stage in (delegate, extract, prepare, brief, baseline, redraw_bg, geometry, qa, sprite_test,
                                          hero_walks, hero_poses, props, npcs,
                                          clean_plates, assemble, selftest, *STUBS)}
PIPELINE = [name for name in _ORDER if name in STAGES]


def get(name: str):
    try:
        return STAGES[name]
    except KeyError:
        raise SystemExit(f"unknown stage {name!r}; known: {', '.join(PIPELINE)}, run, status, review")
