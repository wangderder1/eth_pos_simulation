"""Run the baseline Ethereum PoS economics simulation."""

from __future__ import annotations

import os
import sys

import pandas as pd
from radcad import Experiment, Model, Simulation
from radcad.engine import Backend, Engine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.params import RUNS, TIMESTEPS, params
from model import partial_state_update_blocks
from model.state_variables import initial_state
from model.utils import check_conservation


def run(
    timesteps: int = TIMESTEPS,
    runs: int = RUNS,
    model_params: dict | None = None,
    output_path: str = "results/baseline.csv",
) -> pd.DataFrame:
    active_params = model_params or params
    model = Model(initial_state=initial_state, state_update_blocks=partial_state_update_blocks, params=active_params)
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
    df["net_supply_change"] = df.groupby(["subset", "run"])["total_supply"].diff()
    issuance_factor = active_params["issuance_factor"][0]
    df["staking_yield"] = (issuance_factor * df["staked_supply"].pow(0.5)) / df["staked_supply"].clip(lower=1.0)
    df["day"] = df["timestep"] * active_params["slots_per_epoch"][0] * active_params["seconds_per_slot"][0] / 86400

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    os.makedirs("results/plots", exist_ok=True)
    df.to_csv(output_path, index=False)
    print("Conservation:", check_conservation(df))
    return df


if __name__ == "__main__":
    run()
