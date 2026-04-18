"""Parameter sweep experiment for the Ethereum PoS economics simulation."""

from __future__ import annotations

import os
import sys
from itertools import product

import pandas as pd
from radcad import Experiment, Model, Simulation
from radcad.engine import Backend, Engine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.params import sweep_params
from model import partial_state_update_blocks
from model.state_variables import initial_state

TIMESTEPS = 2000
RUNS = 2


def _build_subset_lookup() -> dict[int, dict[str, float]]:
    keys = list(sweep_params.keys())
    values = [value if isinstance(value, list) else [value] for value in sweep_params.values()]
    lookup = {}
    for subset_idx, combo in enumerate(product(*values)):
        lookup[subset_idx] = dict(zip(keys, combo))
    return lookup


def run(timesteps: int = TIMESTEPS, runs: int = RUNS) -> pd.DataFrame:
    model = Model(initial_state=initial_state, state_update_blocks=partial_state_update_blocks, params=sweep_params)
    simulation = Simulation(model=model, timesteps=timesteps, runs=runs)
    experiment = Experiment(simulation)
    experiment.engine = Engine(backend=Backend.SINGLE_PROCESS)

    raw_df = pd.DataFrame(experiment.run())
    df = (
        raw_df.sort_values(["subset", "run", "timestep", "substep"])
        .groupby(["subset", "run", "timestep"], as_index=False, sort=False)
        .tail(1)
        .reset_index(drop=True)
    )
    df["staking_ratio"] = df["staked_supply"] / df["total_supply"]
    df["day"] = df["timestep"] * 12 * 32 / 86400
    subset_lookup = _build_subset_lookup()
    df["issuance_factor_value"] = df["subset"].map(lambda x: subset_lookup[int(x)]["issuance_factor"])
    df["gas_demand_mean_value"] = df["subset"].map(lambda x: subset_lookup[int(x)]["gas_demand_mean"])
    df["subset_label"] = (
        "issuance="
        + df["issuance_factor_value"].astype(str)
        + " | gas="
        + df["gas_demand_mean_value"].astype(int).astype(str)
    )

    os.makedirs("results", exist_ok=True)
    df.to_csv("results/param_sweep.csv", index=False)
    return df


if __name__ == "__main__":
    run()
