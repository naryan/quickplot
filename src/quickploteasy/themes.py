"""Themes for quickploteasy.

A :class:`Theme` bundles matplotlib ``rcParams`` (chrome: surfaces, ink, grid)
with the extra role colors that chart methods use to style the *marks*
themselves (palette, accent, baseline). Themes are applied locally to a single
figure via ``matplotlib.rc_context`` so they never leak into global matplotlib
state.

The palette and chrome roles are the validated reference instance from the
data-viz method: colorblind-checked categorical hues stepped separately for the
light and dark surfaces, plus contrast-checked ink and hairline roles.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import fonts


@dataclass(frozen=True)
class Theme:
    """A named look: rcParams chrome + role colors for mark styling."""

    name: str
    surface: str          # figure/axes background
    ink: str              # primary text
    secondary: str        # secondary text (labels)
    muted: str            # axis ticks / de-emphasized
    grid: str             # hairline gridlines
    baseline: str         # axis spine / bottom baseline
    context: str          # de-emphasized marks (gray bars behind a highlight)
    palette: list[str]    # categorical series colors, in fixed order
    grid_axis: str = "y"  # which axis carries the grid
    _rc_extra: dict = field(default_factory=dict)

    @property
    def accent(self) -> str:
        """The primary series color (categorical slot 1)."""
        return self.palette[0]

    def color(self, i: int) -> str:
        """Categorical color for series index ``i`` (wraps if needed)."""
        return self.palette[i % len(self.palette)]

    def rcparams(self) -> dict:
        """Build the matplotlib rcParams dict for this theme."""
        from cycler import cycler

        fonts.register()
        rc = {
            "figure.figsize": (8.4, 5.4),
            "figure.dpi": 120,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.25,
            "figure.facecolor": self.surface,
            "axes.facecolor": self.surface,
            "savefig.facecolor": self.surface,
            "axes.prop_cycle": cycler(color=self.palette),
            # Frameless: no spines at all; a soft baseline is drawn per-chart
            # where it helps (bars). Grid + labels carry the structure.
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.edgecolor": self.baseline,
            "axes.linewidth": 1.0,
            # Grid: a single-axis hairline, well behind the marks.
            "axes.grid": True,
            "axes.grid.axis": self.grid_axis,
            "axes.axisbelow": True,
            "grid.color": self.grid,
            "grid.linewidth": 0.9,
            "grid.alpha": 1.0,
            # Typography — Inter, with clean fallbacks.
            "font.family": "sans-serif",
            "font.sans-serif": fonts.SANS_STACK,
            "font.size": 11,
            "text.color": self.ink,
            "axes.titlesize": 15,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.titlepad": 14,
            "axes.titlecolor": self.ink,
            "axes.labelsize": 11,
            "axes.labelweight": 500,
            "axes.labelcolor": self.secondary,
            "axes.labelpad": 8,
            "xtick.color": self.muted,
            "ytick.color": self.muted,
            "xtick.labelcolor": self.secondary,
            "ytick.labelcolor": self.secondary,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 7,
            "ytick.major.pad": 7,
            "legend.frameon": False,
            "legend.fontsize": 10.5,
            "legend.labelcolor": self.secondary,
            "legend.handlelength": 1.1,
            "legend.handleheight": 1.1,
            "legend.borderaxespad": 0.0,
            "lines.linewidth": 2.4,
            "lines.solid_capstyle": "round",
            "lines.markersize": 6,
            "patch.linewidth": 0,
        }
        rc.update(self._rc_extra)
        return rc


# -- Validated reference palettes (data-viz method) -----------------------

_PALETTE_LIGHT = [
    "#2a78d6",  # blue
    "#eb6834",  # orange
    "#1baf7a",  # aqua
    "#eda100",  # yellow
    "#e87ba4",  # magenta
    "#008300",  # green
    "#4a3aa7",  # violet
    "#e34948",  # red
]

_PALETTE_DARK = [
    "#3987e5",  # blue
    "#d95926",  # orange
    "#199e70",  # aqua
    "#c98500",  # yellow
    "#d55181",  # magenta
    "#008300",  # green
    "#9085e9",  # violet
    "#e66767",  # red
]


THEMES: dict[str, Theme] = {
    "light": Theme(
        name="light",
        surface="#fcfcfb",
        ink="#0b0b0b",
        secondary="#52514e",
        muted="#898781",
        grid="#ecece8",
        baseline="#c3c2b7",
        context="#d6d5cf",
        palette=_PALETTE_LIGHT,
    ),
    "dark": Theme(
        name="dark",
        surface="#1a1a19",
        ink="#ffffff",
        secondary="#c3c2b7",
        muted="#898781",
        grid="#2a2a28",
        baseline="#383835",
        context="#3d3d3a",
        palette=_PALETTE_DARK,
    ),
    # Ink-on-paper: no fills-by-default feel, grid off, for print/minimal decks.
    "minimal": Theme(
        name="minimal",
        surface="#ffffff",
        ink="#111111",
        secondary="#444444",
        muted="#888888",
        grid="#efefef",
        baseline="#bdbdbd",
        context="#dedede",
        palette=_PALETTE_LIGHT,
        _rc_extra={"axes.grid": False},
    ),
}

DEFAULT_THEME = "light"


def resolve(name: str) -> Theme:
    """Return the :class:`Theme` for a named theme."""
    try:
        return THEMES[name]
    except KeyError:
        raise ValueError(
            f"Unknown theme {name!r}. Available: {', '.join(sorted(THEMES))}"
        ) from None


def rcparams(name: str) -> dict:
    """Return the rcParams dict for a named theme (for ``rc_context``)."""
    return resolve(name).rcparams()


def available() -> list[str]:
    """Return the list of built-in theme names."""
    return sorted(THEMES)
