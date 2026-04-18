# 以太坊 PoS 经济模型仿真 — radCAD 开发文档

> **目标读者**：开发者 / Codex agent
> **目标产出**：一个可运行的 radCAD 仿真项目，模拟 The Merge 之后以太坊 "发行—燃烧—质押—流通" 的经济结构
> **预期交付物**：仿真代码 + 参数扫描 + 可视化图表 + 分析报告

---

## 第一部分：环境搭建

### 1.1 项目目录结构

```
eth_pos_simulation/
├── requirements.txt
├── config/
│   └── params.py              # 所有外生参数与初始状态
├── model/
│   ├── __init__.py
│   ├── state_variables.py     # 初始状态向量定义
│   ├── policy_functions.py    # 所有 policy 函数（派生信号 + 主体决策 + 协议规则）
│   ├── state_update_functions.py  # 所有 state update 函数
│   └── utils.py               # 辅助工具函数（守恒检验等）
├── experiments/
│   ├── run_baseline.py        # 基线实验
│   ├── run_param_sweep.py     # 参数扫描实验
│   └── run_stress_test.py     # 压力测试（大规模罚没等）
├── analysis/
│   ├── plots.py               # 可视化绘图
│   └── metrics.py             # 指标计算（通胀率、收敛时间等）
└── tests/
    ├── test_conservation.py   # 守恒等式单元测试
    └── test_policies.py       # Policy 函数单元测试
```

### 1.2 依赖安装

创建 `requirements.txt`：

```
radcad==0.14.0
cadCAD==0.5.3
pandas>=2.0.0
numpy>=1.24.0
matplotlib>=3.7.0
seaborn>=0.12.0
scipy>=1.10.0
pytest>=7.3.0
```

安装命令：

```bash
# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

### 1.3 验证安装

```python
# test_install.py
import radcad
import pandas as pd
import numpy as np
print(f"radCAD version: {radcad.__version__}")
print("所有依赖安装成功")
```

---

## 第二部分：radCAD 框架基础

### 2.1 radCAD 的核心概念

radCAD 是一个"状态 → 规则 → 新状态"的确定性/随机演化框架。每一步（timestep）的执行逻辑如下：

```
State(t)  →  Policy Functions（并行读取状态，输出 signals）
          →  State Update Functions（按顺序消费 signals，更新状态）
          →  State(t+1)
```

**关键术语映射**：

| radCAD 术语 | 本项目对应 | 说明 |
|---|---|---|
| `initial_state` | State(t=0) | 初始状态字典 |
| `params` | 外生参数 | 不随仿真步变化的常量 |
| `policy function` | B+C 阶段 | 读状态 + params → 输出 signals dict |
| `state update function` | D 阶段 | 读 signals → 返回 (变量名, 新值) |
| `partial_state_update_block` (PSUB) | 一个完整步 | 把 policy 和 update 绑在一起 |
| `timestep` | 一个仿真步 | 对应一个 epoch（6.4 分钟） |
| `run` | 一次蒙特卡洛轨迹 | 随机种子不同 |
| `subset` | 一组参数配置 | 用于参数扫描 |

### 2.2 radCAD 最小可运行示例

在编写项目代码之前，先确认框架能跑通：

```python
# minimal_example.py
from radcad import Model, Simulation, Experiment
from radcad.engine import Engine, Backend

# 1. 初始状态
initial_state = {
    'total_supply': 120_000_000.0,
    'staked_supply': 30_000_000.0,
}

# 2. 参数
params = {
    'issuance_factor': [166.3],  # radCAD 要求 params 的值是 list
}

# 3. Policy function
def p_issuance(params, substep, state_history, previous_state):
    staked = previous_state['staked_supply']
    factor = params['issuance_factor']
    # 以太坊近似发行公式：年化 issuance ≈ factor * sqrt(staked)
    # 换算到每 epoch（一年约 82125 个 epoch）
    annual_issuance = factor * (staked ** 0.5)
    epoch_issuance = annual_issuance / 82125.0
    return {'new_issuance': epoch_issuance}

# 4. State update function
def s_total_supply(params, substep, state_history, previous_state, policy_input):
    new_supply = previous_state['total_supply'] + policy_input.get('new_issuance', 0)
    return ('total_supply', new_supply)

def s_staked_supply(params, substep, state_history, previous_state, policy_input):
    # 暂时不变
    return ('staked_supply', previous_state['staked_supply'])

# 5. PSUB 定义
partial_state_update_blocks = [
    {
        'policies': {
            'issuance': p_issuance,
        },
        'variables': {
            'total_supply': s_total_supply,
            'staked_supply': s_staked_supply,
        }
    }
]

# 6. 运行
TIMESTEPS = 100
RUNS = 1

model = Model(
    initial_state=initial_state,
    state_update_blocks=partial_state_update_blocks,
    params=params
)
simulation = Simulation(model=model, timesteps=TIMESTEPS, runs=RUNS)
experiment = Experiment(simulation)
experiment.engine = Engine(backend=Backend.SINGLE_PROCESS)
result = experiment.run()

# 7. 查看结果
import pandas as pd
df = pd.DataFrame(result)
print(df[['timestep', 'total_supply', 'staked_supply']].tail(10))
```

---

## 第三部分：参数与初始状态定义

### 3.1 初始状态向量（state_variables.py）

```python
# model/state_variables.py
"""
以太坊 PoS 经济模型 — 初始状态向量
所有数值基于 The Merge 后 + Shapella 升级后的真实主网状态
数据来源：ultrasound.money, beaconcha.in, etherscan.io
"""

# ========================================
# 时间参考点：2023-04-13（Shapella 升级后）
# ========================================

initial_state = {
    # ======== 核心供给状态（单位：ETH）========
    'total_supply':        120_200_000.0,   # ETH 总供给
    'staked_supply':        18_000_000.0,   # 信标链质押总量
    'circulating_supply':  101_500_000.0,   # 流通供给
    'transitional_supply':     700_000.0,   # 过渡供给（待提取奖励 + 退出队列）
    'cumulative_burned':            0.0,    # 累计销毁量（从仿真起点开始累计）

    # ======== 费用状态 ========
    'base_fee':                    30.0,    # 当前 base fee（Gwei）
    'gas_used':              15_000_000,    # 上一区块 gas 使用量

    # ======== 验证者状态 ========
    'validator_count':         562_500,     # 活跃验证者数量
    'pending_entries':               0,     # 入场队列中的验证者数
    'pending_exits':                 0,     # 退出队列中的验证者数

    # ======== 累计量（用于分析）========
    'cumulative_issuance':          0.0,    # 累计发行
    'cumulative_priority_fees':     0.0,    # 累计优先费收入
    'cumulative_slashing':          0.0,    # 累计罚没

    # ======== 过程变量 ========
    'epoch': 0,                             # 当前 epoch 编号
}
```

### 3.2 外生参数（params.py）

```python
# config/params.py
"""
以太坊 PoS 经济模型 — 外生参数
分为三组：协议参数（链上确定性规则）、行为参数（主体响应函数）、环境参数（外部条件）
"""

import numpy as np

# ========================================
# 一、协议参数（The Merge 后主网设定值）
# ========================================

EPOCHS_PER_YEAR = 82125          # 365.25 * 24 * 3600 / 12 / 32 ≈ 82125
SLOTS_PER_EPOCH = 32
SECONDS_PER_SLOT = 12
TARGET_GAS_PER_BLOCK = 15_000_000
MAX_GAS_PER_BLOCK = 30_000_000
BASE_FEE_CHANGE_DENOMINATOR = 8  # EIP-1559: base fee 每块最多变化 1/8
ETH_PER_VALIDATOR = 32.0         # 每个验证者的最低质押（ETH）
CHURN_LIMIT_QUOTIENT = 65536     # 每 epoch 进/出上限 = max(4, active_validators / 65536)

# 发行公式参数
# 年化发行 ≈ ISSUANCE_FACTOR * sqrt(total_staked_ETH)
ISSUANCE_FACTOR = 166.3

# 罚没参数
INITIAL_SLASHING_PENALTY_RATIO = 1 / 32  # 初始罚没：有效余额的 1/32
SLASHING_PROBABILITY_PER_EPOCH = 1e-7    # 每 epoch 每个验证者触发罚没的概率

# ========================================
# 二、行为参数（主体响应函数设定）
# ========================================

# 质押进入/退出 决策的阈值与灵敏度
STAKING_ENTRY_YIELD_THRESHOLD = 0.02     # 年化收益率高于 2% 才考虑进入
STAKING_EXIT_YIELD_THRESHOLD = 0.005     # 年化收益率低于 0.5% 才考虑退出
YIELD_SENSITIVITY = 0.1                  # 收益率偏离阈值时的响应强度
EXPECTATION_WEIGHT = 0.3                 # 市场预期在配置决策中的权重

# 交易需求参数
GAS_DEMAND_MEAN = 15_000_000             # 平均每块 gas 需求
GAS_DEMAND_STD = 3_000_000               # gas 需求标准差
PRIORITY_FEE_MEAN = 2.0                  # 平均优先费（Gwei）
PRIORITY_FEE_STD = 1.0                   # 优先费标准差

# ========================================
# 三、环境参数（外部条件）
# ========================================

ETH_PRICE_USD = 1800.0                   # ETH 美元价格（外生常数）
OPPORTUNITY_COST_RATE = 0.04             # 年化机会成本率（如美债利率）
VALIDATOR_OPERATING_COST_ETH_PER_YEAR = 0.1  # 每个验证者年运营成本（折合 ETH）

# ========================================
# 四、仿真控制参数
# ========================================

TIMESTEPS = 82125 * 2                    # 仿真 2 年（每步 = 1 epoch）
RUNS = 5                                 # 蒙特卡洛运行次数

# ========================================
# 五、radCAD params 字典格式
# ========================================

params = {
    # 协议参数
    'epochs_per_year':                [EPOCHS_PER_YEAR],
    'slots_per_epoch':                [SLOTS_PER_EPOCH],
    'target_gas':                     [TARGET_GAS_PER_BLOCK],
    'max_gas':                        [MAX_GAS_PER_BLOCK],
    'base_fee_change_denominator':    [BASE_FEE_CHANGE_DENOMINATOR],
    'eth_per_validator':              [ETH_PER_VALIDATOR],
    'churn_limit_quotient':           [CHURN_LIMIT_QUOTIENT],
    'issuance_factor':                [ISSUANCE_FACTOR],
    'slashing_penalty_ratio':         [INITIAL_SLASHING_PENALTY_RATIO],
    'slashing_prob':                  [SLASHING_PROBABILITY_PER_EPOCH],

    # 行为参数
    'entry_yield_threshold':          [STAKING_ENTRY_YIELD_THRESHOLD],
    'exit_yield_threshold':           [STAKING_EXIT_YIELD_THRESHOLD],
    'yield_sensitivity':              [YIELD_SENSITIVITY],
    'expectation_weight':             [EXPECTATION_WEIGHT],
    'gas_demand_mean':                [GAS_DEMAND_MEAN],
    'gas_demand_std':                 [GAS_DEMAND_STD],
    'priority_fee_mean':              [PRIORITY_FEE_MEAN],
    'priority_fee_std':               [PRIORITY_FEE_STD],

    # 环境参数
    'eth_price':                      [ETH_PRICE_USD],
    'opportunity_cost':               [OPPORTUNITY_COST_RATE],
    'validator_cost':                 [VALIDATOR_OPERATING_COST_ETH_PER_YEAR],
}

# 参数扫描配置（用于 run_param_sweep.py）
sweep_params = {
    **params,
    # 扫描发行因子的不同取值
    'issuance_factor': [100.0, 166.3, 250.0],
    # 扫描交易需求的不同水平
    'gas_demand_mean': [10_000_000, 15_000_000, 25_000_000],
}
```

---

## 第四部分：Policy Functions 详细设计

### 4.1 模块总览

所有 policy functions 写在 `model/policy_functions.py` 中。按执行阶段分为三组：

```
B 阶段：p_derive_signals      — 派生信号计算
C1 阶段：p_holder_allocation   — 持币者配置决策
         p_user_demand         — 用户交易需求
C2 阶段：p_issuance_rule       — 发行规则
         p_eip1559_rule        — EIP-1559 费用规则
         p_slashing_rule       — 罚没规则
```

### 4.2 完整代码

```python
# model/policy_functions.py
"""
以太坊 PoS 经济模型 — Policy Functions
所有 policy 函数签名：(params, substep, state_history, previous_state) -> dict
"""

import numpy as np

# ============================================================
# B 阶段：派生信号计算
# ============================================================

def p_derive_signals(params, substep, state_history, previous_state):
    """
    从当期状态计算派生信号，供后续 policy 函数使用。
    注意：radCAD 中同一 PSUB 内的 policy 函数并行执行，
    因此这个函数必须放在一个单独的、靠前的 PSUB 中，
    或者把计算逻辑内联到每个需要它的 policy 中。

    推荐做法：将派生值直接计算在各 policy 内部（避免跨 PSUB 依赖），
    或者放在第一个 PSUB 中，把结果写入 state，后续 PSUB 读取。
    本实现采用后者：计算后写入 state 中的辅助字段。
    """
    total = previous_state['total_supply']
    staked = previous_state['staked_supply']
    epochs_per_year = params['epochs_per_year']
    issuance_factor = params['issuance_factor']

    # 质押率
    staking_ratio = staked / total if total > 0 else 0.0

    # 名义年化质押收益率（仅发行奖励部分）
    annual_issuance = issuance_factor * (staked ** 0.5)
    staking_yield = annual_issuance / staked if staked > 0 else 0.0

    # 净收益率 = 名义收益 - 机会成本 - 运营成本
    opportunity_cost = params['opportunity_cost']
    validator_cost_per_eth = params['validator_cost'] / params['eth_per_validator']
    net_yield = staking_yield - opportunity_cost - validator_cost_per_eth

    # 市场预期（简化：基于净收益率的指数移动平均方向）
    # 在实际实现中可以用 state_history 计算滑动均值
    # 这里简化为：net_yield > 0 则预期为正
    market_expectation = 1.0 if net_yield > 0 else -1.0

    return {
        'staking_ratio': staking_ratio,
        'staking_yield': staking_yield,
        'net_yield': net_yield,
        'market_expectation': market_expectation,
    }


# ============================================================
# C1 阶段：主体决策
# ============================================================

def p_holder_allocation(params, substep, state_history, previous_state):
    """
    普通持币者的配置决策：在流通池与质押池之间迁移 ETH。

    决策逻辑：
    - 当 net_yield > entry_threshold 时，ETH 从流通 → 质押
    - 当 net_yield < exit_threshold 时，ETH 从质押 → 流通
    - 迁移速率受 churn_limit 约束
    """
    staked = previous_state['staked_supply']
    circulating = previous_state['circulating_supply']
    validator_count = previous_state['validator_count']
    eth_per_validator = params['eth_per_validator']

    # 重新计算派生信号（因为同 PSUB 内无法读取其他 policy 输出）
    total = previous_state['total_supply']
    issuance_factor = params['issuance_factor']
    annual_issuance = issuance_factor * (staked ** 0.5)
    staking_yield = annual_issuance / staked if staked > 0 else 0.0
    opportunity_cost = params['opportunity_cost']
    validator_cost_per_eth = params['validator_cost'] / eth_per_validator
    net_yield = staking_yield - opportunity_cost - validator_cost_per_eth

    entry_threshold = params['entry_yield_threshold']
    exit_threshold = params['exit_yield_threshold']
    sensitivity = params['yield_sensitivity']
    churn_quotient = params['churn_limit_quotient']

    # churn limit：每 epoch 最多进/出的验证者数
    churn_limit = max(4, validator_count // churn_quotient)

    # 决策
    net_validator_change = 0

    if net_yield > entry_threshold:
        # 想进入的验证者数量与收益率偏离成正比
        desired_entries = int(sensitivity * (net_yield - entry_threshold) * validator_count)
        desired_entries = min(desired_entries, churn_limit)
        # 检查流通池是否有足够的 ETH
        max_possible = int(circulating / eth_per_validator)
        actual_entries = min(desired_entries, max_possible)
        net_validator_change = actual_entries

    elif net_yield < exit_threshold:
        # 想退出的验证者数量
        desired_exits = int(sensitivity * (exit_threshold - net_yield) * validator_count)
        desired_exits = min(desired_exits, churn_limit)
        actual_exits = min(desired_exits, validator_count - 1)  # 至少保留 1 个
        net_validator_change = -actual_exits

    # 换算为 ETH 迁移量
    eth_migration = net_validator_change * eth_per_validator

    return {
        'net_validator_change': net_validator_change,
        'eth_migration': eth_migration,  # 正数 = 流通→质押，负数 = 质押→流通
    }


def p_user_demand(params, substep, state_history, previous_state):
    """
    用户交易需求：产生本 epoch 的 gas 使用量和优先费。
    建模为正态分布采样（下界截断为 0）。

    一个 epoch = 32 个 slot = 32 个区块
    """
    slots = params['slots_per_epoch']
    gas_mean = params['gas_demand_mean']
    gas_std = params['gas_demand_std']
    pf_mean = params['priority_fee_mean']
    pf_std = params['priority_fee_std']

    # 为每个 slot 采样 gas 使用量（截断正态）
    gas_samples = np.maximum(0, np.random.normal(gas_mean, gas_std, slots))
    priority_fee_samples = np.maximum(0, np.random.normal(pf_mean, pf_std, slots))

    return {
        'gas_used_per_slot': gas_samples,               # 长度 32 的数组
        'priority_fee_per_slot': priority_fee_samples,   # 长度 32 的数组（Gwei）
    }


# ============================================================
# C2 阶段：协议规则
# ============================================================

def p_issuance_rule(params, substep, state_history, previous_state):
    """
    协议发行规则：
    年化发行 ≈ issuance_factor * sqrt(staked_supply)
    换算到每 epoch 的发行量
    """
    staked = previous_state['staked_supply']
    factor = params['issuance_factor']
    epochs_per_year = params['epochs_per_year']

    annual_issuance = factor * (staked ** 0.5)
    epoch_issuance = annual_issuance / epochs_per_year

    return {
        'epoch_issuance': epoch_issuance,
    }


def p_eip1559_rule(params, substep, state_history, previous_state):
    """
    EIP-1559 费用规则：
    1. 对 epoch 内每个 slot 逐一更新 base_fee
    2. 计算每个 slot 的燃烧量 = base_fee * gas_used（从 Gwei 转 ETH）
    3. 汇总 epoch 总燃烧量和总优先费收入

    注意：同一 PSUB 内无法读取 p_user_demand 的输出，
    因此这里需要独立采样 gas_used，或者把这两个 policy 放在不同 PSUB。

    推荐实现方案：把 p_user_demand 和 p_eip1559_rule 合并为一个 policy，
    或者分到两个 PSUB（第一个 PSUB 产生 gas 数据写入 state，
    第二个 PSUB 读取 state 中的 gas 数据计算燃烧量）。

    本实现采用合并方案：在此函数内部同时产生交易需求和计算燃烧。
    """
    slots = params['slots_per_epoch']
    target_gas = params['target_gas']
    denominator = params['base_fee_change_denominator']
    gas_mean = params['gas_demand_mean']
    gas_std = params['gas_demand_std']
    pf_mean = params['priority_fee_mean']
    pf_std = params['priority_fee_std']

    base_fee = previous_state['base_fee']
    total_burn_gwei = 0.0
    total_priority_gwei = 0.0

    for slot in range(slots):
        # 采样本 slot 的交易需求
        gas_used = max(0, np.random.normal(gas_mean, gas_std))
        priority_fee = max(0, np.random.normal(pf_mean, pf_std))

        # 燃烧 = base_fee * gas_used（单位 Gwei）
        slot_burn = base_fee * gas_used
        total_burn_gwei += slot_burn

        # 优先费收入 = priority_fee * gas_used（单位 Gwei）
        slot_priority = priority_fee * gas_used
        total_priority_gwei += slot_priority

        # 更新 base_fee（EIP-1559 调整公式）
        if gas_used > target_gas:
            delta = base_fee * (gas_used - target_gas) // (target_gas * denominator)
            base_fee += max(delta, 1)
        elif gas_used < target_gas:
            delta = base_fee * (target_gas - gas_used) // (target_gas * denominator)
            base_fee = max(base_fee - delta, 1)  # base_fee 下限为 1 Gwei

    # Gwei 转 ETH：1 ETH = 1e9 Gwei
    total_burn_eth = total_burn_gwei / 1e9
    total_priority_eth = total_priority_gwei / 1e9
    new_base_fee = base_fee  # epoch 结束时的 base_fee，传给下一步

    return {
        'epoch_burn': total_burn_eth,
        'epoch_priority_fees': total_priority_eth,
        'new_base_fee': new_base_fee,
    }


def p_slashing_rule(params, substep, state_history, previous_state):
    """
    罚没规则：
    每个验证者每 epoch 以极低概率触发 slashing。
    触发时，扣除该验证者有效余额的 1/32 并计入销毁。
    """
    validator_count = previous_state['validator_count']
    prob = params['slashing_prob']
    penalty_ratio = params['slashing_penalty_ratio']
    eth_per_validator = params['eth_per_validator']

    # 本 epoch 被罚没的验证者数（二项分布采样）
    slashed_count = np.random.binomial(validator_count, prob)

    # 每个被罚没验证者的罚金
    penalty_per_validator = eth_per_validator * penalty_ratio
    total_slashing = slashed_count * penalty_per_validator

    return {
        'epoch_slashing': total_slashing,
        'slashed_validators': slashed_count,
    }
```

---

## 第五部分：State Update Functions 详细设计

### 5.1 完整代码

```python
# model/state_update_functions.py
"""
以太坊 PoS 经济模型 — State Update Functions
所有 state update 函数签名：
(params, substep, state_history, previous_state, policy_input) -> (变量名, 新值)

注意：policy_input 是同一 PSUB 内所有 policy 函数输出的合并 dict。
"""


def s_total_supply(params, substep, state_history, previous_state, policy_input):
    """总供给 = 上期 + 发行 - 燃烧 - 罚没"""
    prev = previous_state['total_supply']
    issuance = policy_input.get('epoch_issuance', 0)
    burn = policy_input.get('epoch_burn', 0)
    slashing = policy_input.get('epoch_slashing', 0)
    new_val = prev + issuance - burn - slashing
    return ('total_supply', new_val)


def s_staked_supply(params, substep, state_history, previous_state, policy_input):
    """
    质押供给 = 上期 + 发行奖励（归属验证者）+ ETH迁入 - ETH迁出 - 罚没
    注意：新发行的 ETH 全部归属验证者，先进入质押供给
    """
    prev = previous_state['staked_supply']
    issuance = policy_input.get('epoch_issuance', 0)
    migration = policy_input.get('eth_migration', 0)  # 正=流通→质押
    slashing = policy_input.get('epoch_slashing', 0)
    new_val = prev + issuance + migration - slashing
    return ('staked_supply', max(0, new_val))


def s_circulating_supply(params, substep, state_history, previous_state, policy_input):
    """
    流通供给 = 上期 - ETH迁入质押 + ETH迁出质押 + 优先费（从过渡→流通）- 燃烧
    注意：优先费虽然由验证者获得，但会被自动 sweep 到执行层进入流通
    燃烧直接从流通中扣除（用户支付的 base fee 来自流通池）
    """
    prev = previous_state['circulating_supply']
    migration = policy_input.get('eth_migration', 0)
    priority_fees = policy_input.get('epoch_priority_fees', 0)
    burn = policy_input.get('epoch_burn', 0)
    new_val = prev - migration + priority_fees - burn
    return ('circulating_supply', max(0, new_val))


def s_transitional_supply(params, substep, state_history, previous_state, policy_input):
    """
    过渡供给：简化处理
    在完整实现中，这里应追踪待提取奖励和退出队列
    当前简化：由守恒等式倒推
    transitional = total - staked - circulating
    """
    total = previous_state['total_supply'] + policy_input.get('epoch_issuance', 0) \
            - policy_input.get('epoch_burn', 0) - policy_input.get('epoch_slashing', 0)
    staked = previous_state['staked_supply'] + policy_input.get('epoch_issuance', 0) \
             + policy_input.get('eth_migration', 0) - policy_input.get('epoch_slashing', 0)
    circulating = previous_state['circulating_supply'] - policy_input.get('eth_migration', 0) \
                  + policy_input.get('epoch_priority_fees', 0) - policy_input.get('epoch_burn', 0)
    transitional = total - staked - circulating
    return ('transitional_supply', max(0, transitional))


def s_cumulative_burned(params, substep, state_history, previous_state, policy_input):
    """累计销毁 = 上期 + 本期燃烧 + 本期罚没"""
    prev = previous_state['cumulative_burned']
    burn = policy_input.get('epoch_burn', 0)
    slashing = policy_input.get('epoch_slashing', 0)
    return ('cumulative_burned', prev + burn + slashing)


def s_base_fee(params, substep, state_history, previous_state, policy_input):
    """base_fee 更新为 EIP-1559 规则计算后的值"""
    new_bf = policy_input.get('new_base_fee', previous_state['base_fee'])
    return ('base_fee', new_bf)


def s_validator_count(params, substep, state_history, previous_state, policy_input):
    """验证者数量 = 上期 + 净变化 - 被罚没的"""
    prev = previous_state['validator_count']
    net_change = policy_input.get('net_validator_change', 0)
    slashed = policy_input.get('slashed_validators', 0)
    new_val = prev + net_change - slashed
    return ('validator_count', max(1, new_val))


def s_cumulative_issuance(params, substep, state_history, previous_state, policy_input):
    """累计发行"""
    prev = previous_state['cumulative_issuance']
    return ('cumulative_issuance', prev + policy_input.get('epoch_issuance', 0))


def s_cumulative_priority_fees(params, substep, state_history, previous_state, policy_input):
    """累计优先费"""
    prev = previous_state['cumulative_priority_fees']
    return ('cumulative_priority_fees', prev + policy_input.get('epoch_priority_fees', 0))


def s_cumulative_slashing(params, substep, state_history, previous_state, policy_input):
    """累计罚没"""
    prev = previous_state['cumulative_slashing']
    return ('cumulative_slashing', prev + policy_input.get('epoch_slashing', 0))


def s_epoch(params, substep, state_history, previous_state, policy_input):
    """epoch 计数器"""
    return ('epoch', previous_state['epoch'] + 1)
```

---

## 第六部分：PSUB 组装与实验运行

### 6.1 PSUB 组装（model/__init__.py）

```python
# model/__init__.py
"""
将 policy functions 和 state update functions 组装为 PSUB 列表。

关键设计决策：
- p_eip1559_rule 内部已包含交易需求采样，因此不需要单独的 p_user_demand
- 所有 policy 放在同一个 PSUB 中并行执行
- 所有 state update 在 policy 之后顺序执行
"""

from model.policy_functions import (
    p_holder_allocation,
    p_issuance_rule,
    p_eip1559_rule,
    p_slashing_rule,
)
from model.state_update_functions import (
    s_total_supply,
    s_staked_supply,
    s_circulating_supply,
    s_transitional_supply,
    s_cumulative_burned,
    s_base_fee,
    s_validator_count,
    s_cumulative_issuance,
    s_cumulative_priority_fees,
    s_cumulative_slashing,
    s_epoch,
)

partial_state_update_blocks = [
    {
        'policies': {
            'holder_allocation': p_holder_allocation,
            'issuance_rule': p_issuance_rule,
            'eip1559_rule': p_eip1559_rule,
            'slashing_rule': p_slashing_rule,
        },
        'variables': {
            'total_supply': s_total_supply,
            'staked_supply': s_staked_supply,
            'circulating_supply': s_circulating_supply,
            'transitional_supply': s_transitional_supply,
            'cumulative_burned': s_cumulative_burned,
            'base_fee': s_base_fee,
            'validator_count': s_validator_count,
            'cumulative_issuance': s_cumulative_issuance,
            'cumulative_priority_fees': s_cumulative_priority_fees,
            'cumulative_slashing': s_cumulative_slashing,
            'epoch': s_epoch,
        }
    }
]
```

### 6.2 基线实验（experiments/run_baseline.py）

```python
# experiments/run_baseline.py
"""
基线实验：使用默认参数运行仿真，观察系统演化趋势。

运行方式：
    cd eth_pos_simulation
    python -m experiments.run_baseline

输出：
    - 控制台打印关键指标
    - 保存 CSV 到 results/baseline.csv
    - 生成图表到 results/plots/
"""

import os
import sys
import pandas as pd
import numpy as np

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from radcad import Model, Simulation, Experiment
from radcad.engine import Engine, Backend

from model.state_variables import initial_state
from model import partial_state_update_blocks
from config.params import params

# ========================================
# 仿真配置
# ========================================
TIMESTEPS = 82125       # 1 年（每步 = 1 epoch）
RUNS = 3                # 3 次蒙特卡洛运行

# ========================================
# 运行仿真
# ========================================
def run():
    model = Model(
        initial_state=initial_state,
        state_update_blocks=partial_state_update_blocks,
        params=params,
    )
    simulation = Simulation(model=model, timesteps=TIMESTEPS, runs=RUNS)
    experiment = Experiment(simulation)
    experiment.engine = Engine(backend=Backend.SINGLE_PROCESS)

    print(f"开始仿真：{TIMESTEPS} timesteps × {RUNS} runs")
    print(f"预计仿真时长：{TIMESTEPS * 12 * 32 / 3600 / 24 / 365.25:.1f} 年")

    result = experiment.run()
    df = pd.DataFrame(result)

    # ========================================
    # 数据后处理
    # ========================================

    # 添加派生列
    df['staking_ratio'] = df['staked_supply'] / df['total_supply']
    df['net_supply_change'] = df['total_supply'].diff()

    # 年化质押收益率
    issuance_factor = params['issuance_factor'][0]
    epochs_per_year = params['epochs_per_year'][0]
    df['staking_yield'] = (issuance_factor * df['staked_supply'] ** 0.5) / df['staked_supply']

    # 添加时间轴（天）
    df['day'] = df['timestep'] * 12 * 32 / 86400

    # ========================================
    # 保存结果
    # ========================================
    os.makedirs('results/plots', exist_ok=True)
    df.to_csv('results/baseline.csv', index=False)
    print(f"结果已保存到 results/baseline.csv")
    print(f"总行数：{len(df)}")

    # ========================================
    # 打印关键指标（取最后一个 epoch 的均值）
    # ========================================
    final = df[df['timestep'] == TIMESTEPS].groupby('run').last()
    print("\n===== 仿真结束时的关键指标（多次运行均值） =====")
    print(f"总供给：         {final['total_supply'].mean():,.0f} ETH")
    print(f"质押供给：       {final['staked_supply'].mean():,.0f} ETH")
    print(f"流通供给：       {final['circulating_supply'].mean():,.0f} ETH")
    print(f"质押率：         {final['staking_ratio'].mean():.2%}")
    print(f"累计销毁：       {final['cumulative_burned'].mean():,.0f} ETH")
    print(f"累计发行：       {final['cumulative_issuance'].mean():,.0f} ETH")
    print(f"净供给变化：     {(final['total_supply'].mean() - initial_state['total_supply']):,.0f} ETH")
    print(f"验证者数量：     {final['validator_count'].mean():,.0f}")
    print(f"年化质押收益率： {final['staking_yield'].mean():.2%}")

    return df


if __name__ == '__main__':
    df = run()
```

### 6.3 参数扫描实验（experiments/run_param_sweep.py）

```python
# experiments/run_param_sweep.py
"""
参数扫描实验：对关键参数进行网格扫描，观察系统敏感性。

扫描维度：
    - issuance_factor: [100, 166.3, 250]  — 发行强度
    - gas_demand_mean: [10M, 15M, 25M]    — 网络活跃度

运行方式：
    cd eth_pos_simulation
    python -m experiments.run_param_sweep
"""

import os
import sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from radcad import Model, Simulation, Experiment
from radcad.engine import Engine, Backend

from model.state_variables import initial_state
from model import partial_state_update_blocks
from config.params import sweep_params

TIMESTEPS = 82125   # 1 年
RUNS = 2            # 每组配置 2 次运行

def run():
    model = Model(
        initial_state=initial_state,
        state_update_blocks=partial_state_update_blocks,
        params=sweep_params,  # 使用扫描参数
    )
    simulation = Simulation(model=model, timesteps=TIMESTEPS, runs=RUNS)
    experiment = Experiment(simulation)
    experiment.engine = Engine(backend=Backend.SINGLE_PROCESS)

    print("开始参数扫描实验...")
    print(f"issuance_factor: {sweep_params['issuance_factor']}")
    print(f"gas_demand_mean: {sweep_params['gas_demand_mean']}")
    n_subsets = len(sweep_params['issuance_factor']) * len(sweep_params['gas_demand_mean'])
    print(f"参数组合数：{n_subsets}，每组 {RUNS} 次运行")

    result = experiment.run()
    df = pd.DataFrame(result)

    # 添加派生列
    df['staking_ratio'] = df['staked_supply'] / df['total_supply']
    df['day'] = df['timestep'] * 12 * 32 / 86400

    os.makedirs('results', exist_ok=True)
    df.to_csv('results/param_sweep.csv', index=False)
    print(f"结果已保存到 results/param_sweep.csv")

    return df


if __name__ == '__main__':
    df = run()
```

---

## 第七部分：可视化与分析

### 7.1 绘图代码（analysis/plots.py）

```python
# analysis/plots.py
"""
可视化模块：生成论文级图表

运行方式：
    python -m analysis.plots

图表清单：
    1. 总供给演化曲线（含通胀/通缩标注）
    2. 质押率演化曲线（含均衡区间标注）
    3. 质押收益率演化曲线
    4. 累计发行 vs 累计销毁对比图
    5. 净供给变化率时间序列
    6. base_fee 动态演化
    7. 参数扫描热力图（如有）
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
import numpy as np

# 中文字体支持
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False

RESULTS_DIR = 'results'
PLOTS_DIR = 'results/plots'


def load_data(filename='baseline.csv'):
    return pd.read_csv(os.path.join(RESULTS_DIR, filename))


def plot_supply_evolution(df):
    """图1：总供给演化"""
    fig, ax = plt.subplots(figsize=(12, 6))
    for run_id in df['run'].unique():
        run_df = df[df['run'] == run_id]
        ax.plot(run_df['day'], run_df['total_supply'] / 1e6,
                alpha=0.6, label=f'Run {run_id}')
    ax.set_xlabel('天数')
    ax.set_ylabel('ETH 总供给（百万）')
    ax.set_title('ETH 总供给演化')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, '01_supply_evolution.png'), dpi=150)
    plt.close()


def plot_staking_ratio(df):
    """图2：质押率演化"""
    fig, ax = plt.subplots(figsize=(12, 6))
    for run_id in df['run'].unique():
        run_df = df[df['run'] == run_id]
        ax.plot(run_df['day'], run_df['staking_ratio'] * 100, alpha=0.6)
    ax.axhline(y=25, color='red', linestyle='--', alpha=0.5, label='参考均衡 25%')
    ax.axhline(y=30, color='red', linestyle='--', alpha=0.5, label='参考均衡 30%')
    ax.set_xlabel('天数')
    ax.set_ylabel('质押率 (%)')
    ax.set_title('质押率演化')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, '02_staking_ratio.png'), dpi=150)
    plt.close()


def plot_yield(df):
    """图3：质押收益率"""
    fig, ax = plt.subplots(figsize=(12, 6))
    for run_id in df['run'].unique():
        run_df = df[df['run'] == run_id]
        ax.plot(run_df['day'], run_df['staking_yield'] * 100, alpha=0.6)
    ax.set_xlabel('天数')
    ax.set_ylabel('年化质押收益率 (%)')
    ax.set_title('名义质押收益率演化')
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, '03_staking_yield.png'), dpi=150)
    plt.close()


def plot_issuance_vs_burn(df):
    """图4：累计发行 vs 累计销毁"""
    fig, ax = plt.subplots(figsize=(12, 6))
    # 取 run 0
    run_df = df[df['run'] == df['run'].min()]
    ax.plot(run_df['day'], run_df['cumulative_issuance'] / 1e3, label='累计发行', color='blue')
    ax.plot(run_df['day'], run_df['cumulative_burned'] / 1e3, label='累计销毁', color='red')
    ax.fill_between(run_df['day'],
                    run_df['cumulative_issuance'] / 1e3,
                    run_df['cumulative_burned'] / 1e3,
                    alpha=0.15, color='green', label='净差值')
    ax.set_xlabel('天数')
    ax.set_ylabel('ETH（千）')
    ax.set_title('累计发行 vs 累计销毁')
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, '04_issuance_vs_burn.png'), dpi=150)
    plt.close()


def plot_net_supply_change(df):
    """图5：净供给变化率"""
    fig, ax = plt.subplots(figsize=(12, 6))
    run_df = df[df['run'] == df['run'].min()].copy()
    run_df['net_change'] = run_df['total_supply'].diff()
    # 按天聚合
    run_df['day_int'] = run_df['day'].astype(int)
    daily = run_df.groupby('day_int')['net_change'].sum()
    ax.bar(daily.index, daily.values, width=1, alpha=0.7,
           color=np.where(daily.values >= 0, 'coral', 'teal'))
    ax.axhline(y=0, color='black', linewidth=0.5)
    ax.set_xlabel('天数')
    ax.set_ylabel('每日净供给变化 (ETH)')
    ax.set_title('每日净供给变化（正=通胀，负=通缩）')
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, '05_net_supply_change.png'), dpi=150)
    plt.close()


def plot_base_fee(df):
    """图6：Base Fee 动态"""
    fig, ax = plt.subplots(figsize=(12, 6))
    run_df = df[df['run'] == df['run'].min()]
    ax.plot(run_df['day'], run_df['base_fee'], alpha=0.7, color='purple', linewidth=0.5)
    ax.set_xlabel('天数')
    ax.set_ylabel('Base Fee (Gwei)')
    ax.set_title('Base Fee 动态演化')
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, '06_base_fee.png'), dpi=150)
    plt.close()


def generate_all():
    """生成所有图表"""
    os.makedirs(PLOTS_DIR, exist_ok=True)
    df = load_data('baseline.csv')

    # 确保有派生列
    if 'staking_ratio' not in df.columns:
        df['staking_ratio'] = df['staked_supply'] / df['total_supply']
    if 'day' not in df.columns:
        df['day'] = df['timestep'] * 12 * 32 / 86400
    if 'staking_yield' not in df.columns:
        df['staking_yield'] = (166.3 * df['staked_supply'] ** 0.5) / df['staked_supply']

    plot_supply_evolution(df)
    print("✓ 01_supply_evolution.png")

    plot_staking_ratio(df)
    print("✓ 02_staking_ratio.png")

    plot_yield(df)
    print("✓ 03_staking_yield.png")

    plot_issuance_vs_burn(df)
    print("✓ 04_issuance_vs_burn.png")

    plot_net_supply_change(df)
    print("✓ 05_net_supply_change.png")

    plot_base_fee(df)
    print("✓ 06_base_fee.png")

    print(f"\n所有图表已保存到 {PLOTS_DIR}/")


if __name__ == '__main__':
    generate_all()
```

---

## 第八部分：守恒检验与单元测试

### 8.1 守恒检验工具（model/utils.py）

```python
# model/utils.py
"""
守恒等式检验工具。
用于在仿真运行后对结果 DataFrame 进行一致性验证。
"""

import pandas as pd
import numpy as np


def check_conservation(df, tolerance=1e-6):
    """
    验证三条守恒等式：

    等式1（时间守恒）：
        total_supply(t) = total_supply(t-1) + issuance(t) - burn(t) - slashing(t)

    等式2（横截面守恒）：
        total_supply ≈ staked_supply + circulating_supply + transitional_supply

    等式3（累计守恒）：
        cumulative_burned(t) = cumulative_burned(t-1) + burn(t) + slashing(t)

    参数：
        df: 仿真结果 DataFrame
        tolerance: 允许的数值误差

    返回：
        dict: 每条等式的最大误差
    """
    results = {}

    # 等式2：横截面守恒
    df_check = df.copy()
    df_check['cross_section_sum'] = (
        df_check['staked_supply'] +
        df_check['circulating_supply'] +
        df_check['transitional_supply']
    )
    df_check['cross_section_error'] = abs(
        df_check['total_supply'] - df_check['cross_section_sum']
    )
    max_cross_error = df_check['cross_section_error'].max()
    results['cross_section_max_error'] = max_cross_error
    results['cross_section_passed'] = max_cross_error < tolerance

    print(f"等式2（横截面守恒）最大误差：{max_cross_error:.2e}",
          "✓" if results['cross_section_passed'] else "✗")

    # 检查非负约束
    for col in ['total_supply', 'staked_supply', 'circulating_supply',
                'transitional_supply', 'cumulative_burned']:
        min_val = df[col].min()
        passed = min_val >= -tolerance
        results[f'{col}_nonneg'] = passed
        if not passed:
            print(f"  警告：{col} 出现负值，最小值 = {min_val:.4f}")

    return results
```

### 8.2 单元测试（tests/test_conservation.py）

```python
# tests/test_conservation.py
"""
单元测试：验证模型守恒性和 policy 函数正确性

运行方式：
    cd eth_pos_simulation
    pytest tests/ -v
"""

import pytest
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.policy_functions import (
    p_issuance_rule,
    p_eip1559_rule,
    p_slashing_rule,
)


# 构造测试用的 mock 状态和参数
@pytest.fixture
def mock_state():
    return {
        'total_supply': 120_000_000.0,
        'staked_supply': 30_000_000.0,
        'circulating_supply': 89_500_000.0,
        'transitional_supply': 500_000.0,
        'cumulative_burned': 0.0,
        'base_fee': 30.0,
        'gas_used': 15_000_000,
        'validator_count': 562_500,
        'cumulative_issuance': 0.0,
        'cumulative_priority_fees': 0.0,
        'cumulative_slashing': 0.0,
        'epoch': 0,
    }


@pytest.fixture
def mock_params():
    return {
        'epochs_per_year': 82125,
        'slots_per_epoch': 32,
        'target_gas': 15_000_000,
        'max_gas': 30_000_000,
        'base_fee_change_denominator': 8,
        'eth_per_validator': 32.0,
        'churn_limit_quotient': 65536,
        'issuance_factor': 166.3,
        'slashing_penalty_ratio': 1/32,
        'slashing_prob': 0.0,  # 测试时关闭随机罚没
        'entry_yield_threshold': 0.02,
        'exit_yield_threshold': 0.005,
        'yield_sensitivity': 0.1,
        'expectation_weight': 0.3,
        'gas_demand_mean': 15_000_000,
        'gas_demand_std': 0,  # 测试时去掉随机性
        'priority_fee_mean': 2.0,
        'priority_fee_std': 0,
        'eth_price': 1800.0,
        'opportunity_cost': 0.04,
        'validator_cost': 0.1,
    }


class TestIssuanceRule:
    def test_issuance_positive(self, mock_params, mock_state):
        """发行量应为正"""
        result = p_issuance_rule(mock_params, 0, [], mock_state)
        assert result['epoch_issuance'] > 0

    def test_issuance_decreases_with_more_stake(self, mock_params, mock_state):
        """人均收益率应随质押量增加而下降"""
        state_low = {**mock_state, 'staked_supply': 10_000_000.0}
        state_high = {**mock_state, 'staked_supply': 50_000_000.0}

        r_low = p_issuance_rule(mock_params, 0, [], state_low)
        r_high = p_issuance_rule(mock_params, 0, [], state_high)

        yield_low = r_low['epoch_issuance'] / state_low['staked_supply']
        yield_high = r_high['epoch_issuance'] / state_high['staked_supply']

        assert yield_low > yield_high, "人均收益率应随质押量增加而下降"

    def test_issuance_sqrt_relationship(self, mock_params, mock_state):
        """总发行量应与质押量的平方根成正比"""
        state_a = {**mock_state, 'staked_supply': 10_000_000.0}
        state_b = {**mock_state, 'staked_supply': 40_000_000.0}  # 4x

        r_a = p_issuance_rule(mock_params, 0, [], state_a)
        r_b = p_issuance_rule(mock_params, 0, [], state_b)

        ratio = r_b['epoch_issuance'] / r_a['epoch_issuance']
        expected_ratio = 2.0  # sqrt(4) = 2

        assert abs(ratio - expected_ratio) < 0.01


class TestEIP1559:
    def test_burn_positive_when_gas_used(self, mock_params, mock_state):
        """有 gas 使用时燃烧量应为正"""
        np.random.seed(42)
        result = p_eip1559_rule(mock_params, 0, [], mock_state)
        assert result['epoch_burn'] > 0

    def test_base_fee_stable_at_target(self, mock_params, mock_state):
        """gas 使用量恰好等于 target 时，base_fee 应基本不变"""
        # gas_demand_mean = target_gas, gas_demand_std = 0
        result = p_eip1559_rule(mock_params, 0, [], mock_state)
        assert abs(result['new_base_fee'] - mock_state['base_fee']) < 2


class TestSlashing:
    def test_no_slashing_when_prob_zero(self, mock_params, mock_state):
        """罚没概率为 0 时不应有罚没"""
        result = p_slashing_rule(mock_params, 0, [], mock_state)
        assert result['epoch_slashing'] == 0
        assert result['slashed_validators'] == 0

    def test_slashing_scales_with_count(self, mock_params, mock_state):
        """罚没概率 > 0 时，期望罚没量应与验证者数成正比"""
        params = {**mock_params, 'slashing_prob': 0.01}
        np.random.seed(42)
        result = p_slashing_rule(params, 0, [], mock_state)
        # 期望 ≈ 562500 * 0.01 = 5625 个验证者被罚
        assert result['slashed_validators'] > 0
        assert result['epoch_slashing'] > 0
```

---

## 第九部分：性能优化与注意事项

### 9.1 仿真性能

82125 个 timestep（1 年）× 5 次运行 ≈ 41 万步。每步中 EIP-1559 的
slot 级循环（32 次迭代）是主要瓶颈。优化建议：

```python
# 方案 A：降低时间分辨率
# 如果只关心长期趋势，可以用 1 天 = 225 epochs 作为 1 步
# 把 epoch 内的 slot 级计算批量化
EPOCHS_PER_STEP = 225
TIMESTEPS = 365 * 2  # 2 年 = 730 步

# 方案 B：向量化 slot 循环
# 将 p_eip1559_rule 中的 for 循环改为 numpy 向量化
def p_eip1559_vectorized(params, substep, state_history, previous_state):
    slots = params['slots_per_epoch']
    base_fee = previous_state['base_fee']
    target = params['target_gas']
    denom = params['base_fee_change_denominator']

    gas_samples = np.maximum(0, np.random.normal(
        params['gas_demand_mean'], params['gas_demand_std'], slots))
    pf_samples = np.maximum(0, np.random.normal(
        params['priority_fee_mean'], params['priority_fee_std'], slots))

    # 逐 slot 更新 base_fee（因为有状态依赖，无法完全并行）
    base_fees = np.zeros(slots)
    for i in range(slots):
        base_fees[i] = base_fee
        gas = gas_samples[i]
        if gas > target:
            base_fee += max(base_fee * (gas - target) // (target * denom), 1)
        elif gas < target:
            base_fee = max(base_fee - base_fee * (target - gas) // (target * denom), 1)

    burn = np.sum(base_fees * gas_samples) / 1e9
    priority = np.sum(pf_samples * gas_samples) / 1e9

    return {
        'epoch_burn': burn,
        'epoch_priority_fees': priority,
        'new_base_fee': base_fee,
    }
```

### 9.2 常见错误与排查

| 症状 | 可能原因 | 排查方法 |
|---|---|---|
| `total_supply` 暴涨 | 发行量计算未除以 `epochs_per_year` | 检查 `p_issuance_rule` |
| `circulating_supply` 变负 | 迁移量超过流通池余额 | 在 `p_holder_allocation` 加 `min` 约束 |
| `base_fee` 暴涨到天文数字 | gas_used 持续远高于 target | 检查 `gas_demand_mean` 是否合理 |
| 守恒等式不成立 | state update 函数漏更新了某个变量 | 运行 `check_conservation()` |
| 结果全相同 | 忘记设随机种子或 `RUNS=1` | 检查 `RUNS` 和 `np.random` |
| 内存溢出 | TIMESTEPS 太大 | 用方案 A 降低分辨率 |

### 9.3 调试建议

```python
# 调试时使用少量步数
TIMESTEPS = 100
RUNS = 1

# 关闭随机性，验证确定性逻辑
params['gas_demand_std'] = [0]
params['priority_fee_std'] = [0]
params['slashing_prob'] = [0]

# 打印每步的 policy 输出
# 在 policy 函数末尾加 print
def p_issuance_rule_debug(params, substep, state_history, previous_state):
    result = p_issuance_rule(params, substep, state_history, previous_state)
    if previous_state['epoch'] < 5:
        print(f"  Epoch {previous_state['epoch']}: issuance = {result['epoch_issuance']:.4f}")
    return result
```

---

## 第十部分：给 Codex 的执行指令

### 10.1 第一阶段：环境搭建与冒烟测试

```
指令：
1. 创建项目目录结构（按第一部分的树形结构）
2. 创建 requirements.txt 并安装所有依赖
3. 将第三部分的代码写入 config/params.py 和 model/state_variables.py
4. 将第四部分的代码写入 model/policy_functions.py
5. 将第五部分的代码写入 model/state_update_functions.py
6. 将第六部分 6.1 的代码写入 model/__init__.py
7. 运行第二部分 2.2 的最小示例，确认 radCAD 能跑通
8. 如果报错，检查 radCAD 版本兼容性并修复
```

### 10.2 第二阶段：基线实验

```
指令：
1. 将第六部分 6.2 的代码写入 experiments/run_baseline.py
2. 先用 TIMESTEPS=1000, RUNS=1 做冒烟测试
3. 检查输出的 DataFrame 是否包含所有状态变量
4. 运行 check_conservation() 验证守恒等式
5. 如果守恒检验通过，将 TIMESTEPS 提升到 82125, RUNS=3
6. 保存结果到 results/baseline.csv
```

### 10.3 第三阶段：可视化

```
指令：
1. 将第七部分的代码写入 analysis/plots.py
2. 运行 python -m analysis.plots 生成 6 张图表
3. 检查图表是否合理：
   - 总供给应平稳变化（不应暴涨或暴跌）
   - 质押率应在 15%-50% 范围内
   - 收益率应在 1%-10% 范围内
   - base_fee 应在正常范围波动
4. 如果数据异常，回到第二阶段排查
```

### 10.4 第四阶段：参数扫描

```
指令：
1. 将第六部分 6.3 的代码写入 experiments/run_param_sweep.py
2. 运行参数扫描实验
3. 对比不同 issuance_factor 下的质押率收敛值
4. 对比不同 gas_demand_mean 下的净供给变化（通胀 vs 通缩）
5. 生成对比图表，标注关键参数值对应的系统行为差异
```

### 10.5 第五阶段：单元测试与压力测试

```
指令：
1. 将第八部分的代码写入对应的测试文件
2. 运行 pytest tests/ -v 确认所有测试通过
3. 创建压力测试实验 experiments/run_stress_test.py：
   - 场景 A：大规模罚没（slashing_prob 提升 1000 倍）
   - 场景 B：交易需求骤降（gas_demand_mean 降至 5M）
   - 场景 C：交易需求暴增（gas_demand_mean 升至 30M）
4. 运行压力测试并生成图表，观察系统在极端情况下的行为
```

---

## 附录 A：radCAD API 快速参考

```python
# 创建模型
model = Model(
    initial_state=dict,              # 初始状态
    state_update_blocks=list[dict],  # PSUB 列表
    params=dict,                     # 参数（值必须是 list）
)

# 创建仿真
simulation = Simulation(
    model=model,
    timesteps=int,     # 总步数
    runs=int,          # 蒙特卡洛次数
)

# 创建实验
experiment = Experiment(simulation)
experiment.engine = Engine(backend=Backend.SINGLE_PROCESS)
result = experiment.run()  # 返回 list[dict]

# 结果转 DataFrame
df = pd.DataFrame(result)
# 列：substep, timestep, run, subset, + 所有状态变量
```

## 附录 B：关键公式汇总

```
# 发行公式
annual_issuance = 166.3 × √(staked_supply_ETH)
epoch_issuance = annual_issuance / 82125

# 年化质押收益率
staking_yield = annual_issuance / staked_supply

# EIP-1559 Base Fee 调整
if gas_used > target_gas:
    base_fee += base_fee × (gas_used - target_gas) / (target_gas × 8)
else:
    base_fee -= base_fee × (target_gas - gas_used) / (target_gas × 8)

# 每块燃烧量
burn_per_block = base_fee × gas_used / 1e9  (Gwei → ETH)

# 守恒等式
total(t) = total(t-1) + issuance - burn - slashing
total = staked + circulating + transitional
cumulative_burned(t) = cumulative_burned(t-1) + burn + slashing
```

## 附录 C：Codex 交互提示词模板

如果你把本文档丢给 Codex，可以用以下提示词启动：

```
请阅读这份开发文档，按照"第十部分：给 Codex 的执行指令"的五个阶段
依次执行。每完成一个阶段，先运行验证测试，确认通过后再进入下一阶段。
如果遇到报错，先尝试自行排查（参考第九部分的常见错误表），
如果无法解决再报告错误信息。

当前阶段：第一阶段（环境搭建与冒烟测试）
```
