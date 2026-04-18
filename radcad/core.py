"""A compact radCAD-compatible runtime for local simulations."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from itertools import product


@dataclass
class Model:
    initial_state: dict
    state_update_blocks: list
    params: dict


@dataclass
class Simulation:
    model: Model
    timesteps: int
    runs: int


class Experiment:
    def __init__(self, simulation: Simulation):
        self.simulation = simulation
        self.engine = None

    def run(self) -> list[dict]:
        sim = self.simulation
        model = sim.model
        results = []

        param_keys = list(model.params.keys())
        param_values = [value if isinstance(value, list) else [value] for value in model.params.values()]
        subsets = list(product(*param_values))

        for subset_index, subset_values in enumerate(subsets):
            active_params = dict(zip(param_keys, subset_values))
            for run in range(1, sim.runs + 1):
                state = deepcopy(model.initial_state)
                results.append({"subset": subset_index, "run": run, "timestep": 0, "substep": 0, **deepcopy(state)})
                state_history = [[deepcopy(state)]]

                for timestep in range(1, sim.timesteps + 1):
                    for substep_index, block in enumerate(model.state_update_blocks, start=1):
                        previous_state = deepcopy(state)
                        policy_input = {}
                        for name, policy_fn in block.get("policies", {}).items():
                            policy_input[name] = policy_fn(active_params, substep_index, state_history, previous_state)

                        new_state = deepcopy(state)
                        for _, update_fn in block.get("variables", {}).items():
                            key, value = update_fn(active_params, substep_index, state_history, previous_state, policy_input)
                            new_state[key] = value

                        state = new_state
                        results.append(
                            {"subset": subset_index, "run": run, "timestep": timestep, "substep": substep_index, **deepcopy(state)}
                        )

                    state_history.append([deepcopy(state)])

        return results
