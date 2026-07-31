"""quickploteasy — full showcase, driven by a real data file.

Reads ``showcase_data.csv`` from the same folder as this script and produces
one PNG per chart form the library supports, saved next to this file.

    pip install quickploteasy pandas
    python showcase.py

The CSV is a small synthetic sales dataset with columns:
    date, region, product, customer_age, rating, units, revenue
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

import quickploteasy as qp

HERE = Path(__file__).resolve().parent
DATA = HERE / "showcase_data.csv"


def load() -> pd.DataFrame:
    if not DATA.exists():
        raise SystemExit(
            f"Data file not found: {DATA}\n"
            "Keep showcase_data.csv in the same folder as showcase.py."
        )
    df = pd.read_csv(DATA, parse_dates=["date"])
    return df


def histogram(df, src) -> str:
    """hist() — customer age distribution with a KDE overlay."""
    (
        qp.plot()
        .hist(df.customer_age, bins=32, kde=True)
        .labels(title="Who's buying", subtitle="Customer age distribution",
                x="age", source=src)
        .save(HERE / "01_histogram.png")
    )
    return "01_histogram.png"


def bar(df, src) -> str:
    """bar() — total revenue by region, with the leader highlighted."""
    rev = df.groupby("region").revenue.sum().sort_values() / 1000
    (
        qp.plot()
        .bar(list(rev.index), list(rev.values), highlight="max")
        .labels(title="The West region led on revenue",
                subtitle="Total revenue by region ($K)", source=src)
        .save(HERE / "02_bar.png")
    )
    return "02_bar.png"


def lollipop(df, src) -> str:
    """lollipop() — units sold by product line."""
    units = df.groupby("product").units.sum().sort_values(ascending=False)
    (
        qp.plot()
        .lollipop(list(units.index), list(units.values), highlight="max")
        .labels(title="Widgets move the most volume",
                subtitle="Total units sold, by product", source=src)
        .save(HERE / "03_lollipop.png")
    )
    return "03_lollipop.png"


def area(df, src) -> str:
    """area() — monthly revenue trend with a gradient fill."""
    monthly = (df.set_index("date").revenue.resample("MS").sum() / 1000)
    (
        qp.plot(theme="dark")
        .area(list(range(len(monthly))), list(monthly.values), label="revenue")
        .labels(title="Revenue trends up over two years",
                subtitle="Monthly revenue ($K)", x="month", source=src)
        .save(HERE / "04_area.png")
    )
    return "04_area.png"


def scatter(df, src) -> str:
    """scatter() — revenue vs units, split by two regions."""
    p = qp.plot(theme="dark")
    for region in ["West", "East"]:
        s = df[df.region == region]
        p.scatter(s.units, s.revenue, label=region, s=22, alpha=0.6)
    p.labels(title="Revenue scales with units sold",
             subtitle="Revenue vs units, by region",
             x="units", y="revenue ($)", source=src).save(HERE / "05_scatter.png")
    return "05_scatter.png"


def box(df, src) -> str:
    """box() — rating distribution across regions."""
    regions = ["North", "South", "East", "West", "Central"]
    groups = [df.loc[df.region == r, "rating"].values for r in regions]
    (
        qp.plot()
        .box(groups, group_labels=regions)
        .labels(title="West earns the best ratings",
                subtitle="Customer rating distribution, by region", source=src)
        .save(HERE / "06_box.png")
    )
    return "06_box.png"


def raincloud(df, src) -> str:
    """raincloud() — age distribution for the two largest regions."""
    top = df.region.value_counts().index[:2].tolist()
    groups = [df.loc[df.region == r, "customer_age"].values for r in top]
    (
        qp.plot()
        .raincloud(groups, group_labels=top)
        .labels(title="Age skews differently by region",
                subtitle="Customer age: shape, raw points, and quartiles",
                source=src)
        .save(HERE / "07_raincloud.png")
    )
    return "07_raincloud.png"


def ridgeline(df, src) -> str:
    """ridgeline() — age distribution across every region."""
    regions = ["West", "South", "Central", "North", "East"]
    ridge = {r: df.loc[df.region == r, "customer_age"].values for r in regions}
    (
        qp.plot(theme="dark")
        .ridgeline(ridge)
        .labels(title="Each region has its own age profile",
                subtitle="Customer age distribution, by region",
                x="age", source=src)
        .save(HERE / "08_ridgeline.png")
    )
    return "08_ridgeline.png"


def main() -> None:
    df = load()
    src = f"Source: {DATA.name}, n = {len(df):,}"
    charts = [histogram, bar, lollipop, area, scatter, box, raincloud, ridgeline]
    print(f"Read {len(df):,} rows from {DATA.name}")
    print(f"Writing {len(charts)} charts to {HERE}\n")
    for make in charts:
        name = make(df, src)
        print(f"  saved  {name:22}  ({make.__doc__.splitlines()[0]})")
    print("\nDone.")


if __name__ == "__main__":
    main()
