"""quickploteasy — full showcase.

A single, standalone script that exercises every chart form the library
supports and saves one PNG per chart next to this file.

    pip install quickploteasy
    python showcase.py

Only needs quickploteasy (which pulls in matplotlib + numpy). No data files —
everything is generated with a seeded RNG so the output is reproducible.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

import quickploteasy as qp

# Save every chart in the same directory as this script.
OUT = Path(__file__).resolve().parent
rng = np.random.default_rng(7)
SRC = "Source: synthetic demo data"


def histogram() -> str:
    """hist() — distribution with an optional smooth KDE overlay."""
    data = rng.normal(168, 9, 4000)
    (
        qp.plot()
        .hist(data, bins=40, kde=True)
        .labels(
            title="A clean distribution",
            subtitle="Histogram with a Gaussian KDE overlay",
            x="value",
            source=SRC,
        )
        .save(OUT / "01_histogram.png")
    )
    return "01_histogram.png"


def bar() -> str:
    """bar() — rounded bars, value labels, and a highlighted category."""
    regions = ["North", "South", "East", "West", "Central"]
    sales = [42, 55, 38, 71, 49]
    (
        qp.plot()
        .bar(regions, sales, highlight="max")
        .labels(
            title="The West region led the quarter",
            subtitle="Net sales by region ($M)",
            source=SRC,
        )
        .save(OUT / "02_bar.png")
    )
    return "02_bar.png"


def lollipop() -> str:
    """lollipop() — a lighter bar chart for rankings."""
    langs = ["Python", "Rust", "Go", "TypeScript", "Julia"]
    score = [88, 71, 64, 59, 33]
    (
        qp.plot()
        .lollipop(langs, score, highlight="max")
        .labels(
            title="Where the team wants to work",
            subtitle="Developer preference score",
            source=SRC,
        )
        .save(OUT / "03_lollipop.png")
    )
    return "03_lollipop.png"


def line_and_area() -> str:
    """area() — a line with a gradient fill and a direct end label."""
    years = np.arange(2010, 2027)
    revenue = np.cumsum(np.r_[40, rng.normal(4, 3, len(years) - 1)])
    (
        qp.plot(theme="dark")
        .area(years, revenue, label="revenue")
        .labels(
            title="Growth compounds over time",
            subtitle="Indexed revenue, gradient area",
            x="year",
            source=SRC,
        )
        .save(OUT / "04_area.png")
    )
    return "04_area.png"


def scatter() -> str:
    """scatter() — two labelled groups, auto-legended."""
    a = rng.normal([40, 18], [4, 1.6], (250, 2))
    b = rng.normal([50, 15], [4, 1.6], (250, 2))
    p = qp.plot(theme="dark")
    p.scatter(a[:, 0], a[:, 1], label="Group A", s=26, alpha=0.7)
    p.scatter(b[:, 0], b[:, 1], label="Group B", s=26, alpha=0.7)
    p.labels(
        title="Two clusters, clearly separated",
        subtitle="Measurement Y vs measurement X",
        x="measurement X",
        y="measurement Y",
        source=SRC,
    ).save(OUT / "05_scatter.png")
    return "05_scatter.png"


def box() -> str:
    """box() — filled box plot with readable group labels."""
    groups = [rng.normal(m, s, 400) for m, s in [(50, 8), (58, 10), (46, 6)]]
    (
        qp.plot()
        .box(groups, group_labels=["Control", "Variant A", "Variant B"])
        .labels(
            title="Variant A shifts the metric up",
            subtitle="Distribution of the target metric, by group",
            source=SRC,
        )
        .save(OUT / "06_box.png")
    )
    return "06_box.png"


def raincloud() -> str:
    """raincloud() — half-violin + jittered raw points + slim box."""
    groups = [rng.normal(m, s, 600) for m, s in [(190, 22), (205, 26)]]
    (
        qp.plot()
        .raincloud(groups, group_labels=["Before", "After"])
        .labels(
            title="The intervention widened the spread",
            subtitle="Every observation, its shape, and its quartiles",
            source=SRC,
        )
        .save(OUT / "07_raincloud.png")
    )
    return "07_raincloud.png"


def ridgeline() -> str:
    """ridgeline() — overlapping density 'mountains' across groups."""
    ridge = {
        f"{decade}s": rng.normal(200 - i * 12, 14, 500)
        for i, decade in enumerate(range(20, 80, 10))
    }
    (
        qp.plot(theme="dark")
        .ridgeline(ridge)
        .labels(
            title="The peak slides down the decades",
            subtitle="Distribution of a measurement, by age group",
            x="measurement",
            source=SRC,
        )
        .save(OUT / "08_ridgeline.png")
    )
    return "08_ridgeline.png"


def main() -> None:
    charts = [
        histogram,
        bar,
        lollipop,
        line_and_area,
        scatter,
        box,
        raincloud,
        ridgeline,
    ]
    print(f"quickploteasy showcase — writing {len(charts)} charts to {OUT}\n")
    for make in charts:
        name = make()
        print(f"  saved  {name:22}  ({make.__doc__.splitlines()[0]})")
    print("\nDone.")


if __name__ == "__main__":
    main()
