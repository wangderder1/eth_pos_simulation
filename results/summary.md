# 以太坊 PoS 仿真分析简报

## 基线实验
- 最终总供给均值：120,131,774.20 ETH
- 最终质押率均值：14.77%
- 最终累计销毁均值：76,786.39 ETH
- 最终 Base Fee 均值：111.87 Gwei
- 结论：基线场景下系统整体接近平衡，质押率约为 14.77%，Base Fee 均值约 111.87 Gwei。

## 参数扫描
- 最高质押率组合：issuance_factor=250.0, gas_demand_mean=25000000
- 最低总供给组合：issuance_factor=100.0, gas_demand_mean=25000000
- 结论：更高发行因子会抬升最终质押率，更高 gas 需求会通过更强燃烧降低净供给。

## 压力测试
- high_demand: 总供给 119,664,101.87 ETH, 质押率 14.61%, Base Fee 300.00 Gwei
- low_demand: 总供给 120,216,609.92 ETH, 质押率 14.55%, Base Fee 1.00 Gwei
- mass_slashing: 总供给 119,957,672.42 ETH, 质押率 14.54%, Base Fee 210.21 Gwei
- 结论：高需求场景最容易抬升费用并增强通缩压力；低需求场景下费用迅速回落；大规模 slashing 主要削弱质押池规模。
