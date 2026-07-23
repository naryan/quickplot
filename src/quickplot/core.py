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
    resolved when drawing actually begins.
    """

    def __init__(self, data: Any = None, *, theme: str | None = None):
        self._data = data
        self._theme = theme or themes.DEFAULT_THEME
        self._fig = None
        self._ax = None
        self._has_labeled_series = False

    # -- lazy figure/axes creation ----------------------------------------

    def _ensure_axes(self):
        if self._ax is None:
            import matplotlib.pyplot as plt

            with matplotlib.rc_context(themes.resolve(self._theme)):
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
        if kwargs.pop("_label_series", False) and "label" in kwargs:
            self._has_labeled_series = True
        with matplotlib.rc_context(themes.resolve(self._theme)):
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

    def hist(self, data=None, *, bins="auto", label=None, **kwargs):
        """Draw a histogram of ``data`` (or the stored data)."""
        values = self._resolve(data)
        return self._draw(
            "hist", np.asarray(values), bins=bins, label=label,
            _label_series=label is not None, **kwargs
        )

    def line(self, x=None, y=None, *, label=None, **kwargs):
        """Draw a line plot. If only one series is given, it's the y-values."""
        xs, ys = self._xy(x, y)
        return self._draw(
            "plot", xs, ys, label=label,
            _label_series=label is not None, **kwargs
        )

    def scatter(self, x=None, y=None, *, label=None, **kwargs):
        """Draw a scatter plot."""
        xs, ys = self._xy(x, y)
        return self._draw(
            "scatter", xs, ys, label=label,
            _label_series=label is not None, **kwargs
        )

    def bar(self, x=None, y=None, *, label=None, **kwargs):
        """Draw a bar chart."""
        xs, ys = self._xy(x, y)
        return self._draw(
            "bar", xs, ys, label=label,
            _label_series=label is not None, **kwargs
        )

    def box(self, data=None, *, group_labels=None, **kwargs):
        """Draw a box plot of one or more series.

        ``group_labels`` sets a tick label per box (e.g. ``["No disease",
        "Disease"]``) so groups are readable instead of ``1, 2, ...``.
        """
        values = self._resolve(data)
        if group_labels is not None:
            kwargs["tick_labels"] = group_labels
        return self._draw("boxplot", values, **kwargs)

    def _xy(self, x, y):
        """Normalize (x, y) inputs into two arrays.

        - Both given -> (x, y).
        - Only one given -> treat it as y, index as x.
        """
        if x is not None and y is not None:
            return np.asarray(self._resolve(x)), np.asarray(self._resolve(y))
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

        If the figure has not been drawn yet the new theme applies to
        everything. Because rcParams are captured at draw time, switching
        after drawing only affects subsequently drawn elements, so prefer
        setting the theme first (or via ``qp.plot(data, theme=...)``).
        """
        themes.resolve(name)  # validate early
        self._theme = name
        if self._fig is not None:
            # Re-apply figure/axes face colors that are already realized.
            params = themes.resolve(name)
            self._fig.set_facecolor(params.get("figure.facecolor", "white"))
            self._ax.set_facecolor(params.get("axes.facecolor", "white"))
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

    def save(self, path: str, **kwargs):
        """Save the figure to ``path`` and return self for chaining."""
        if self._has_labeled_series:
            self._draw("legend")
        self.fig.tight_layout()
        self.fig.savefig(path, **kwargs)
        return self

    def show(self):
        """Display the figure (in interactive/notebook contexts)."""
        import matplotlib.pyplot as plt

        if self._has_labeled_series:
            self._draw("legend")
        self.fig.tight_layout()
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


def plot(data: Any = None, *, theme: str | None = None) -> Plot:
    """Entry point: start a new fluent :class:`Plot`.

    ``data`` may be an array-like, a mapping, or a pandas DataFrame. When a
    DataFrame or dict is given, chart methods can reference columns by name.
    """
    return Plot(data, theme=theme)
