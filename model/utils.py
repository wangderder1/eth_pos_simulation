"""Utility helpers for validation and post-run checks."""

import pandas as pd


def check_conservation(df: pd.DataFrame, tolerance: float = 1e-6) -> dict:
    df = (
        df.sort_values(["subset", "run", "timestep", "substep"])
        .groupby(["subset", "run", "timestep"], as_index=False, sort=False)
        .tail(1)
        .reset_index(drop=True)
    )
    results = {
        "cross_section_max_error": 0.0,
        "temporal_max_error": 0.0,
        "cumulative_max_error": 0.0,
    }

    grouped = df.sort_values(["subset", "run", "timestep", "substep"]).groupby(["subset", "run"], dropna=False)
    for _, group in grouped:
        g = group.copy()
        g["cross_sum"] = g["staked_supply"] + g["circulating_supply"] + g["transitional_supply"]
        results["cross_section_max_error"] = max(
            results["cross_section_max_error"], float((g["total_supply"] - g["cross_sum"]).abs().max())
        )

        g["prev_total"] = g["total_supply"].shift(1)
        g["expected_total"] = g["prev_total"] + g["epoch_issuance"] - g["epoch_burn"] - g["epoch_slashing"]
        temporal_err = (g.loc[g["prev_total"].notna(), "total_supply"] - g.loc[g["prev_total"].notna(), "expected_total"]).abs()
        results["temporal_max_error"] = max(results["temporal_max_error"], float(temporal_err.max()) if not temporal_err.empty else 0.0)

        g["prev_burned"] = g["cumulative_burned"].shift(1)
        g["expected_burned"] = g["prev_burned"] + g["epoch_burn"] + g["epoch_slashing"]
        cumulative_err = (
            g.loc[g["prev_burned"].notna(), "cumulative_burned"] - g.loc[g["prev_burned"].notna(), "expected_burned"]
        ).abs()
        results["cumulative_max_error"] = max(
            results["cumulative_max_error"], float(cumulative_err.max()) if not cumulative_err.empty else 0.0
        )

    results["cross_section_passed"] = results["cross_section_max_error"] < tolerance
    results["temporal_passed"] = results["temporal_max_error"] < tolerance
    results["cumulative_passed"] = results["cumulative_max_error"] < tolerance
    for col in ["total_supply", "staked_supply", "circulating_supply", "transitional_supply", "cumulative_burned"]:
        results[f"{col}_nonneg"] = bool((df[col] >= -tolerance).all())
    return results
