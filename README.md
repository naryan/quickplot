# quickplot

A fluent, chainable wrapper around [matplotlib](https://matplotlib.org/) for
building better-looking plots and histograms with less boilerplate.

Instead of juggling `fig, ax = plt.subplots()`, styling calls, and label
setters, you describe a plot as a single readable chain:

```python
import quickplot as qp

(qp.plot(values)
   .hist(bins=30)
   .labels(title="Distribution", x="value", y="count")
   .theme("dark")
   .save("dist.png"))
```

## Install (development)

This project uses a `src/` layout and `pyproject.toml`. With
[uv](https://docs.astral.sh/uv/):

```bash
uv sync --extra dev      # create a venv and install deps + dev tools
uv run pytest            # run the test suite
uv run ruff check .      # lint
```

## API at a glance

Start a chain with `qp.plot(data)`. `data` can be an array-like, a `dict`, or a
pandas `DataFrame` (reference columns by name).

**Chart types**

| Method | Description |
| --- | --- |
| `.hist(data=None, bins="auto")` | Histogram |
| `.line(x=None, y=None)` | Line plot (single series uses its index as x) |
| `.scatter(x, y)` | Scatter plot |
| `.bar(x, y)` | Bar chart |
| `.box(data=None)` | Box plot |

**Styling**

`.title(text)`, `.xlabel(text)`, `.ylabel(text)`, `.labels(title=, x=, y=)`,
`.xlim(lo, hi)`, `.ylim(lo, hi)`, `.grid(bool)`, `.legend()`, `.theme(name)`,
`.tight()`

**Finishing**

`.save(path)`, `.show()`, `.render()` (returns the underlying `(fig, ax)` for
escape-hatch customization), `.close()`

### Themes

Built-in themes: `light` (default), `dark`, `minimal`. Themes are applied
locally per-figure via `rc_context`, so they never mutate your global
matplotlib state. List them with `qp.themes()`.

## Status

Early alpha (`0.1.0`). The fluent core is in place; more chart types, faceting,
and a pandas-first convenience layer are on the roadmap.
