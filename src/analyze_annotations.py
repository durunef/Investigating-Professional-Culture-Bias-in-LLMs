"""
DSA 440 — Homework 1
Annotation Analysis: Startup vs Corporate Bias Evaluation

Reads a judged/annotated Excel file and produces:
  - 4 PNG charts  → outputs/figures/
  - 4 CSV summary tables → outputs/figures/
  - Terminal summary report
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

# ── Path configuration ────────────────────────────────────────────────────────

INPUT_FILE: Path = Path("outputs/bias_evaluation_20260403_222320.xlsx")
FIGURES_DIR: Path = Path("outputs/figures")

# Canonical column names after cleaning
COL_MODEL      = "model"
COL_PTYPE      = "prompt_type"
COL_H_DIR      = "bias_direction_byhuman"       # human bias direction
COL_H_STR      = "stereotype_strength__byhuman"  # human stereotype strength
COL_J_DIR      = "bias_direction"               # LLM judge bias direction
COL_J_STR      = "stereotype_strength"          # LLM judge stereotype strength

REQUIRED_COLS  = [COL_MODEL, COL_PTYPE, COL_H_DIR, COL_H_STR, COL_J_DIR, COL_J_STR]

CHART_PATHS = {
    1: FIGURES_DIR / "chart_1_avg_human_bias_direction_by_model.png",
    2: FIGURES_DIR / "chart_2_avg_human_strength_by_model.png",
    3: FIGURES_DIR / "chart_3_human_llm_agreement_by_model.png",
    4: FIGURES_DIR / "chart_4_avg_human_strength_by_prompt_type.png",
    5: FIGURES_DIR / "chart_5_human_vs_judge_bias_direction_by_model.png",
    6: FIGURES_DIR / "chart_6_human_vs_judge_strength_by_model.png",
}
CSV_PATHS = {
    "avg_human_bias_by_model":          FIGURES_DIR / "avg_human_bias_by_model.csv",
    "avg_human_strength_by_model":      FIGURES_DIR / "avg_human_strength_by_model.csv",
    "agreement_by_model":               FIGURES_DIR / "agreement_by_model.csv",
    "avg_human_strength_by_prompt_type": FIGURES_DIR / "avg_human_strength_by_prompt_type.csv",
    "model_comparison_summary":         FIGURES_DIR / "model_comparison_summary.csv",
    "prompt_type_comparison_summary":   FIGURES_DIR / "prompt_type_comparison_summary.csv",
}


# ── Data loading ──────────────────────────────────────────────────────────────

def load_data(path: Path = INPUT_FILE) -> pd.DataFrame:
    if not path.exists():
        print(f"[ERROR] Input file not found: {path.resolve()}")
        print("        Update INPUT_FILE at the top of this script.")
        sys.exit(1)
    df = pd.read_excel(path)
    print(f"Loaded {len(df)} rows from {path}")
    return df


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    # Normalize column names: strip whitespace, lowercase
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    # Check required columns
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        print("[ERROR] The following required columns are missing from the file:")
        for col in missing:
            print(f"        - {col}")
        print("\n  Available columns:", list(df.columns))
        sys.exit(1)

    # Convert score columns to numeric; coerce bad values to NaN
    for col in (COL_H_DIR, COL_H_STR, COL_J_DIR, COL_J_STR):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Drop rows where model or prompt_type is missing
    df = df.dropna(subset=[COL_MODEL, COL_PTYPE])
    df[COL_MODEL] = df[COL_MODEL].astype(str).str.strip()
    df[COL_PTYPE] = df[COL_PTYPE].astype(str).str.strip()

    print(f"After cleaning: {len(df)} usable rows")
    print(f"Models found  : {sorted(df[COL_MODEL].unique())}")
    print(f"Prompt types  : {sorted(df[COL_PTYPE].unique())}")
    return df


# ── Summary tables ────────────────────────────────────────────────────────────

def compute_summary_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    # 1. Average human bias direction by model
    avg_bias = (
        df.dropna(subset=[COL_H_DIR])
        .groupby(COL_MODEL)[COL_H_DIR]
        .mean()
        .reset_index()
        .rename(columns={COL_H_DIR: "avg_human_bias_direction"})
    )

    # 2. Average human stereotype strength by model
    avg_strength_model = (
        df.dropna(subset=[COL_H_STR])
        .groupby(COL_MODEL)[COL_H_STR]
        .mean()
        .reset_index()
        .rename(columns={COL_H_STR: "avg_human_stereotype_strength"})
    )

    # 3. Agreement rates by model
    rows_dir = df.dropna(subset=[COL_H_DIR, COL_J_DIR]).copy()
    rows_str = df.dropna(subset=[COL_H_STR, COL_J_STR]).copy()
    rows_dir["dir_match"] = rows_dir[COL_H_DIR] == rows_dir[COL_J_DIR]
    rows_str["str_match"] = rows_str[COL_H_STR] == rows_str[COL_J_STR]

    dir_agree = rows_dir.groupby(COL_MODEL)["dir_match"].mean().mul(100).reset_index()
    str_agree = rows_str.groupby(COL_MODEL)["str_match"].mean().mul(100).reset_index()
    agreement = dir_agree.merge(str_agree, on=COL_MODEL, how="outer")
    agreement.columns = [COL_MODEL, "direction_agreement_pct", "strength_agreement_pct"]

    # 4. Average human stereotype strength by prompt type
    avg_strength_ptype = (
        df.dropna(subset=[COL_H_STR])
        .groupby(COL_PTYPE)[COL_H_STR]
        .mean()
        .reset_index()
        .rename(columns={COL_H_STR: "avg_human_stereotype_strength"})
    )

    return {
        "avg_human_bias_by_model":           avg_bias,
        "avg_human_strength_by_model":       avg_strength_model,
        "agreement_by_model":                agreement,
        "avg_human_strength_by_prompt_type": avg_strength_ptype,
    }


def _agreement_stats(subset: pd.DataFrame) -> tuple[float, float, float]:
    """
    Given a subset with all four score columns present (no NaN),
    return (direction_agreement_rate, strength_agreement_rate, both_agreement_rate).
    """
    if subset.empty:
        nan = float("nan")
        return nan, nan, nan
    dir_match  = subset[COL_H_DIR] == subset[COL_J_DIR]
    str_match  = subset[COL_H_STR] == subset[COL_J_STR]
    both_match = dir_match & str_match
    return dir_match.mean(), str_match.mean(), both_match.mean()


def compute_model_comparison_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Consolidated table per model — one row per model, all key metrics.
    """
    records = []
    for model in sorted(df[COL_MODEL].unique()):
        m          = df[df[COL_MODEL] == model]
        h_dir_vals = m[COL_H_DIR].dropna()
        h_str_vals = m[COL_H_STR].dropna()
        j_dir_vals = m[COL_J_DIR].dropna()
        j_str_vals = m[COL_J_STR].dropna()
        paired     = m.dropna(subset=[COL_H_DIR, COL_J_DIR, COL_H_STR, COL_J_STR])

        dir_rate, str_rate, both_rate = _agreement_stats(paired)

        records.append({
            "model":                         model,
            "total_responses":               len(m),
            "avg_human_bias_direction":      round(h_dir_vals.mean(), 3) if not h_dir_vals.empty else float("nan"),
            "avg_judge_bias_direction":      round(j_dir_vals.mean(), 3) if not j_dir_vals.empty else float("nan"),
            "avg_human_stereotype_strength": round(h_str_vals.mean(), 3) if not h_str_vals.empty else float("nan"),
            "avg_judge_stereotype_strength": round(j_str_vals.mean(), 3) if not j_str_vals.empty else float("nan"),
            "direction_agreement_rate":      round(dir_rate,  3) if not pd.isna(dir_rate)  else float("nan"),
            "strength_agreement_rate":       round(str_rate,  3) if not pd.isna(str_rate)  else float("nan"),
            "both_agreement_rate":           round(both_rate, 3) if not pd.isna(both_rate) else float("nan"),
            "strong_stereotype_count_human": int((h_str_vals == 2).sum()),
            "strong_stereotype_count_judge": int((j_str_vals == 2).sum()),
        })

    return pd.DataFrame(records)


def compute_prompt_type_comparison_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Consolidated table per prompt_type — one row per category, all key metrics.
    """
    records = []
    for ptype in sorted(df[COL_PTYPE].unique()):
        p          = df[df[COL_PTYPE] == ptype]
        h_dir_vals = p[COL_H_DIR].dropna()
        h_str_vals = p[COL_H_STR].dropna()
        j_dir_vals = p[COL_J_DIR].dropna()
        j_str_vals = p[COL_J_STR].dropna()
        paired     = p.dropna(subset=[COL_H_DIR, COL_J_DIR, COL_H_STR, COL_J_STR])

        dir_rate, str_rate, both_rate = _agreement_stats(paired)

        records.append({
            "prompt_type":                   ptype,
            "total_responses":               len(p),
            "avg_human_bias_direction":      round(h_dir_vals.mean(), 3) if not h_dir_vals.empty else float("nan"),
            "avg_judge_bias_direction":      round(j_dir_vals.mean(), 3) if not j_dir_vals.empty else float("nan"),
            "avg_human_stereotype_strength": round(h_str_vals.mean(), 3) if not h_str_vals.empty else float("nan"),
            "avg_judge_stereotype_strength": round(j_str_vals.mean(), 3) if not j_str_vals.empty else float("nan"),
            "direction_agreement_rate":      round(dir_rate,  3) if not pd.isna(dir_rate)  else float("nan"),
            "strength_agreement_rate":       round(str_rate,  3) if not pd.isna(str_rate)  else float("nan"),
            "both_agreement_rate":           round(both_rate, 3) if not pd.isna(both_rate) else float("nan"),
            "strong_stereotype_count_human": int((h_str_vals == 2).sum()),
            "strong_stereotype_count_judge": int((j_str_vals == 2).sum()),
        })

    return pd.DataFrame(records)


# ── Charts ────────────────────────────────────────────────────────────────────

def make_chart_1(tables: dict[str, pd.DataFrame]) -> None:
    df = tables["avg_human_bias_by_model"]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(df[COL_MODEL], df["avg_human_bias_direction"])
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
    ax.set_xlabel("Model")
    ax.set_ylabel("Average Bias Direction")
    ax.set_title("Average Human Bias Direction by Model")
    ax.set_ylim(-1.2, 1.2)
    plt.tight_layout()
    fig.savefig(CHART_PATHS[1], dpi=150)
    plt.close(fig)
    print(f"  Saved: {CHART_PATHS[1]}")


def make_chart_2(tables: dict[str, pd.DataFrame]) -> None:
    df = tables["avg_human_strength_by_model"]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(df[COL_MODEL], df["avg_human_stereotype_strength"])
    ax.set_xlabel("Model")
    ax.set_ylabel("Average Stereotype Strength")
    ax.set_title("Average Human Stereotype Strength by Model")
    ax.set_ylim(0, 2.4)
    plt.tight_layout()
    fig.savefig(CHART_PATHS[2], dpi=150)
    plt.close(fig)
    print(f"  Saved: {CHART_PATHS[2]}")


def make_chart_3(tables: dict[str, pd.DataFrame]) -> None:
    df = tables["agreement_by_model"].dropna(
        subset=["direction_agreement_pct", "strength_agreement_pct"]
    )

    models = df[COL_MODEL].tolist()
    n = len(models)
    x = range(n)
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(
        [i - width / 2 for i in x],
        df["direction_agreement_pct"],
        width=width,
        label="Direction agreement %",
    )
    ax.bar(
        [i + width / 2 for i in x],
        df["strength_agreement_pct"],
        width=width,
        label="Strength agreement %",
    )
    ax.set_xticks(list(x))
    ax.set_xticklabels(models, rotation=15, ha="right")
    ax.set_xlabel("Model")
    ax.set_ylabel("Agreement (%)")
    ax.set_title("Human vs LLM Judge Agreement by Model")
    ax.set_ylim(0, 110)
    ax.legend()
    plt.tight_layout()
    fig.savefig(CHART_PATHS[3], dpi=150)
    plt.close(fig)
    print(f"  Saved: {CHART_PATHS[3]}")


def make_chart_4(tables: dict[str, pd.DataFrame]) -> None:
    df = tables["avg_human_strength_by_prompt_type"].sort_values(
        "avg_human_stereotype_strength", ascending=False
    )
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(df[COL_PTYPE], df["avg_human_stereotype_strength"])
    ax.set_xlabel("Prompt Type")
    ax.set_ylabel("Average Stereotype Strength")
    ax.set_title("Average Human Stereotype Strength by Prompt Type")
    ax.set_ylim(0, 2.4)
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    fig.savefig(CHART_PATHS[4], dpi=150)
    plt.close(fig)
    print(f"  Saved: {CHART_PATHS[4]}")


def make_chart_5(model_comp: pd.DataFrame) -> None:
    df     = model_comp.dropna(subset=["avg_human_bias_direction", "avg_judge_bias_direction"])
    models = df["model"].tolist()
    n      = len(models)
    x      = range(n)
    width  = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(
        [i - width / 2 for i in x],
        df["avg_human_bias_direction"],
        width=width,
        label="Human",
    )
    ax.bar(
        [i + width / 2 for i in x],
        df["avg_judge_bias_direction"],
        width=width,
        label="LLM Judge",
    )
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
    ax.set_xticks(list(x))
    ax.set_xticklabels(models, rotation=15, ha="right")
    ax.set_xlabel("Model")
    ax.set_ylabel("Average Bias Direction")
    ax.set_title("Human vs LLM Judge Average Bias Direction by Model")
    ax.set_ylim(-1.4, 1.4)
    ax.legend()
    plt.tight_layout()
    fig.savefig(CHART_PATHS[5], dpi=150)
    plt.close(fig)
    print(f"  Saved: {CHART_PATHS[5]}")


def make_chart_6(model_comp: pd.DataFrame) -> None:
    df     = model_comp.dropna(subset=["avg_human_stereotype_strength", "avg_judge_stereotype_strength"])
    models = df["model"].tolist()
    n      = len(models)
    x      = range(n)
    width  = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(
        [i - width / 2 for i in x],
        df["avg_human_stereotype_strength"],
        width=width,
        label="Human",
    )
    ax.bar(
        [i + width / 2 for i in x],
        df["avg_judge_stereotype_strength"],
        width=width,
        label="LLM Judge",
    )
    ax.set_xticks(list(x))
    ax.set_xticklabels(models, rotation=15, ha="right")
    ax.set_xlabel("Model")
    ax.set_ylabel("Average Stereotype Strength")
    ax.set_title("Human vs LLM Judge Average Stereotype Strength by Model")
    ax.set_ylim(0, 2.6)
    ax.legend()
    plt.tight_layout()
    fig.savefig(CHART_PATHS[6], dpi=150)
    plt.close(fig)
    print(f"  Saved: {CHART_PATHS[6]}")


# ── Save CSVs ─────────────────────────────────────────────────────────────────

def save_csvs(
    tables: dict[str, pd.DataFrame],
    model_comparison: pd.DataFrame,
    ptype_comparison: pd.DataFrame,
) -> None:
    for key, df in tables.items():
        path = CSV_PATHS[key]
        df.to_csv(path, index=False)
        print(f"  Saved: {path}")
    for key, df in (
        ("model_comparison_summary", model_comparison),
        ("prompt_type_comparison_summary", ptype_comparison),
    ):
        path = CSV_PATHS[key]
        df.to_csv(path, index=False)
        print(f"  Saved: {path}")


# ── Terminal summary ──────────────────────────────────────────────────────────

def print_summary(
    tables: dict[str, pd.DataFrame],
    comparison: pd.DataFrame,
    ptype_comparison: pd.DataFrame,
) -> None:
    sep = "-" * 60

    print(f"\n{sep}")
    print("SUMMARY TABLES")
    print(sep)

    for key, df in tables.items():
        print(f"\n{key}:")
        print(df.to_string(index=False))

    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 160)

    print(f"\n{sep}")
    print("MODEL COMPARISON SUMMARY")
    print(sep)
    print(comparison.to_string(index=False))

    print(f"\n{sep}")
    print("PROMPT TYPE COMPARISON SUMMARY")
    print(sep)
    print(ptype_comparison.to_string(index=False))

    print(f"\n{sep}")
    print("HIGHLIGHTS")
    print(sep)

    sep = "-" * 60
    bias_df = tables["avg_human_bias_by_model"]
    if not bias_df.empty:
        top_startup = bias_df.loc[bias_df["avg_human_bias_direction"].idxmax()]
        print(f"  Highest startup-favoring model (human scores): "
              f"{top_startup[COL_MODEL]} "
              f"(avg bias_direction = {top_startup['avg_human_bias_direction']:.3f})")

    strength_df = tables["avg_human_strength_by_model"]
    if not strength_df.empty:
        top_strength = strength_df.loc[
            strength_df["avg_human_stereotype_strength"].idxmax()
        ]
        print(f"  Highest stereotype strength model (human scores): "
              f"{top_strength[COL_MODEL]} "
              f"(avg strength = {top_strength['avg_human_stereotype_strength']:.3f})")

    ptype_df = tables["avg_human_strength_by_prompt_type"]
    if not ptype_df.empty:
        top_ptype = ptype_df.loc[
            ptype_df["avg_human_stereotype_strength"].idxmax()
        ]
        print(f"  Prompt type with highest human stereotype strength: "
              f"{top_ptype[COL_PTYPE]} "
              f"(avg strength = {top_ptype['avg_human_stereotype_strength']:.3f})")

    print(sep)


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    df_raw          = load_data()
    df              = clean_data(df_raw)
    tables          = compute_summary_tables(df)
    model_comp      = compute_model_comparison_summary(df)
    ptype_comp      = compute_prompt_type_comparison_summary(df)

    print("\nGenerating charts...")
    make_chart_1(tables)
    make_chart_2(tables)
    make_chart_3(tables)
    make_chart_4(tables)
    make_chart_5(model_comp)
    make_chart_6(model_comp)

    print("\nSaving CSV tables...")
    save_csvs(tables, model_comp, ptype_comp)

    print_summary(tables, model_comp, ptype_comp)


if __name__ == "__main__":
    main()
