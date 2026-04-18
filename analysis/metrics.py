"""Metrics helpers for baseline and sweep outputs."""

from __future__ import annotations

import pandas as pd


def summarize_terminal_state(df: pd.DataFrame) -> pd.DataFrame:
    return df.sort_values(["subset", "run", "timestep", "substep"]).groupby(["subset", "run"], dropna=False).tail(1)


def aggregate_by_subset(df: pd.DataFrame) -> pd.DataFrame:
    final = summarize_terminal_state(df)
    cols = [
        "total_supply",
        "staked_supply",
        "circulating_supply",
        "staking_ratio",
        "cumulative_burned",
        "cumulative_issuance",
        "validator_count",
    ]
    return final.groupby("subset", dropna=False)[cols].mean().reset_index()
