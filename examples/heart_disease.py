"""Example gallery: exploring heart-disease risk data with quickplot.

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

import quickplot as qp

OUT = Path(__file__).parent / "output"


def main(csv_path: str) -> None:
    OUT.mkdir(exist_ok=True)
    df = pd.read_csv(csv_path)
    pos = df[df.has_heart_disease == 1]
    neg = df[df.has_heart_disease == 0]

    # 1) Age distribution, overlaid by disease status.
    (
        qp.plot()
        .hist(neg.age, bins=30, label="No disease", alpha=0.6)
        .hist(pos.age, bins=30, label="Heart disease", alpha=0.6)
        .labels(title="Age distribution by heart-disease status", x="age", y="patients")
        .save(OUT / "age_by_status.png")
    )

    # 2) Disease rate by chest-pain type (categorical -> risk).
    rate = df.groupby("chest_pain_type").has_heart_disease.mean().sort_values()
    (
        qp.plot()
        .bar(list(rate.index), list(rate.values * 100))
        .labels(
            title="Heart-disease rate by chest-pain type",
            x="chest pain type",
            y="% with disease",
        )
        .save(OUT / "rate_by_chestpain.png")
    )

    # 3) Cholesterol spread by status, with readable group labels.
    (
        qp.plot()
        .box(
            [neg.cholesterol_total.values, pos.cholesterol_total.values],
            group_labels=["No disease", "Heart disease"],
        )
        .labels(title="Total cholesterol by status", y="total cholesterol (mg/dL)")
        .save(OUT / "cholesterol_box.png")
    )

    # 4) Max heart rate vs age, split by outcome (scatter, dark theme).
    (
        qp.plot(theme="dark")
        .scatter(neg.age, neg.max_heart_rate_achieved, label="No disease", alpha=0.4, s=10)
        .scatter(pos.age, pos.max_heart_rate_achieved, label="Heart disease", alpha=0.4, s=10)
        .labels(
            title="Max heart rate achieved vs age",
            x="age",
            y="max heart rate (bpm)",
        )
        .save(OUT / "hr_vs_age.png")
    )

    # 5) Disease rate by smoker status.
    smoke = (
        df.groupby("smoker_status")
        .has_heart_disease.mean()
        .reindex(["Never", "Former", "Current"])
    )
    (
        qp.plot()
        .bar(list(smoke.index), list(smoke.values * 100))
        .labels(title="Heart-disease rate by smoking status", x="smoker", y="% with disease")
        .save(OUT / "rate_by_smoking.png")
    )

    print(f"Wrote 5 plots to {OUT}/")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "scratch_data.csv"
    main(path)
