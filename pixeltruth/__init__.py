"""pixel-truth: measure a render against a reference without lying to yourself."""

from .core import (  # noqa: F401
    Stats,
    cell_gap,
    compare,
    core_box,
    histogram,
    isolate,
    luma,
    measure,
    speck_density,
    to_rgb,
)

__version__ = "0.3.0"
__all__ = [
    "Stats", "cell_gap", "compare", "core_box", "histogram",
    "isolate", "luma", "measure", "speck_density", "to_rgb",
]
