# 以太坊 PoS 经济模型仿真项目

这是一个基于 `radCAD` 风格接口实现的以太坊 PoS 经济仿真项目，用于研究 The Merge 之后以太坊在“发行、燃烧、质押、流通、费用市场”共同作用下的动态变化。

项目当前已经包含：

- 基线实验
- 参数扫描实验
- 压力测试实验
- 自动生成图表
- 自动生成中文摘要报告
- 单元测试与守恒检验

## 项目目标

本项目希望回答几类核心问题：

- 在给定发行规则和 EIP-1559 燃烧规则下，总供给会如何变化
- 不同交易活跃度下，系统更偏通胀还是通缩
- 不同发行强度下，质押率会如何收敛
- 极端情景下，例如高需求或大规模 slashing，系统是否仍能保持守恒与稳定

## 目录结构

```text
以太坊/
├── config/
│   └── params.py
├── model/
│   ├── __init__.py
│   ├── policy_functions.py
│   ├── state_update_functions.py
│   ├── state_variables.py
│   └── utils.py
├── experiments/
│   ├── run_baseline.py
│   ├── run_param_sweep.py
│   └── run_stress_test.py
├── analysis/
│   ├── plots.py
│   ├── metrics.py
│   └── report.py
├── radcad/
│   ├── __init__.py
│   ├── core.py
│   └── engine.py
├── tests/
│   ├── test_conservation.py
│   └── test_policies.py
├── results/
├── main.py
├── requirements.txt
└── README.md
```

## 环境说明

当前机器上的 Python 版本是 `3.13`，官方 `radCAD` 在这个环境下存在兼容问题。为了保证项目可以继续开发和运行，仓库内提供了一个本地 `radcad` 兼容层，保留了以下接口形式：

- `Model`
- `Simulation`
- `Experiment`
- `Engine`
- `Backend`

这意味着：

- 你现在可以按 `radCAD` 的建模方式继续开发
- 如果后续切换到 Python `3.12` 或更低版本，可以再尝试替换回官方 `radCAD`

## 快速开始

如果虚拟环境已经创建完成，可以直接运行：

```powershell
.\.venv\Scripts\python.exe main.py test
.\.venv\Scripts\python.exe main.py baseline --timesteps 1000 --runs 1
.\.venv\Scripts\python.exe main.py sweep --timesteps 2000 --runs 2
.\.venv\Scripts\python.exe main.py stress --timesteps 2000 --runs 2
.\.venv\Scripts\python.exe main.py plots --file baseline.csv
.\.venv\Scripts\python.exe main.py plots --file param_sweep.csv
.\.venv\Scripts\python.exe main.py plots --file stress_test.csv
.\.venv\Scripts\python.exe main.py report
```

## 命令说明

### 1. 运行测试

```powershell
.\.venv\Scripts\python.exe main.py test
```

用途：

- 运行 policy 单元测试
- 运行守恒检验相关测试

### 2. 运行基线实验

```powershell
.\.venv\Scripts\python.exe main.py baseline --timesteps 1000 --runs 1
```

输出文件：

- `results/baseline.csv`

### 3. 运行参数扫描

```powershell
.\.venv\Scripts\python.exe main.py sweep --timesteps 2000 --runs 2
```

输出文件：

- `results/param_sweep.csv`

### 4. 运行压力测试

```powershell
.\.venv\Scripts\python.exe main.py stress --timesteps 2000 --runs 2
```

输出文件：

- `results/stress_test.csv`
- `results/high_demand.csv`
- `results/low_demand.csv`
- `results/mass_slashing.csv`

### 5. 生成图表

```powershell
.\.venv\Scripts\python.exe main.py plots --file baseline.csv
.\.venv\Scripts\python.exe main.py plots --file param_sweep.csv
.\.venv\Scripts\python.exe main.py plots --file stress_test.csv
```

### 6. 生成中文报告

```powershell
.\.venv\Scripts\python.exe main.py report
```

输出文件：

- `results/summary.md`

## 已生成图表

当前项目已经生成以下图表，保存在 `results/plots/`：

- `01_supply_evolution.png`
- `02_staking_ratio.png`
- `03_staking_yield.png`
- `04_issuance_vs_burn.png`
- `05_net_supply_change.png`
- `06_base_fee.png`
- `07_param_sweep_heatmap.png`
- `08_param_sweep_supply_scatter.png`
- `09_stress_scenarios.png`
- `10_stress_supply_paths.png`

## 图表含义

### 基线图

- `01_supply_evolution.png`
  用于观察总供给长期是偏通胀、偏通缩还是接近平衡

- `02_staking_ratio.png`
  用于观察质押比例是否稳定收敛，以及最终落在哪个区间

- `03_staking_yield.png`
  用于观察质押收益率是否平稳，以及收益激励是否足以支持更高质押率

- `04_issuance_vs_burn.png`
  用于比较累计发行与累计燃烧的相对强弱

- `05_net_supply_change.png`
  用于观察净供给日度变化，判断通缩/通胀是否持续

- `06_base_fee.png`
  用于观察费用市场的拥堵程度，以及 EIP-1559 燃烧压力

### 参数扫描图

- `07_param_sweep_heatmap.png`
  用于比较不同 `issuance_factor` 与 `gas_demand_mean` 组合下的最终质押率

- `08_param_sweep_supply_scatter.png`
  用于比较不同参数组合下的最终总供给水平

### 压力测试图

- `09_stress_scenarios.png`
  用于横向比较不同极端场景下的最终总供给与质押率

- `10_stress_supply_paths.png`
  用于观察不同压力场景的供给路径变化速度和趋势差异

## 当前结果摘要

基于目前已经实际运行出的数据：

- 基线场景下，最终总供给约 `120,131,774 ETH`
- 基线场景下，最终质押率约 `14.77%`
- 基线场景下，累计燃烧约 `76,786 ETH`
- 基线场景下，Base Fee 均值约 `111.87 Gwei`

参数扫描结果显示：

- 更高的 `issuance_factor` 会提高最终质押率
- 更高的 `gas_demand_mean` 会加强燃烧，压低净供给

压力测试结果显示：

- `high_demand` 场景下通缩压力最强
- `low_demand` 场景下费用最低，系统更接近温和通胀
- `mass_slashing` 对质押池的直接冲击大于对总供给的长期冲击

## 模型约束与说明

当前模型做了若干合理简化：

- 质押进入与退出使用收益阈值驱动，而不是更细的主体异质性模型
- EIP-1559 费用动态保留了核心机制，但加入了数值保护上限
- 燃烧量不会超过当期可支付的流通 ETH，以避免极端场景下出现不合理负供给

这意味着它更适合：

- 研究中长期趋势
- 做参数敏感性比较
- 做极端场景稳定性分析

而不适合直接当作主网精确复现器。

## 后续可扩展方向

如果继续开发，推荐优先做这些方向：

- 把质押者行为从单一阈值规则升级为更细的异质主体模型
- 引入 ETH 价格、MEV、LST 等额外外生变量
- 增加更长时间尺度的实验与更系统的校准
- 把图表和报告整理为论文式输出
- 在兼容环境下切换回官方 `radCAD`

## 相关输出文件

建议优先查看这些文件：

- [results/baseline.csv](C:/Users/Administrator.WIN-BFMVKH60MUO/Desktop/以太坊/results/baseline.csv)
- [results/param_sweep.csv](C:/Users/Administrator.WIN-BFMVKH60MUO/Desktop/以太坊/results/param_sweep.csv)
- [results/stress_test.csv](C:/Users/Administrator.WIN-BFMVKH60MUO/Desktop/以太坊/results/stress_test.csv)
- [results/summary.md](C:/Users/Administrator.WIN-BFMVKH60MUO/Desktop/以太坊/results/summary.md)

## 维护建议

每次调整参数或模型逻辑后，建议按这个顺序执行：

1. 先运行测试
2. 再跑基线实验
3. 检查守恒与数值区间是否合理
4. 再跑参数扫描和压力测试
5. 最后更新图表与报告
