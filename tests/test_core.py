"""Tests for the quickploteasy fluent API.

These use matplotlib's non-interactive Agg backend so they run headless in CI.
"""

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest

import quickploteasy as qp


@pytest.fixture
def values():
    rng = np.random.default_rng(0)
    return rng.normal(size=200)


def test_plot_returns_builder(values):
    p = qp.plot(values)
    assert isinstance(p, qp.Plot)


def test_chaining_returns_self(values):
    p = qp.plot(values)
    assert p.hist() is p
    assert p.title("t") is p
    assert p.xlabel("x") is p
    assert p.ylabel("y") is p


def test_hist_draws_patches(values):
    p = qp.plot(values).hist(bins=10)
    # A 10-bin histogram produces 10 bar patches.
    assert len(p.ax.patches) == 10


def test_labels_helper_sets_all(values):
    p = qp.plot(values).hist().labels(title="T", subtitle="S", x="X", y="Y")
    fig, ax = p.render()
    assert ax.get_xlabel() == "X"
    assert ax.get_ylabel() == "Y"
    # Headline + subtitle are rendered as figure-level text.
    texts = [t.get_text() for t in fig.texts]
    assert "T" in texts and "S" in texts


def test_line_single_series_uses_index():
    p = qp.plot([3, 1, 4, 1, 5]).line()
    line = p.ax.get_lines()[0]
    xdata = line.get_xdata()
    assert list(xdata) == [0, 1, 2, 3, 4]


def test_scatter_xy():
    p = qp.plot().scatter([1, 2, 3], [4, 5, 6])
    assert len(p.ax.collections) == 1


def test_theme_switch_is_validated():
    with pytest.raises(ValueError):
        qp.plot([1, 2, 3]).theme("does-not-exist")


def test_available_themes():
    names = qp.themes()
    assert "light" in names
    assert "dark" in names


def test_missing_data_raises():
    with pytest.raises(ValueError):
        qp.plot().hist()


def test_save_writes_file(tmp_path, values):
    out = tmp_path / "hist.png"
    qp.plot(values).hist().title("x").save(str(out))
    assert out.exists()
    assert out.stat().st_size > 0


def test_dict_columns():
    data = {"a": [1, 2, 3, 4], "b": [10, 20, 30, 40]}
    p = qp.plot(data).scatter(x="a", y="b")
    assert len(p.ax.collections) == 1


def test_box_group_labels():
    p = qp.plot().box([[1, 2, 3, 4], [2, 4, 6, 8]], group_labels=["a", "b"])
    ticklabels = [t.get_text() for t in p.ax.get_xticklabels()]
    assert ticklabels == ["a", "b"]


def test_box_is_filled():
    # patch_artist=True by default -> boxes are fillable PathPatches.
    from matplotlib.patches import PathPatch

    p = qp.plot().box([[1, 2, 3, 4], [2, 4, 6, 8]])
    box_patches = [c for c in p.ax.get_children() if isinstance(c, PathPatch)]
    assert len(box_patches) >= 2


def test_bar_value_labels():
    p = qp.plot().bar(["a", "b", "c"], [10, 20, 30])
    texts = [t.get_text() for t in p.ax.texts]
    assert "10" in texts and "30" in texts


def test_bar_values_can_be_disabled():
    p = qp.plot().bar(["a", "b"], [1, 2], values=False)
    assert len(p.ax.texts) == 0


def test_hist_kde_adds_line(values):
    p = qp.plot(values).hist(bins=20, kde=True)
    assert len(p.ax.get_lines()) == 1


def test_series_get_distinct_colors(values):
    # Two overlaid hist series should take different palette slots.
    p = qp.plot().hist(values, label="a").hist(values + 1, label="b")
    face_colors = {tuple(patch.get_facecolor()) for patch in p.ax.patches}
    assert len(face_colors) >= 2


def test_bar_highlight_uses_two_colors():
    p = qp.plot().bar(["a", "b", "c"], [1, 2, 9], highlight="max")
    fig, ax = p.render()
    faces = {tuple(pt.get_facecolor()) for pt in ax.patches}
    # context gray for two bars + accent for the max = 2 distinct colors.
    assert len(faces) == 2


def test_lollipop_draws_stems_and_dots():
    p = qp.plot().lollipop(["a", "b", "c"], [3, 5, 8])
    fig, ax = p.render()
    # 3 stems + 3 dots = 6 Line2D artists (plus any baseline handled elsewhere).
    assert len(ax.get_lines()) >= 6
    labels = [t.get_text() for t in ax.texts]
    assert "8" in labels


def test_ridgeline_fills_per_group():
    rng = np.random.default_rng(0)
    groups = {f"g{i}": rng.normal(i, 1, 100) for i in range(3)}
    p = qp.plot().ridgeline(groups)
    fig, ax = p.render()
    # One fill (PolyCollection) per group.
    from matplotlib.collections import PolyCollection

    fills = [c for c in ax.collections if isinstance(c, PolyCollection)]
    assert len(fills) >= 3
    # Group names are drawn as labels.
    texts = [t.get_text() for t in ax.texts]
    assert "g0" in texts


def test_raincloud_has_points_and_boxes():
    rng = np.random.default_rng(0)
    p = qp.plot().raincloud(
        [rng.normal(0, 1, 500), rng.normal(1, 1, 500)],
        group_labels=["x", "y"],
    )
    fig, ax = p.render()
    from matplotlib.patches import Rectangle

    boxes = [pt for pt in ax.patches if type(pt) is Rectangle]
    assert len(boxes) == 2  # one IQR box per group
    ticklabels = [t.get_text() for t in ax.get_xticklabels()]
    assert ticklabels == ["x", "y"]


def test_legend_auto_added_on_save(tmp_path, values):
    out = tmp_path / "leg.png"
    p = qp.plot(values).hist(label="series-1").save(str(out))
    assert p.ax.get_legend() is not None
