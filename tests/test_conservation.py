"""Conservation and accounting tests."""

from __future__ import annotations

import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.utils import check_conservation


def test_check_conservation_passes_on_balanced_frame():
    df = pd.DataFrame(
        [
            {
                "subset": 0,
                "run": 1,
                "timestep": 0,
                "substep": 2,
                "total_supply": 100.0,
                "staked_supply": 40.0,
                "circulating_supply": 60.0,
                "transitional_supply": 0.0,
                "epoch_issuance": 0.0,
                "epoch_burn": 0.0,
                "epoch_slashing": 0.0,
                "cumulative_burned": 0.0,
            },
            {
                "subset": 0,
                "run": 1,
                "timestep": 1,
                "substep": 2,
                "total_supply": 101.0,
                "staked_supply": 40.0,
                "circulating_supply": 61.0,
                "transitional_supply": 0.0,
                "epoch_issuance": 1.0,
                "epoch_burn": 0.0,
                "epoch_slashing": 0.0,
                "cumulative_burned": 0.0,
            },
        ]
    )
    result = check_conservation(df)
    assert result["cross_section_passed"]
    assert result["temporal_passed"]
    assert result["cumulative_passed"]


def test_check_conservation_detects_cross_section_error():
    df = pd.DataFrame(
        [
            {
                "subset": 0,
                "run": 1,
                "timestep": 0,
                "substep": 2,
                "total_supply": 100.0,
                "staked_supply": 30.0,
                "circulating_supply": 60.0,
                "transitional_supply": 0.0,
                "epoch_issuance": 0.0,
                "epoch_burn": 0.0,
                "epoch_slashing": 0.0,
                "cumulative_burned": 0.0,
            }
        ]
    )
    result = check_conservation(df)
    assert not result["cross_section_passed"]
