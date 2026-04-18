"""Policy unit tests."""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.policy_functions import p_eip1559_rule, p_holder_allocation, p_issuance_rule, p_slashing_rule


@pytest.fixture
def mock_state():
    return {
        "total_supply": 120_000_000.0,
        "staked_supply": 30_000_000.0,
        "circulating_supply": 89_500_000.0,
        "transitional_supply": 500_000.0,
        "cumulative_burned": 0.0,
        "base_fee": 30.0,
        "gas_used": 15_000_000.0,
        "validator_count": 562_500,
        "pending_entries": 0,
        "pending_exits": 0,
        "cumulative_issuance": 0.0,
        "cumulative_priority_fees": 0.0,
        "cumulative_slashing": 0.0,
        "epoch": 0,
    }


@pytest.fixture
def mock_params():
    return {
        "epochs_per_year": 82125,
        "slots_per_epoch": 32,
        "target_gas": 15_000_000,
        "max_gas": 30_000_000,
        "base_fee_change_denominator": 8,
        "eth_per_validator": 32.0,
        "churn_limit_quotient": 65536,
        "issuance_factor": 166.3,
        "slashing_penalty_ratio": 1 / 32,
        "slashing_prob": 0.0,
        "entry_yield_threshold": 0.02,
        "exit_yield_threshold": 0.005,
        "yield_sensitivity": 0.1,
        "expectation_weight": 0.3,
        "gas_demand_mean": 15_000_000,
        "gas_demand_std": 0,
        "priority_fee_mean": 2.0,
        "priority_fee_std": 0,
        "eth_price": 1800.0,
        "opportunity_cost": 0.0,
        "validator_cost": 0.0,
    }


def test_issuance_positive(mock_params, mock_state):
    assert p_issuance_rule(mock_params, 0, [], mock_state)["epoch_issuance"] > 0


def test_issuance_sqrt_relationship(mock_params, mock_state):
    low_state = {**mock_state, "staked_supply": 10_000_000.0}
    high_state = {**mock_state, "staked_supply": 40_000_000.0}
    low = p_issuance_rule(mock_params, 0, [], low_state)
    high = p_issuance_rule(mock_params, 0, [], high_state)
    assert pytest.approx(2.0, rel=1e-3) == high["epoch_issuance"] / low["epoch_issuance"]


def test_base_fee_stable_at_target(mock_params, mock_state):
    np.random.seed(42)
    result = p_eip1559_rule(mock_params, 0, [], mock_state)
    assert abs(result["new_base_fee"] - mock_state["base_fee"]) < 2


def test_no_slashing_when_probability_zero(mock_params, mock_state):
    result = p_slashing_rule(mock_params, 0, [], mock_state)
    assert result["epoch_slashing"] == 0
    assert result["slashed_validators"] == 0


def test_holder_allocation_enters_when_yield_is_high(mock_params, mock_state):
    result = p_holder_allocation(mock_params, 0, [], mock_state)
    assert result["net_validator_change"] >= 0
