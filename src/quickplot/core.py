"""The fluent, chainable Plot builder that wraps matplotlib."""

from __future__ import annotations

from typing import Any

import matplotlib

# Numpy is a hard dependency; pandas is optional.
import numpy as np

from . import themes

try:  # pragma: no cover - exercised indirectly
    import pandas as pd

    _HAS_PANDAS = True
except ImportError:  # pragma: no cover
    pd = None
    _HAS_PANDAS = False


def _is_dataframe(obj: Any) -> bool:
    return _HAS_PANDAS and isinstance(obj, pd.DataFrame)


def _column(data: Any, key: Any) -> Any:
    """Pull a column/field out of a DataFrame or dict, else return as-is."""
    if key is None:
        return data
    if _is_dataframe(data) or isinstance(data, dict):
        return data[key]
    return key  # key was actually the data itself


def _fmt(v: float) -> str:
    """Compact numeric formatting for value labels."""
    if isinstance(v, (int, np.integer)) or float(v).is_integer():
        return f"{int(round(v)):,}"
    if abs(v) >= 100:
        return f"{v:,.0f}"
    if abs(v) >= 10:
        return f"{v:.1f}"
    return f"{v:.2f}"


class Plot:
    """A chainable builder around a single matplotlib Figure/Axes.

    Every configuration method returns ``self`` so calls can be chained:

        >>> import quickplot as qp
        >>> (qp.plot(values)
        ...    .hist(bins=30)
        ...    .title("Distribution")
        ...    .xlabel("value")
        ...    .theme("dark")
        ...    .save("dist.png"))

    The figure/axes are created lazily on first use, so the theme is only
    resolved when drawing actually begins. Chart methods style the marks
    themselves (filled boxes, value-labelled bars, crisp histogram edges)
    using the active theme's palette and chrome roles, so the default output
    looks finished without extra matplotlib fiddling.
    """

    def __init__(self, data: Any = None, *, theme: str | None = None):
        self._data = data
        self._theme = theme or themes.DEFAULT_THEME
        self._fig = None
        self._ax = None
        self._has_labeled_series = False
        self._series = 0  # count of drawn series, for palette assignment

    # -- theme access -----------------------------------------------------

    @property
    def _style(self) -> themes.Theme:
        return themes.resolve(self._theme)

    def _next_color(self) -> str:
        c = self._style.color(self._series)
        self._series += 1
        return c

    # -- lazy figure/axes creation ----------------------------------------

    def _ensure_axes(self):
        if self._ax is None:
            import matplotlib.pyplot as plt

            with matplotlib.rc_context(self._style.rcparams()):
                self._fig, self._ax = plt.subplots()
        return self._ax

    @property
    def fig(self):
        """The underlying matplotlib Figure (created on first access)."""
        self._ensure_axes()
        return self._fig

    @property
    def ax(self):
        """The underlying matplotlib Axes (created on first access)."""
        return self._ensure_axes()

    def _draw(self, func_name: str, *args, **kwargs):
        """Call a matplotlib Axes method inside this plot's theme context."""
        ax = self._ensure_axes()
        if kwargs.pop("_label_series", False) and kwargs.get("label"):
            self._has_labeled_series = True
        with matplotlib.rc_context(self._style.rcparams()):
            getattr(ax, func_name)(*args, **kwargs)
        return self

    # -- resolving data ---------------------------------------------------

    def _resolve(self, value, fallback_key=None):
        """Resolve a user-supplied series against the stored data."""
        if value is None:
            if self._data is None:
                raise ValueError(
                    "No data supplied. Pass data to qp.plot(...) or to the "
                    "chart method directly."
                )
            return _column(self._data, fallback_key)
        return _column(self._data, value)

    # -- chart types ------------------------------------------------------

    def hist(self, data=None, *, bins="auto", label=None, kde=False, **kwargs):
        """Draw a histogram.

        Bars get a crisp surface-coloured edge so adjacent bins separate
        cleanly. Set ``kde=True`` to overlay a smooth density curve (this
        switches the histogram to a density y-scale).
        """
        values = np.asarray(self._resolve(data), dtype=float)
        values = values[np.isfinite(values)]
        color = kwargs.pop("color", None) or self._next_color()
        style = self._style
        kwargs.setdefault("edgecolor", style.surface)
        kwargs.setdefault("linewidth", 0.8)
        kwargs.setdefault("alpha", 0.85)
        if kde:
            kwargs["density"] = True
        ax = self._ensure_axes()
        if label:
            self._has_labeled_series = True
        with matplotlib.rc_context(style.rcparams()):
            ax.hist(values, bins=bins, label=label, color=color, **kwargs)
            if kde:
                xs, ys = _gaussian_kde(values)
                ax.plot(xs, ys, color=color, linewidth=2.2)
        return self

    def line(self, x=None, y=None, *, label=None, **kwargs):
        """Draw a line plot. If only one series is given, it's the y-values."""
        xs, ys = self._xy(x, y)
        kwargs.setdefault("color", self._next_color())
        return self._draw(
            "plot", xs, ys, label=label, _label_series=True, **kwargs
        )

    def scatter(self, x=None, y=None, *, label=None, **kwargs):
        """Draw a scatter plot."""
        xs, ys = self._xy(x, y)
        kwargs.setdefault("color", self._next_color())
        kwargs.setdefault("edgecolors", "none")
        return self._draw(
            "scatter", xs, ys, label=label, _label_series=True, **kwargs
        )

    def bar(self, x=None, y=None, *, label=None, values=True, **kwargs):
        """Draw a bar chart.

        Uses a single accent colour by default and prints a compact value
        label above each bar (disable with ``values=False``). Pass ``color``
        to override.
        """
        xs, ys = self._xy(x, y)
        style = self._style
        color = kwargs.pop("color", None) or style.accent
        kwargs.setdefault("width", 0.68)
        ax = self._ensure_axes()
        if label:
            self._has_labeled_series = True
        with matplotlib.rc_context(style.rcparams()):
            container = ax.bar(xs, ys, label=label, color=color, **kwargs)
            if values:
                ax.bar_label(
                    container,
                    labels=[_fmt(v) for v in np.asarray(ys, dtype=float)],
                    padding=3,
                    fontsize=10,
                    color=style.secondary,
                )
                # Give the labels headroom so they don't clip the top.
                ax.margins(y=0.12)
        self._series += 1
        return self

    def box(self, data=None, *, group_labels=None, **kwargs):
        """Draw a box plot of one or more series.

        Boxes are filled with the theme palette (one hue per group) with a
        bold median, hairline whiskers, and understated outliers.
        ``group_labels`` sets a readable tick label per box instead of
        ``1, 2, ...``.
        """
        values = self._resolve(data)
        style = self._style
        if group_labels is not None:
            kwargs["tick_labels"] = group_labels
        kwargs.setdefault("patch_artist", True)
        kwargs.setdefault("widths", 0.55)
        kwargs.setdefault("showcaps", True)
        ax = self._ensure_axes()
        with matplotlib.rc_context(style.rcparams()):
            bp = ax.boxplot(values, **kwargs)
        self._style_boxplot(bp, style)
        return self

    @staticmethod
    def _style_boxplot(bp, style: themes.Theme) -> None:
        for i, box in enumerate(bp.get("boxes", [])):
            face = style.color(i)
            if hasattr(box, "set_facecolor"):
                box.set_facecolor(face)
                box.set_alpha(0.75)
                box.set_edgecolor(face)
                box.set_linewidth(1.5)
        for whisker in bp.get("whiskers", []):
            whisker.set_color(style.baseline)
            whisker.set_linewidth(1.4)
        for cap in bp.get("caps", []):
            cap.set_color(style.baseline)
            cap.set_linewidth(1.4)
        for median in bp.get("medians", []):
            median.set_color(style.ink)
            median.set_linewidth(2.0)
        for flier in bp.get("fliers", []):
            flier.set(
                marker="o",
                markersize=3,
                markerfacecolor=style.muted,
                markeredgecolor="none",
                alpha=0.5,
            )

    def _xy(self, x, y):
        """Normalize (x, y) inputs into two arrays.

        - Both given -> (x, y).
        - Only one given -> treat it as y, index as x.
        """
        if x is not None and y is not None:
            xr = self._resolve(x)
            return _as_axis(xr), np.asarray(self._resolve(y))
        single = x if x is not None else y
        ys = np.asarray(self._resolve(single))
        return np.arange(len(ys)), ys

    # -- styling ----------------------------------------------------------

    def title(self, text: str, **kwargs):
        """Set the axes title."""
        return self._draw("set_title", text, **kwargs)

    def xlabel(self, text: str, **kwargs):
        """Set the x-axis label."""
        return self._draw("set_xlabel", text, **kwargs)

    def ylabel(self, text: str, **kwargs):
        """Set the y-axis label."""
        return self._draw("set_ylabel", text, **kwargs)

    def labels(self, *, title=None, x=None, y=None):
        """Set several labels at once for convenience."""
        if title is not None:
            self.title(title)
        if x is not None:
            self.xlabel(x)
        if y is not None:
            self.ylabel(y)
        return self

    def xlim(self, low=None, high=None):
        """Set the x-axis limits."""
        return self._draw("set_xlim", low, high)

    def ylim(self, low=None, high=None):
        """Set the y-axis limits."""
        return self._draw("set_ylim", low, high)

    def grid(self, visible: bool = True, **kwargs):
        """Toggle the grid."""
        return self._draw("grid", visible, **kwargs)

    def legend(self, **kwargs):
        """Show the legend. No-op-safe even without labeled series."""
        return self._draw("legend", **kwargs)

    def theme(self, name: str):
        """Switch the theme.

        Prefer setting the theme first (or via ``qp.plot(data, theme=...)``),
        since mark colours are drawn from the theme at draw time. Switching
        after drawing re-applies the surfaces to what's already realized.
        """
        themes.resolve(name)  # validate early
        self._theme = name
        if self._fig is not None:
            style = self._style
            self._fig.set_facecolor(style.surface)
            self._ax.set_facecolor(style.surface)
        return self

    def tight(self):
        """Apply a tight layout."""
        self.fig.tight_layout()
        return self

    # -- terminal operations ----------------------------------------------

    def render(self):
        """Return the underlying ``(fig, ax)`` for further customization."""
        self._ensure_axes()
        return self._fig, self._ax

    def _finalize(self):
        if self._has_labeled_series and self._ax.get_legend() is None:
            self._draw("legend")
        self.fig.tight_layout()

    def save(self, path: str, **kwargs):
        """Save the figure to ``path`` and return self for chaining."""
        self._finalize()
        self.fig.savefig(path, **kwargs)
        return self

    def show(self):
        """Display the figure (in interactive/notebook contexts)."""
        import matplotlib.pyplot as plt

        self._finalize()
        plt.show()
        return self

    def close(self):
        """Close the underlying figure to free memory."""
        if self._fig is not None:
            import matplotlib.pyplot as plt

            plt.close(self._fig)
            self._fig = None
            self._ax = None
        return self

    def __repr__(self) -> str:
        drawn = "drawn" if self._fig is not None else "pending"
        return f"<quickplot.Plot theme={self._theme!r} {drawn}>"


def _as_axis(values):
    """Keep string categories as-is (matplotlib handles them), else ndarray."""
    if _HAS_PANDAS and isinstance(values, pd.Series):
        values = values.tolist()
    if isinstance(values, (list, tuple)) and values and isinstance(values[0], str):
        return list(values)
    arr = np.asarray(values)
    if arr.dtype.kind in "US":  # unicode / bytes strings
        return list(arr)
    return arr


def _gaussian_kde(values: np.ndarray, n: int = 200):
    """A tiny Gaussian KDE (Scott's rule) so we don't pull in scipy."""
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.array([]), np.array([])
    std = values.std(ddof=1)
    bw = std * values.size ** (-1 / 5) if std > 0 else 1.0
    grid = np.linspace(values.min(), values.max(), n)
    # (n, m) matrix of standardized distances -> averaged normal kernels.
    u = (grid[:, None] - values[None, :]) / bw
    dens = np.exp(-0.5 * u**2).sum(axis=1) / (values.size * bw * np.sqrt(2 * np.pi))
    return grid, dens


def plot(data: Any = None, *, theme: str | None = None) -> Plot:
    """Entry point: start a new fluent :class:`Plot`.

    ``data`` may be an array-like, a mapping, or a pandas DataFrame. When a
    DataFrame or dict is given, chart methods can reference columns by name.
    """
    return Plot(data, theme=theme)
