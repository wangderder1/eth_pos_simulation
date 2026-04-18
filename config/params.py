"""Exogenous parameters for the Ethereum PoS economics simulation."""

EPOCHS_PER_YEAR = 82125
SLOTS_PER_EPOCH = 32
SECONDS_PER_SLOT = 12
TARGET_GAS_PER_BLOCK = 15_000_000
MAX_GAS_PER_BLOCK = 30_000_000
BASE_FEE_CHANGE_DENOMINATOR = 8
MAX_BASE_FEE_GWEI = 300.0
ETH_PER_VALIDATOR = 32.0
CHURN_LIMIT_QUOTIENT = 65536

ISSUANCE_FACTOR = 166.3
INITIAL_SLASHING_PENALTY_RATIO = 1 / 32
SLASHING_PROBABILITY_PER_EPOCH = 1e-7

STAKING_ENTRY_YIELD_THRESHOLD = 0.02
STAKING_EXIT_YIELD_THRESHOLD = 0.005
YIELD_SENSITIVITY = 0.1
EXPECTATION_WEIGHT = 0.3

GAS_DEMAND_MEAN = 15_000_000
GAS_DEMAND_STD = 3_000_000
PRIORITY_FEE_MEAN = 2.0
PRIORITY_FEE_STD = 1.0

ETH_PRICE_USD = 1800.0
OPPORTUNITY_COST_RATE = 0.04
VALIDATOR_OPERATING_COST_ETH_PER_YEAR = 0.1

TIMESTEPS = EPOCHS_PER_YEAR * 2
RUNS = 5

params = {
    "epochs_per_year": [EPOCHS_PER_YEAR],
    "slots_per_epoch": [SLOTS_PER_EPOCH],
    "seconds_per_slot": [SECONDS_PER_SLOT],
    "target_gas": [TARGET_GAS_PER_BLOCK],
    "max_gas": [MAX_GAS_PER_BLOCK],
    "base_fee_change_denominator": [BASE_FEE_CHANGE_DENOMINATOR],
    "max_base_fee_gwei": [MAX_BASE_FEE_GWEI],
    "eth_per_validator": [ETH_PER_VALIDATOR],
    "churn_limit_quotient": [CHURN_LIMIT_QUOTIENT],
    "issuance_factor": [ISSUANCE_FACTOR],
    "slashing_penalty_ratio": [INITIAL_SLASHING_PENALTY_RATIO],
    "slashing_prob": [SLASHING_PROBABILITY_PER_EPOCH],
    "entry_yield_threshold": [STAKING_ENTRY_YIELD_THRESHOLD],
    "exit_yield_threshold": [STAKING_EXIT_YIELD_THRESHOLD],
    "yield_sensitivity": [YIELD_SENSITIVITY],
    "expectation_weight": [EXPECTATION_WEIGHT],
    "gas_demand_mean": [GAS_DEMAND_MEAN],
    "gas_demand_std": [GAS_DEMAND_STD],
    "priority_fee_mean": [PRIORITY_FEE_MEAN],
    "priority_fee_std": [PRIORITY_FEE_STD],
    "eth_price": [ETH_PRICE_USD],
    "opportunity_cost": [OPPORTUNITY_COST_RATE],
    "validator_cost": [VALIDATOR_OPERATING_COST_ETH_PER_YEAR],
}

sweep_params = {
    **params,
    "issuance_factor": [100.0, 166.3, 250.0],
    "gas_demand_mean": [10_000_000, 15_000_000, 25_000_000],
}
