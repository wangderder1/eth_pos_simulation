"""Stress tests for extreme Ethereum PoS economic scenarios."""

from __future__ import annotations

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.params import params
from experiments.run_baseline import run as run_baseline

SCENARIOS = {
    "mass_slashing": {"slashing_prob": [params["slashing_prob"][0] * 1000]},
    "low_demand": {"gas_demand_mean": [5_000_000]},
    "high_demand": {"gas_demand_mean": [30_000_000]},
}


def run_all(timesteps: int = 2000, runs: int = 2) -> pd.DataFrame:
    os.makedirs("results", exist_ok=True)
    outputs = []
    for name, overrides in SCENARIOS.items():
        scenario_params = {**params, **overrides}
        df = run_baseline(timesteps=timesteps, runs=runs, model_params=scenario_params, output_path=f"results/{name}.csv").copy()
        df["scenario"] = name
        df["scenario_label"] = name.replace("_", " ")
        outputs.append(df)

    combined = pd.concat(outputs, ignore_index=True)
    combined.to_csv("results/stress_test.csv", index=False)
    return combined


if __name__ == "__main__":
    run_all()
