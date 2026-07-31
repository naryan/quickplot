"""quickploteasy — generic showcase for ANY dataset.

Point it at any CSV and it inspects the columns (numeric / categorical / date)
and builds whatever charts the data supports, saving one PNG per chart next to
the CSV. No column names are hardcoded.

    pip install quickploteasy pandas
    python showcase.py                 # uses the first .csv next to this script
    python showcase.py path/to/your.csv

Works on messy, real-world data: missing values are dropped per-chart, and any
chart the data can't support is skipped with a note.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

import quickploteasy as qp

HERE = Path(__file__).resolve().parent


# ---- load + inspect ------------------------------------------------------

def find_csv() -> Path:
    """Use the CSV given on the command line, else the first one nearby."""
    if len(sys.argv) > 1:
        p = Path(sys.argv[1]).expanduser().resolve()
        if not p.exists():
            raise SystemExit(f"No such file: {p}")
        return p
    here = sorted(HERE.glob("*.csv"))
    if not here:
        raise SystemExit(
            "No CSV found. Pass one:  python showcase.py your_data.csv"
        )
    return here[0]


def maybe_datetime(s: pd.Series) -> bool:
    """True if an object column is really dates (most values parse)."""
    if s.dtype == "object":
        parsed = pd.to_datetime(s, errors="coerce")
        return parsed.notna().mean() > 0.8
    return pd.api.types.is_datetime64_any_dtype(s)


def classify(df: pd.DataFrame):
    """Split columns into numeric, categorical, and datetime roles."""
    numeric, cats, dates = [], [], []
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_numeric_dtype(s) and s.nunique() > 12:
            numeric.append(c)
        elif maybe_datetime(s):
            dates.append(c)
        else:
            n = s.nunique(dropna=True)
            if 2 <= n <= 20:
                cats.append(c)
            elif pd.api.types.is_numeric_dtype(s):
                numeric.append(c)  # numeric with few uniques still plots
    # Prefer categoricals with the fewest groups first (cleaner charts).
    cats.sort(key=lambda c: df[c].nunique())
    return numeric, cats, dates


def groups_of(df, cat, value=None, limit=8):
    """{level: values} for a categorical, keeping the top `limit` levels."""
    levels = df[cat].value_counts().index[:limit].tolist()
    out = {}
    for lv in levels:
        sub = df[df[cat] == lv]
        col = value if value else df.select_dtypes("number").columns[0]
        vals = sub[col].dropna().values
        if len(vals) > 1:
            out[str(lv)] = vals
    return out


# ---- charts (each returns a filename or None if skipped) -----------------

def make_charts(df, numeric, cats, dates, out_dir, src):
    made = []

    def save(plot, fname):
        plot.save(out_dir / fname)
        made.append(fname)

    # 1) Histogram of the first numeric column
    if numeric:
        col = numeric[0]
        save(qp.plot().hist(df[col].dropna(), bins=30, kde=True)
             .labels(title=f"Distribution of {col}",
                     subtitle=f"Histogram of {col}, with density curve",
                     x=col, source=src), f"01_hist_{col}.png")

    # 2) Bar: mean of a numeric by a categorical (or counts), highlight max
    if cats:
        cat = cats[0]
        if numeric:
            agg = df.groupby(cat)[numeric[0]].mean().sort_values()
            sub = f"Mean {numeric[0]} by {cat}"
        else:
            agg = df[cat].value_counts().sort_values()
            sub = f"Count by {cat}"
        save(qp.plot().bar(list(map(str, agg.index)), list(agg.values),
                           highlight="max")
             .labels(title=f"{cat.title()} comparison", subtitle=sub,
                     source=src), f"02_bar_{cat}.png")

    # 3) Lollipop: counts by a categorical (second one if available)
    if cats:
        cat = cats[1] if len(cats) > 1 else cats[0]
        counts = df[cat].value_counts()
        save(qp.plot().lollipop(list(map(str, counts.index)),
                                list(counts.values), highlight="max")
             .labels(title=f"How records split by {cat}",
                     subtitle=f"Number of rows per {cat}", source=src),
             f"03_lollipop_{cat}.png")

    # 4) Area: a numeric over time, else over row order
    if numeric:
        col = numeric[0]
        if dates:
            s = (df[[dates[0], col]].dropna()
                 .assign(**{dates[0]: pd.to_datetime(df[dates[0]], errors="coerce")})
                 .dropna().set_index(dates[0])[col].resample("MS").mean())
            xs, ys, xlab = list(range(len(s))), list(s.values), "month"
        else:
            s = df[col].dropna().reset_index(drop=True)
            xs, ys, xlab = list(s.index), list(s.values), "row"
        if len(ys) > 1:
            save(qp.plot(theme="dark").area(xs, ys, label=col)
                 .labels(title=f"{col} over {xlab}s",
                         subtitle=f"Trend of {col}", x=xlab, source=src),
                 f"04_area_{col}.png")

    # 5) Scatter: first two numerics, split by a categorical if present
    if len(numeric) >= 2:
        x, y = numeric[0], numeric[1]
        p = qp.plot(theme="dark")
        if cats and df[cats[0]].nunique() <= 6:
            for lv in df[cats[0]].value_counts().index[:6]:
                s = df[df[cats[0]] == lv]
                p.scatter(s[x], s[y], label=str(lv), s=22, alpha=0.6)
        else:
            p.scatter(df[x], df[y], s=22, alpha=0.6)
        save(p.labels(title=f"{y} vs {x}", subtitle=f"{y} against {x}",
                      x=x, y=y, source=src), f"05_scatter_{x}_{y}.png")

    # 6) Box: a numeric across a categorical's groups
    if numeric and cats:
        g = groups_of(df, cats[0], numeric[0])
        if len(g) >= 2:
            save(qp.plot().box(list(g.values()), group_labels=list(g.keys()))
                 .labels(title=f"{numeric[0]} by {cats[0]}",
                         subtitle=f"Distribution of {numeric[0]}, by {cats[0]}",
                         source=src), f"06_box_{cats[0]}.png")

    # 7) Raincloud: a numeric for the two largest groups
    if numeric and cats:
        g = groups_of(df, cats[0], numeric[0], limit=2)
        if len(g) >= 2:
            save(qp.plot().raincloud(list(g.values()),
                                     group_labels=list(g.keys()))
                 .labels(title=f"{numeric[0]}: shape, points, quartiles",
                         subtitle=f"{numeric[0]} across the top {cats[0]} groups",
                         source=src), f"07_raincloud_{cats[0]}.png")

    # 8) Ridgeline: a numeric across every group of a categorical
    if numeric and cats:
        g = groups_of(df, cats[0], numeric[0], limit=8)
        if len(g) >= 2:
            save(qp.plot(theme="dark").ridgeline(g)
                 .labels(title=f"{numeric[0]} distribution by {cats[0]}",
                         subtitle=f"One ridge per {cats[0]}",
                         x=numeric[0], source=src), f"08_ridgeline_{cats[0]}.png")

    return made


def main() -> None:
    csv = find_csv()
    out_dir = csv.parent
    df = pd.read_csv(csv)
    numeric, cats, dates = classify(df)

    print(f"Loaded {csv.name}: {len(df):,} rows, {len(df.columns)} columns")
    print(f"  numeric:     {numeric or '—'}")
    print(f"  categorical: {cats or '—'}")
    print(f"  datetime:    {dates or '—'}\n")

    if not numeric and not cats:
        raise SystemExit("Need at least one numeric or categorical column to plot.")

    src = f"Source: {csv.name}, n = {len(df):,}"
    made = make_charts(df, numeric, cats, dates, out_dir, src)

    print(f"Saved {len(made)} charts to {out_dir}:")
    for f in made:
        print(f"  {f}")
    if not made:
        print("  (no chart matched this data — is it all high-cardinality text?)")


if __name__ == "__main__":
    main()
