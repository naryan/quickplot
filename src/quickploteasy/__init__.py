"""quickploteasy: a fluent, chainable wrapper around matplotlib.

Example
-------
>>> import quickploteasy as qp
>>> (qp.plot(values)
...    .hist(bins=30)
...    .labels(title="Distribution", x="value", y="count")
...    .theme("dark")
...    .save("dist.png"))
"""

from __future__ import annotations

from .core import Plot, plot
from .themes import available as themes

__all__ = ["Plot", "plot", "themes", "__version__"]

__version__ = "0.1.0"
