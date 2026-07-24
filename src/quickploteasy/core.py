"""The fluent, chainable Plot builder that wraps matplotlib."""

from __future__ import annotations

from typing import Any

import matplotlib
import matplotlib.colors as mcolors

# Numpy is a hard dependency; pandas is optional.
import numpy as np
from matplotlib.lines import Line2D as _Line2D
from matplotlib.patches import Rectangle as _Rectangle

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

        >>> import quickploteasy as qp
        >>> (qp.plot(values)
        ...    .hist(bins=30)
        ...    .title("Distribution")
        ...    .subtitle("Where the mass sits")
        ...    .theme("dark")
        ...    .save("dist.png"))

    The figure/axes are created lazily on first use. Chart methods style the
    marks themselves — rounded bars with value labels, gradient area fills,
    palette-filled boxes, crisp histograms — and the plot is wrapped in an
    editorial frame (headline / subtitle / source) on finalize, so the default
    output looks designed rather than default.
    """

    def __init__(self, data: Any = None, *, theme: str | None = None):
        self._data = data
        self._theme = theme or themes.DEFAULT_THEME
        self._fig = None
        self._ax = None
        self._has_labeled_series = False
        self._series = 0
        # Editorial frame text.
        self._headline: str | None = None
        self._subtitle: str | None = None
        self._source: str | None = None
        # Deferred styling flags handled at finalize.
        self._round_bars = False
        self._baseline = False
        self._strip_yaxis = False
        self._finalized = False
        # Direct-labelling: end-of-line labels replace a legend for line/area.
        self._line_labels: list[tuple] = []
        self._nonline_labeled = False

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
        cleanly. ``kde=True`` overlays a smooth density curve (switching the
        histogram to a density y-scale).
        """
        values = np.asarray(self._resolve(data), dtype=float)
        values = values[np.isfinite(values)]
        color = kwargs.pop("color", None) or self._next_color()
        style = self._style
        kwargs.setdefault("edgecolor", style.surface)
        kwargs.setdefault("linewidth", 0.8)
        kwargs.setdefault("alpha", 0.9)
        if kde:
            kwargs["density"] = True
        ax = self._ensure_axes()
        if label:
            self._has_labeled_series = True
            self._nonline_labeled = True
        with matplotlib.rc_context(style.rcparams()):
            ax.hist(values, bins=bins, label=label, color=color, **kwargs)
            if kde:
                xs, ys = _gaussian_kde(values)
                ax.plot(xs, ys, color=color, linewidth=2.4)
        return self

    def line(self, x=None, y=None, *, label=None, fill=False, **kwargs):
        """Draw a line plot. ``fill=True`` adds a gradient area beneath it.

        If only one series is given it is treated as the y-values.
        """
        xs, ys = self._xy(x, y)
        color = kwargs.pop("color", None) or self._next_color()
        ax = self._ensure_axes()
        if label:
            self._has_labeled_series = True
            # Remember the series end-point for a direct label at finalize.
            self._line_labels.append((label, color, xs[-1], float(ys[-1])))
        with matplotlib.rc_context(self._style.rcparams()):
            ax.plot(xs, ys, label=label, color=color, **kwargs)
            if fill:
                _gradient_area(ax, xs, ys, color)
        return self

    def area(self, x=None, y=None, *, label=None, **kwargs):
        """Draw a line with a gradient area fill (shorthand for line+fill)."""
        return self.line(x, y, label=label, fill=True, **kwargs)

    def scatter(self, x=None, y=None, *, label=None, **kwargs):
        """Draw a scatter plot."""
        xs, ys = self._xy(x, y)
        kwargs.setdefault("color", self._next_color())
        kwargs.setdefault("edgecolors", "none")
        kwargs.setdefault("alpha", 0.85)
        if label:
            self._nonline_labeled = True
        return self._draw(
            "scatter", xs, ys, label=label, _label_series=True, **kwargs
        )

    def bar(self, x=None, y=None, *, label=None, values=True, round=True,
            highlight=None, **kwargs):
        """Draw a bar chart.

        Bars have rounded tops, a bold value label above each (disable with
        ``values=False``), and a soft baseline. When every bar is labelled the
        y-axis is dropped as redundant ink.

        ``highlight`` tells the story with colour: pass a bar index, or
        ``"max"`` / ``"min"``, to paint that bar in the accent colour and let
        the rest recede to a neutral gray. Pass ``color`` to override the base.
        """
        xs, ys = self._xy(x, y)
        ys_arr = np.asarray(ys, dtype=float)
        style = self._style
        base = kwargs.pop("color", None) or style.accent
        kwargs.setdefault("width", 0.66)

        if highlight is not None:
            hi = _resolve_highlight(highlight, ys_arr)
            colors = [style.context] * len(ys_arr)
            if 0 <= hi < len(colors):
                colors[hi] = base
        else:
            colors = base

        ax = self._ensure_axes()
        if label:
            self._has_labeled_series = True
            self._nonline_labeled = True
        with matplotlib.rc_context(style.rcparams()):
            container = ax.bar(xs, ys_arr, label=label, color=colors, **kwargs)
            if values:
                ax.bar_label(
                    container,
                    labels=[_fmt(v) for v in ys_arr],
                    padding=5,
                    fontsize=11.5,
                    color=style.ink,
                    fontweight=700,
                )
                ax.margins(y=0.18)
                self._strip_yaxis = True
        self._round_bars = self._round_bars or round
        self._baseline = True
        self._series += 1
        return self

    def box(self, data=None, *, group_labels=None, **kwargs):
        """Draw a box plot of one or more series.

        Boxes are filled with the theme palette (one hue per group) with a
        bold median, hairline whiskers, and understated outliers.
        ``group_labels`` sets a readable tick label per box.
        """
        values = self._resolve(data)
        style = self._style
        if group_labels is not None:
            kwargs["tick_labels"] = group_labels
        kwargs.setdefault("patch_artist", True)
        kwargs.setdefault("widths", 0.5)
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
                box.set_alpha(0.8)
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
            median.set_linewidth(2.2)
        for flier in bp.get("fliers", []):
            flier.set(
                marker="o", markersize=3,
                markerfacecolor=style.muted, markeredgecolor="none", alpha=0.5,
            )

    # -- modern distribution / ranking forms ------------------------------

    def lollipop(self, x=None, y=None, *, label=None, values=True,
                 highlight=None, **kwargs):
        """Draw a lollipop chart — a lighter, more modern bar chart.

        A thin stem and a dot replace each heavy bar, so many categories stay
        legible. Supports the same ``highlight`` (index / ``"max"`` / ``"min"``)
        and ``values`` labelling as :meth:`bar`.
        """
        xs, ys = self._xy(x, y)
        ys_arr = np.asarray(ys, dtype=float)
        style = self._style
        base = kwargs.pop("color", None) or style.accent
        if highlight is not None:
            hi = _resolve_highlight(highlight, ys_arr)
            colors = [style.context] * len(ys_arr)
            if 0 <= hi < len(colors):
                colors[hi] = base
        else:
            colors = [base] * len(ys_arr)

        ax = self._ensure_axes()
        positions = np.arange(len(ys_arr)) if not _is_numeric(xs) else np.asarray(xs)
        with matplotlib.rc_context(style.rcparams()):
            for xi, yi, c in zip(positions, ys_arr, colors):
                ax.plot([xi, xi], [0, yi], color=c, linewidth=2.6,
                        solid_capstyle="round", zorder=2)
                ax.plot([xi], [yi], marker="o", markersize=13, color=c,
                        markeredgecolor=style.surface, markeredgewidth=1.5,
                        zorder=3)
            if not _is_numeric(xs):
                ax.set_xticks(positions)
                ax.set_xticklabels(list(xs))
            if values:
                for xi, yi in zip(positions, ys_arr):
                    ax.annotate(
                        _fmt(yi), (xi, yi), xytext=(0, 12),
                        textcoords="offset points", ha="center", va="bottom",
                        fontsize=11, fontweight=700, color=style.ink,
                    )
                ax.margins(y=0.18)
                self._strip_yaxis = True
        self._baseline = True
        self._series += 1
        return self

    def ridgeline(self, groups, labels=None, *, overlap=0.62):
        """Draw a ridgeline (joyplot) — overlapping density 'mountains'.

        The modern way to compare a distribution across many groups. ``groups``
        is a mapping ``{label: values}`` or a list of arrays (pass ``labels``
        for names). Groups are stacked top-to-bottom and overlap by ``overlap``.
        """
        items = _as_groups(groups, labels)
        style = self._style
        allv = np.concatenate([v[np.isfinite(v)] for _, v in items])
        xmin, xmax = np.percentile(allv, [0.5, 99.5])
        grid = np.linspace(xmin, xmax, 256)
        dens_list = [_kde_eval(v, grid) for _, v in items]
        gmax = max((d.max() for d in dens_list if d.size), default=1.0) or 1.0
        n = len(items)
        step = 1.0 - overlap

        ax = self._ensure_axes()
        with matplotlib.rc_context(style.rcparams()):
            for i, ((label, _vals), dens) in enumerate(zip(items, dens_list)):
                basey = (n - 1 - i) * step
                ytop = basey + dens / gmax
                color = style.color(i)
                z = i + 2
                ax.fill_between(grid, basey, ytop, color=color, alpha=0.85,
                                linewidth=0, zorder=z)
                ax.plot(grid, ytop, color=style.surface, linewidth=1.3, zorder=z)
                ax.plot([xmin, xmax], [basey, basey], color=style.baseline,
                        linewidth=0.8, zorder=z)
                ax.text(xmin, basey + 0.06, label, ha="left", va="bottom",
                        fontsize=10.5, fontweight=600, color=style.secondary,
                        zorder=z + 1)
            ax.set_xlim(xmin, xmax)
            ax.set_ylim(-0.05, (n - 1) * step + 1.18)
        self._strip_yaxis = True  # hide y ticks + grid at finalize
        return self

    def raincloud(self, data, *, group_labels=None, width=0.4, points=700,
                  seed=0):
        """Draw a raincloud plot — half-violin + jittered points + slim box.

        The modern replacement for a box plot: the distribution shape (cloud),
        every raw observation (rain), and the summary statistics, all at once.
        ``data`` is a list of arrays; ``group_labels`` names each group.
        """
        items = _as_groups(data, group_labels)
        style = self._style
        rng = np.random.default_rng(seed)
        ax = self._ensure_axes()
        with matplotlib.rc_context(style.rcparams()):
            for i, (_label, vals) in enumerate(items):
                vals = np.asarray(vals, dtype=float)
                vals = vals[np.isfinite(vals)]
                if vals.size == 0:
                    continue
                color = style.color(i)
                grid = np.linspace(vals.min(), vals.max(), 200)
                dens = _kde_eval(vals, grid)
                if dens.max() > 0:
                    dens = dens / dens.max() * width
                # Half-violin (the cloud), on the right of the group position.
                ax.fill_betweenx(grid, i + 0.06, i + 0.06 + dens, color=color,
                                 alpha=0.55, linewidth=0, zorder=2)
                ax.plot(i + 0.06 + dens, grid, color=color, linewidth=1.3,
                        zorder=2)
                # Jittered raw points (the rain), on the left.
                sample = vals if vals.size <= points else rng.choice(vals, points,
                                                                     replace=False)
                jitter = i - 0.09 - rng.uniform(0.0, width * 0.7, sample.size)
                ax.scatter(jitter, sample, s=7, color=color, alpha=0.35,
                           edgecolors="none", zorder=1)
                # Slim box (the summary) at the group position.
                q1, med, q3 = np.percentile(vals, [25, 50, 75])
                iqr = q3 - q1
                lo = max(vals.min(), q1 - 1.5 * iqr)
                hi = min(vals.max(), q3 + 1.5 * iqr)
                ax.add_patch(_Rectangle((i - 0.03, q1), 0.06, iqr,
                                        facecolor=style.surface,
                                        edgecolor=style.ink, linewidth=1.4,
                                        zorder=3))
                ax.plot([i, i], [lo, q1], color=style.ink, linewidth=1.2, zorder=3)
                ax.plot([i, i], [q3, hi], color=style.ink, linewidth=1.2, zorder=3)
                ax.plot([i - 0.03, i + 0.03], [med, med], color=style.ink,
                        linewidth=2.0, zorder=4)
            ax.set_xticks(range(len(items)))
            ax.set_xticklabels([label for label, _ in items])
            ax.set_xlim(-0.5, len(items) - 0.5 + width)
        self._series += len(items)
        return self

    def _xy(self, x, y):
        """Normalize (x, y) inputs into two arrays."""
        if x is not None and y is not None:
            return _as_axis(self._resolve(x)), np.asarray(self._resolve(y))
        single = x if x is not None else y
        ys = np.asarray(self._resolve(single))
        return np.arange(len(ys)), ys

    # -- text / framing ---------------------------------------------------

    def title(self, text: str):
        """Set the headline (rendered top-left in the editorial frame)."""
        self._headline = text
        return self

    def subtitle(self, text: str):
        """Set the deck/subtitle shown under the headline."""
        self._subtitle = text
        return self

    def source(self, text: str):
        """Set the source/footnote shown bottom-left."""
        self._source = text
        return self

    def xlabel(self, text: str, **kwargs):
        """Set the x-axis label."""
        return self._draw("set_xlabel", text, **kwargs)

    def ylabel(self, text: str, **kwargs):
        """Set the y-axis label."""
        return self._draw("set_ylabel", text, **kwargs)

    def labels(self, *, title=None, subtitle=None, x=None, y=None, source=None):
        """Set several text elements at once."""
        if title is not None:
            self.title(title)
        if subtitle is not None:
            self.subtitle(subtitle)
        if x is not None:
            self.xlabel(x)
        if y is not None:
            self.ylabel(y)
        if source is not None:
            self.source(source)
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
        """Show the legend."""
        kwargs.setdefault("loc", "best")
        return self._draw("legend", **kwargs)

    def theme(self, name: str):
        """Switch the theme (prefer setting it at construction)."""
        themes.resolve(name)
        self._theme = name
        if self._fig is not None:
            style = self._style
            self._fig.set_facecolor(style.surface)
            self._ax.set_facecolor(style.surface)
        return self

    # -- finalize + terminal ops ------------------------------------------

    def _use_end_labels(self) -> bool:
        """Direct-label line/area series (instead of a legend) when they're
        the only labelled marks and there are few enough to place cleanly."""
        return bool(self._line_labels) and not self._nonline_labeled \
            and len(self._line_labels) <= 4

    def _apply_frame(self):
        """Draw the editorial headline/subtitle/source and lay out margins."""
        fig, ax, style = self._fig, self._ax, self._style
        has_head = bool(self._headline)
        has_sub = bool(self._subtitle)
        has_src = bool(self._source)
        has_xlabel = bool(ax.get_xlabel())

        top = 0.775 if has_sub else (0.85 if has_head else 0.93)
        bottom = 0.11
        if has_xlabel:
            bottom += 0.055
        if has_src:
            bottom += 0.05
        # Reserve space on the right for direct end-of-line labels.
        right = 0.855 if self._use_end_labels() else 0.965
        fig.subplots_adjust(left=0.115, right=right, top=top, bottom=bottom)

        tx = 0.055
        # A quiet signature: a short accent rule above the headline.
        if has_head:
            fig.add_artist(_Line2D(
                [tx, tx + 0.032], [0.965, 0.965],
                transform=fig.transFigure, color=style.accent,
                linewidth=3.2, solid_capstyle="round",
            ))
            fig.text(
                tx, 0.93, self._headline, ha="left", va="top",
                fontsize=18, fontweight=600, color=style.ink,
            )
        if has_sub:
            fig.text(
                tx, 0.855, self._subtitle, ha="left", va="top",
                fontsize=11.5, color=style.secondary,
            )
        if has_src:
            fig.text(
                tx, 0.028, self._source, ha="left", va="bottom",
                fontsize=8.5, color=style.muted,
            )

    def _draw_end_labels(self):
        """Place a coloured label at the end of each line/area series."""
        ax = self._ax
        for text, color, xend, yend in self._line_labels:
            ax.annotate(
                text, xy=(xend, yend), xytext=(8, 0),
                textcoords="offset points", va="center", ha="left",
                fontsize=11, fontweight=600, color=color,
                annotation_clip=False,
            )

    def _finalize(self):
        """Draw the frame + geometry-dependent styling.

        Font resolution is deferred to draw time, so callers MUST invoke this
        (and any subsequent draw/save) inside ``rc_context(style.rcparams())``
        or the theme's fonts won't be active when text is rendered.
        """
        if self._finalized:
            return
        ax, style = self._ax, self._style
        if self._strip_yaxis:
            # Every bar is labelled — the y-axis and grid are redundant ink.
            ax.yaxis.set_visible(False)
            ax.grid(False)
        else:
            _tidy_yaxis(ax)
        if self._baseline:
            ax.axhline(0, color=style.baseline, linewidth=1.3, zorder=0.6)
        if self._use_end_labels():
            self._draw_end_labels()
        elif self._has_labeled_series and ax.get_legend() is None:
            self.legend()
        self._apply_frame()
        # Realize positions/limits before geometry-dependent styling.
        self._fig.canvas.draw()
        if self._round_bars:
            _round_bar_tops(ax)
        self._finalized = True

    def render(self):
        """Return the underlying ``(fig, ax)`` (finalizing the frame first)."""
        self._ensure_axes()
        with matplotlib.rc_context(self._style.rcparams()):
            self._finalize()
        return self._fig, self._ax

    def save(self, path: str, **kwargs):
        """Save the figure to ``path`` and return self for chaining."""
        self._ensure_axes()
        with matplotlib.rc_context(self._style.rcparams()):
            self._finalize()
            self._fig.savefig(path, **kwargs)
        return self

    def show(self):
        """Display the figure (in interactive/notebook contexts)."""
        import matplotlib.pyplot as plt

        self._ensure_axes()
        with matplotlib.rc_context(self._style.rcparams()):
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
        return f"<quickploteasy.Plot theme={self._theme!r} {drawn}>"


# -- module-level helpers -------------------------------------------------


def _as_axis(values):
    """Keep string categories as-is (matplotlib handles them), else ndarray."""
    if _HAS_PANDAS and isinstance(values, pd.Series):
        values = values.tolist()
    if isinstance(values, (list, tuple)) and values and isinstance(values[0], str):
        return list(values)
    arr = np.asarray(values)
    if arr.dtype.kind in "US":
        return list(arr)
    return arr


def _is_numeric(seq) -> bool:
    """True if a sequence is numeric (not string categories)."""
    if _HAS_PANDAS and isinstance(seq, pd.Series):
        return seq.dtype.kind in "ifu"
    arr = np.asarray(seq)
    return arr.dtype.kind in "ifu"


def _as_groups(data, labels=None):
    """Normalize grouped data into an ordered list of (label, values)."""
    if _is_dataframe(data):
        return [(str(c), np.asarray(data[c], dtype=float)) for c in data.columns]
    if isinstance(data, dict):
        return [(str(k), np.asarray(v, dtype=float)) for k, v in data.items()]
    seq = list(data)
    labs = labels if labels is not None else [f"group {i + 1}" for i in range(len(seq))]
    return [(str(lbl), np.asarray(v, dtype=float)) for lbl, v in zip(labs, seq)]


def _kde_eval(values: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """Evaluate a Gaussian KDE (Scott's rule) on a fixed grid, no scipy."""
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.zeros_like(grid)
    std = values.std(ddof=1)
    bw = std * values.size ** (-1 / 5) if std > 0 else 1.0
    u = (grid[:, None] - values[None, :]) / bw
    return np.exp(-0.5 * u**2).sum(axis=1) / (values.size * bw * np.sqrt(2 * np.pi))


def _resolve_highlight(highlight, ys: np.ndarray) -> int:
    """Turn a highlight spec (index, ``"max"``, ``"min"``) into a bar index."""
    if isinstance(highlight, str):
        key = highlight.lower()
        if key == "max":
            return int(np.argmax(ys))
        if key == "min":
            return int(np.argmin(ys))
        raise ValueError("highlight must be an int index, 'max', or 'min'")
    return int(highlight)


def _tidy_yaxis(ax, max_ticks: int = 5):
    """Fewer, cleanly-formatted y ticks — the senior-analyst declutter move."""
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    ax.yaxis.set_major_locator(MaxNLocator(nbins=max_ticks, prune=None))

    def _fmt_tick(v, _pos):
        if v == int(v):
            return f"{int(v):,}"
        return f"{v:,.2f}".rstrip("0").rstrip(".")

    ax.yaxis.set_major_formatter(FuncFormatter(_fmt_tick))


def _gaussian_kde(values: np.ndarray, n: int = 200):
    """A tiny Gaussian KDE (Scott's rule) so we don't pull in scipy."""
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        return np.array([]), np.array([])
    std = values.std(ddof=1)
    bw = std * values.size ** (-1 / 5) if std > 0 else 1.0
    grid = np.linspace(values.min(), values.max(), n)
    u = (grid[:, None] - values[None, :]) / bw
    dens = np.exp(-0.5 * u**2).sum(axis=1) / (values.size * bw * np.sqrt(2 * np.pi))
    return grid, dens


def _gradient_area(ax, x, y, color, alpha=0.30):
    """Fill the area under a line with a vertical gradient fading to nothing."""
    from matplotlib.patches import Polygon

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    ybase = min(ylim[0], float(y.min()))

    rgb = mcolors.to_rgb(color)
    grad = np.zeros((256, 1, 4))
    grad[:, :, :3] = rgb
    grad[:, :, 3] = np.linspace(alpha, 0.0, 256).reshape(256, 1)

    im = ax.imshow(
        grad, aspect="auto", origin="upper",
        extent=[x.min(), x.max(), ybase, float(y.max())], zorder=1.0,
    )
    verts = np.vstack([np.column_stack([x, y]),
                       [x.max(), ybase], [x.min(), ybase]])
    clip = Polygon(verts, closed=True, transform=ax.transData)
    im.set_clip_path(clip)
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)


def _round_bar_tops(ax, frac=0.2, max_px=26):
    """Round the *tops* of vertical bars with a consistent pixel radius.

    Corners are rounded by a fraction of each bar's width (capped), and the
    bottom is clipped at the baseline so bars still sit flat on it — the
    modern "rounded top" look rather than a full stadium.
    """
    from matplotlib.patches import FancyBboxPatch, Rectangle

    bbox = ax.get_window_extent()
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    if x1 == x0 or y1 == y0 or bbox.width == 0:
        return
    x_per_px = (x1 - x0) / bbox.width
    y_per_px = (y1 - y0) / bbox.height

    # Clip everything below the baseline (y=0) so rounded bottoms are hidden.
    clip = Rectangle((x0, 0), x1 - x0, max(y1, 0), transform=ax.transData)

    for patch in list(ax.patches):
        if type(patch) is not Rectangle:
            continue
        w, h = patch.get_width(), patch.get_height()
        if h <= 0 or w <= 0:
            continue
        x, y = patch.get_xy()
        fc = patch.get_facecolor()
        z = patch.get_zorder()
        w_px = w / x_per_px
        h_px = abs(h) / y_per_px
        r_px = min(frac * w_px, 0.5 * h_px, max_px)
        rx = r_px * x_per_px
        ry = r_px * y_per_px
        patch.remove()
        # Extend below the baseline by ry; the clip hides that rounded part.
        fancy = FancyBboxPatch(
            (x, y - ry), w, h + ry,
            boxstyle=f"round,pad=0,rounding_size={rx}",
            mutation_aspect=y_per_px / x_per_px,
            facecolor=fc, edgecolor="none", linewidth=0, zorder=z,
        )
        fancy.set_clip_path(clip)
        ax.add_patch(fancy)


def plot(data: Any = None, *, theme: str | None = None) -> Plot:
    """Entry point: start a new fluent :class:`Plot`.

    ``data`` may be an array-like, a mapping, or a pandas DataFrame. When a
    DataFrame or dict is given, chart methods can reference columns by name.
    """
    return Plot(data, theme=theme)
