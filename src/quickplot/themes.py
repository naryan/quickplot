"""Built-in themes for quickplot.

A theme is just a dict of matplotlib rcParams overrides. Themes are applied
locally to a single figure via ``matplotlib.rc_context`` so they never leak
into the user's global matplotlib state.
"""

from __future__ import annotations

# A restrained, modern default palette (colorblind-friendly-ish ordering).
_PALETTE = [
    "#4C72B0",  # blue
    "#DD8452",  # orange
    "#55A868",  # green
    "#C44E52",  # red
    "#8172B3",  # purple
    "#937860",  # brown
    "#DA8BC3",  # pink
    "#8C8C8C",  # gray
]

_BASE = {
    "figure.figsize": (8, 5),
    "figure.dpi": 110,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    # axes.prop_cycle is injected per-theme in _make() from _PALETTE.
    "axes.grid": True,
    "axes.grid.axis": "y",
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.titlepad": 12,
    "axes.labelsize": 11,
    "legend.frameon": False,
    "font.size": 11,
}


def _cycler_from(colors):
    from cycler import cycler

    return cycler(color=colors)


THEMES: dict[str, dict] = {}


def _make(name: str, overrides: dict) -> None:
    params = {k: v for k, v in _BASE.items() if v is not None}
    params["axes.prop_cycle"] = _cycler_from(_PALETTE)
    params.update(overrides)
    THEMES[name] = params


_make(
    "light",
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#333333",
        "text.color": "#222222",
        "axes.labelcolor": "#222222",
        "xtick.color": "#444444",
        "ytick.color": "#444444",
        "grid.color": "#cccccc",
    },
)

_make(
    "dark",
    {
        "figure.facecolor": "#1e1e1e",
        "axes.facecolor": "#1e1e1e",
        "axes.edgecolor": "#cccccc",
        "text.color": "#e6e6e6",
        "axes.labelcolor": "#e6e6e6",
        "xtick.color": "#bbbbbb",
        "ytick.color": "#bbbbbb",
        "grid.color": "#444444",
    },
)

_make(
    "minimal",
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#888888",
        "axes.grid": False,
        "text.color": "#222222",
        "axes.labelcolor": "#222222",
        "xtick.color": "#444444",
        "ytick.color": "#444444",
    },
)

DEFAULT_THEME = "light"


def resolve(name: str) -> dict:
    """Return the rcParams dict for a named theme."""
    try:
        return THEMES[name]
    except KeyError:
        raise ValueError(
            f"Unknown theme {name!r}. Available: {', '.join(sorted(THEMES))}"
        ) from None


def available() -> list[str]:
    """Return the list of built-in theme names."""
    return sorted(THEMES)
