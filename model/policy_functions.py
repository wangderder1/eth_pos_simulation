"""Policy functions for the Ethereum PoS economics simulation."""

from __future__ import annotations

import math

import numpy as np


def _calc_derived_signals(params, previous_state):
    total = previous_state["total_supply"]
    staked = previous_state["staked_supply"]
    annual_issuance = params["issuance_factor"] * math.sqrt(max(staked, 0.0))
    staking_ratio = staked / total if total > 0 else 0.0
    staking_yield = annual_issuance / staked if staked > 0 else 0.0
    validator_cost_per_eth = params["validator_cost"] / params["eth_per_validator"]
    net_yield = staking_yield - params["opportunity_cost"] - validator_cost_per_eth
    market_expectation = 1.0 if net_yield > 0 else -1.0
    return {
        "staking_ratio": staking_ratio,
        "staking_yield": staking_yield,
        "net_yield": net_yield,
        "market_expectation": market_expectation,
    }


def p_derive_signals(params, substep, state_history, previous_state):
    return _calc_derived_signals(params, previous_state)


def p_holder_allocation(params, substep, state_history, previous_state):
    derived = _calc_derived_signals(params, previous_state)
    net_yield = derived["net_yield"]
    validator_count = previous_state["validator_count"]
    circulating = previous_state["circulating_supply"]
    staked = previous_state["staked_supply"]
    eth_per_validator = params["eth_per_validator"]
    sensitivity = params["yield_sensitivity"]
    entry_threshold = params["entry_yield_threshold"]
    exit_threshold = params["exit_yield_threshold"]
    churn_limit = max(4, validator_count // params["churn_limit_quotient"])

    net_validator_change = 0
    if net_yield > entry_threshold:
        desired_entries = int(sensitivity * (net_yield - entry_threshold) * validator_count)
        desired_entries = min(desired_entries, churn_limit)
        net_validator_change = min(desired_entries, int(circulating // eth_per_validator))
    elif net_yield < exit_threshold:
        desired_exits = int(sensitivity * (exit_threshold - net_yield) * validator_count)
        desired_exits = min(desired_exits, churn_limit)
        max_exits = max(int(staked // eth_per_validator) - 1, 0)
        net_validator_change = -min(desired_exits, max_exits)

    return {
        "net_validator_change": net_validator_change,
        "eth_migration": net_validator_change * eth_per_validator,
        "pending_entries_delta": max(net_validator_change, 0),
        "pending_exits_delta": max(-net_validator_change, 0),
    }


def p_user_demand(params, substep, state_history, previous_state):
    slots = params["slots_per_epoch"]
    gas_samples = np.maximum(0.0, np.random.normal(params["gas_demand_mean"], params["gas_demand_std"], slots))
    priority_fee_samples = np.maximum(
        0.0, np.random.normal(params["priority_fee_mean"], params["priority_fee_std"], slots)
    )
    return {
        "gas_used_per_slot": gas_samples,
        "priority_fee_per_slot": priority_fee_samples,
    }


def p_issuance_rule(params, substep, state_history, previous_state):
    staked = previous_state["staked_supply"]
    annual_issuance = params["issuance_factor"] * math.sqrt(max(staked, 0.0))
    return {"epoch_issuance": annual_issuance / params["epochs_per_year"]}


def p_eip1559_rule(params, substep, state_history, previous_state):
    slots = params["slots_per_epoch"]
    target_gas = params["target_gas"]
    max_gas = params["max_gas"]
    denominator = params["base_fee_change_denominator"]
    max_base_fee = params.get("max_base_fee_gwei", 300.0)
    base_fee = float(previous_state["base_fee"])

    gas_samples = np.maximum(0.0, np.random.normal(params["gas_demand_mean"], params["gas_demand_std"], slots))
    gas_samples = np.minimum(gas_samples, max_gas)
    priority_fee_samples = np.maximum(
        0.0, np.random.normal(params["priority_fee_mean"], params["priority_fee_std"], slots)
    )

    total_burn_gwei = 0.0
    total_priority_gwei = 0.0

    for gas_used, priority_fee in zip(gas_samples, priority_fee_samples):
        gas_used = float(gas_used)
        priority_fee = float(priority_fee)
        total_burn_gwei += base_fee * gas_used
        total_priority_gwei += priority_fee * gas_used
        if gas_used > target_gas:
            delta = base_fee * (gas_used - target_gas) / (target_gas * denominator)
            base_fee = min(base_fee + max(delta, 1.0), max_base_fee)
        elif gas_used < target_gas:
            delta = base_fee * (target_gas - gas_used) / (target_gas * denominator)
            base_fee = max(base_fee - delta, 1.0)

    return {
        "epoch_burn": total_burn_gwei / 1e9,
        "epoch_priority_fees": total_priority_gwei / 1e9,
        "new_base_fee": base_fee,
        "gas_used": float(np.mean(gas_samples)) if len(gas_samples) else previous_state["gas_used"],
    }


def p_slashing_rule(params, substep, state_history, previous_state):
    slashed_count = int(np.random.binomial(previous_state["validator_count"], params["slashing_prob"]))
    penalty_per_validator = params["eth_per_validator"] * params["slashing_penalty_ratio"]
    return {
        "epoch_slashing": slashed_count * penalty_per_validator,
        "slashed_validators": slashed_count,
    }
