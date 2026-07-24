"""Example gallery: exploring heart-disease risk data with quickploteasy.

Run with:

    uv run python examples/heart_disease.py path/to/heart_disease_risk_2026.csv

Generates a set of PNGs under ``examples/output/`` that illustrate the fluent
API on a realistic, mixed-type clinical dataset (numeric + categorical +
boolean columns, binary ``has_heart_disease`` target).
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # headless / reproducible

import pandas as pd

import quickploteasy as qp

OUT = Path(__file__).parent / "output"


def main(csv_path: str) -> None:
    OUT.mkdir(exist_ok=True)
    df = pd.read_csv(csv_path)
    pos = df[df.has_heart_disease == 1]
    neg = df[df.has_heart_disease == 0]

    src = f"Source: heart-disease risk cohort (synthetic), n = {len(df):,}"

    # 1) Max heart rate distribution across age decades — RIDGELINE.
    df_dec = df.assign(decade=(df.age // 10 * 10).astype(int))
    decades = sorted(d for d in df_dec.decade.unique() if 20 <= d <= 70)
    ridge = {
        f"{d}s": df_dec.loc[df_dec.decade == d, "max_heart_rate_achieved"].values
        for d in decades
    }
    (
        qp.plot(theme="dark")
        .ridgeline(ridge)
        .labels(
            title="Peak heart rate slides down the decades",
            subtitle="Distribution of max heart rate achieved (bpm), by age group",
            x="max heart rate (bpm)", source=src,
        )
        .save(OUT / "age_by_status.png")
    )

    # 2) Disease rate by chest-pain type — LOLLIPOP with a highlight.
    rate = df.groupby("chest_pain_type").has_heart_disease.mean().sort_values()
    (
        qp.plot()
        .lollipop(list(rate.index), list(rate.values * 100), highlight="max")
        .labels(
            title="Typical angina carries the highest risk",
            subtitle="Share of patients with heart disease, by chest-pain type (%)",
            source=src,
        )
        .save(OUT / "rate_by_chestpain.png")
    )

    # 3) Cholesterol spread by status — RAINCLOUD (cloud + rain + box).
    (
        qp.plot()
        .raincloud(
            [neg.cholesterol_total.values, pos.cholesterol_total.values],
            group_labels=["No disease", "Heart disease"],
        )
        .labels(
            title="Cholesterol runs higher with disease",
            subtitle="Total cholesterol (mg/dL): distribution, raw points, and quartiles",
            source=src,
        )
        .save(OUT / "cholesterol_box.png")
    )

    # 4) Max heart rate vs age, split by outcome (scatter, dark theme).
    (
        qp.plot(theme="dark")
        .scatter(neg.age, neg.max_heart_rate_achieved, label="No disease", alpha=0.45, s=12)
        .scatter(pos.age, pos.max_heart_rate_achieved, label="Heart disease", alpha=0.45, s=12)
        .labels(
            title="Peak heart rate falls with age",
            subtitle="Max heart rate achieved (bpm) vs age, by diagnosis",
            x="age", y="max heart rate (bpm)", source=src,
        )
        .save(OUT / "hr_vs_age.png")
    )

    # 5) Disease rate by age, as a gradient area trend.
    buckets = pd.cut(df.age, bins=range(20, 91, 5))
    by_age = df.groupby(buckets, observed=True).has_heart_disease.mean() * 100
    centers = [int(iv.left) + 2 for iv in by_age.index]
    (
        qp.plot(theme="dark")
        .area(centers, list(by_age.values), label="disease rate")
        .labels(
            title="Risk climbs steadily with age",
            subtitle="Share of patients with heart disease, by age (%)",
            x="age", source=src,
        )
        .save(OUT / "rate_by_age.png")
    )

    print(f"Wrote 5 plots to {OUT}/")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "scratch_data.csv"
    main(path)
