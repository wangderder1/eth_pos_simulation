"""State update functions for the Ethereum PoS economics simulation."""


def _effective_epoch_burn(previous_state, policy_input):
    available_circulating = (
        previous_state["circulating_supply"]
        - policy_input["holder_allocation"]["eth_migration"]
        + policy_input["issuance_rule"]["epoch_issuance"]
    )
    return max(0.0, min(policy_input["eip1559_rule"]["epoch_burn"], available_circulating))


def s_staking_ratio(params, substep, state_history, previous_state, policy_input):
    return ("staking_ratio", policy_input["derive_signals"]["staking_ratio"])


def s_staking_yield(params, substep, state_history, previous_state, policy_input):
    return ("staking_yield", policy_input["derive_signals"]["staking_yield"])


def s_net_yield(params, substep, state_history, previous_state, policy_input):
    return ("net_yield", policy_input["derive_signals"]["net_yield"])


def s_market_expectation(params, substep, state_history, previous_state, policy_input):
    return ("market_expectation", policy_input["derive_signals"]["market_expectation"])


def s_epoch_issuance(params, substep, state_history, previous_state, policy_input):
    return ("epoch_issuance", policy_input["issuance_rule"]["epoch_issuance"])


def s_epoch_burn(params, substep, state_history, previous_state, policy_input):
    return ("epoch_burn", _effective_epoch_burn(previous_state, policy_input))


def s_epoch_priority_fees(params, substep, state_history, previous_state, policy_input):
    return ("epoch_priority_fees", policy_input["eip1559_rule"]["epoch_priority_fees"])


def s_epoch_slashing(params, substep, state_history, previous_state, policy_input):
    return ("epoch_slashing", policy_input["slashing_rule"]["epoch_slashing"])


def s_eth_migration(params, substep, state_history, previous_state, policy_input):
    return ("eth_migration", policy_input["holder_allocation"]["eth_migration"])


def s_slashed_validators(params, substep, state_history, previous_state, policy_input):
    return ("slashed_validators", policy_input["slashing_rule"]["slashed_validators"])


def s_base_fee(params, substep, state_history, previous_state, policy_input):
    return ("base_fee", policy_input["eip1559_rule"]["new_base_fee"])


def s_gas_used(params, substep, state_history, previous_state, policy_input):
    return ("gas_used", policy_input["eip1559_rule"]["gas_used"])


def s_total_supply(params, substep, state_history, previous_state, policy_input):
    epoch_burn = _effective_epoch_burn(previous_state, policy_input)
    new_total = (
        previous_state["total_supply"]
        + policy_input["issuance_rule"]["epoch_issuance"]
        - epoch_burn
        - policy_input["slashing_rule"]["epoch_slashing"]
    )
    return ("total_supply", new_total)


def s_staked_supply(params, substep, state_history, previous_state, policy_input):
    new_staked = (
        previous_state["staked_supply"]
        + policy_input["holder_allocation"]["eth_migration"]
        - policy_input["slashing_rule"]["epoch_slashing"]
    )
    return ("staked_supply", max(new_staked, 0.0))


def s_circulating_supply(params, substep, state_history, previous_state, policy_input):
    epoch_burn = _effective_epoch_burn(previous_state, policy_input)
    new_circulating = (
        previous_state["circulating_supply"]
        - policy_input["holder_allocation"]["eth_migration"]
        + policy_input["issuance_rule"]["epoch_issuance"]
        - epoch_burn
    )
    return ("circulating_supply", max(new_circulating, 0.0))


def s_transitional_supply(params, substep, state_history, previous_state, policy_input):
    return ("transitional_supply", previous_state["transitional_supply"])


def s_validator_count(params, substep, state_history, previous_state, policy_input):
    new_count = (
        previous_state["validator_count"]
        + policy_input["holder_allocation"]["net_validator_change"]
        - policy_input["slashing_rule"]["slashed_validators"]
    )
    return ("validator_count", max(1, new_count))


def s_pending_entries(params, substep, state_history, previous_state, policy_input):
    return ("pending_entries", policy_input["holder_allocation"]["pending_entries_delta"])


def s_pending_exits(params, substep, state_history, previous_state, policy_input):
    return ("pending_exits", policy_input["holder_allocation"]["pending_exits_delta"])


def s_cumulative_issuance(params, substep, state_history, previous_state, policy_input):
    return ("cumulative_issuance", previous_state["cumulative_issuance"] + policy_input["issuance_rule"]["epoch_issuance"])


def s_cumulative_priority_fees(params, substep, state_history, previous_state, policy_input):
    return (
        "cumulative_priority_fees",
        previous_state["cumulative_priority_fees"] + policy_input["eip1559_rule"]["epoch_priority_fees"],
    )


def s_cumulative_slashing(params, substep, state_history, previous_state, policy_input):
    return ("cumulative_slashing", previous_state["cumulative_slashing"] + policy_input["slashing_rule"]["epoch_slashing"])


def s_cumulative_burned(params, substep, state_history, previous_state, policy_input):
    increment = _effective_epoch_burn(previous_state, policy_input) + policy_input["slashing_rule"]["epoch_slashing"]
    return ("cumulative_burned", previous_state["cumulative_burned"] + increment)


def s_epoch(params, substep, state_history, previous_state, policy_input):
    return ("epoch", previous_state["epoch"] + 1)
