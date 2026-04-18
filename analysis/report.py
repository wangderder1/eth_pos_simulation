"""Generate a concise Chinese markdown report from simulation outputs."""

from __future__ import annotations

import os

import pandas as pd

RESULTS_DIR = "results"


def _read(name: str) -> pd.DataFrame | None:
    path = os.path.join(RESULTS_DIR, name)
    if not os.path.exists(path):
        return None
    return pd.read_csv(path)


def _final_rows(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    return (
        df.sort_values(group_cols + ["timestep"])
        .groupby(group_cols, as_index=False, sort=False)
        .tail(1)
        .reset_index(drop=True)
    )


def _baseline_conclusion(final: pd.DataFrame) -> str:
    supply_ratio = final["total_supply"].mean() / 120_200_000.0
    staking_ratio = final["staking_ratio"].mean()
    base_fee = final["base_fee"].mean()
    if supply_ratio < 0.995:
        supply_desc = "呈现温和通缩"
    elif supply_ratio > 1.005:
        supply_desc = "呈现温和通胀"
    else:
        supply_desc = "整体接近平衡"
    return f"结论：基线场景下系统{supply_desc}，质押率约为 {staking_ratio:.2%}，Base Fee 均值约 {base_fee:.2f} Gwei。"


def generate_report() -> str:
    sections: list[str] = ["# 以太坊 PoS 仿真分析简报", ""]

    baseline = _read("baseline.csv")
    if baseline is not None:
        final = _final_rows(baseline, ["subset", "run"])
        sections.extend(
            [
                "## 基线实验",
                f"- 最终总供给均值：{final['total_supply'].mean():,.2f} ETH",
                f"- 最终质押率均值：{final['staking_ratio'].mean():.2%}",
                f"- 最终累计销毁均值：{final['cumulative_burned'].mean():,.2f} ETH",
                f"- 最终 Base Fee 均值：{final['base_fee'].mean():,.2f} Gwei",
                f"- {_baseline_conclusion(final)}",
                "",
            ]
        )

    sweep = _read("param_sweep.csv")
    if sweep is not None:
        final = _final_rows(sweep, ["subset", "run"])
        by_subset = (
            final.groupby(["issuance_factor_value", "gas_demand_mean_value"], as_index=False)[
                ["staking_ratio", "total_supply", "cumulative_burned", "base_fee"]
            ]
            .mean()
            .sort_values(["issuance_factor_value", "gas_demand_mean_value"])
        )
        best_staking = by_subset.sort_values("staking_ratio", ascending=False).iloc[0]
        lowest_supply = by_subset.sort_values("total_supply", ascending=True).iloc[0]
        sections.extend(
            [
                "## 参数扫描",
                f"- 最高质押率组合：issuance_factor={best_staking['issuance_factor_value']}, gas_demand_mean={int(best_staking['gas_demand_mean_value'])}",
                f"- 最低总供给组合：issuance_factor={lowest_supply['issuance_factor_value']}, gas_demand_mean={int(lowest_supply['gas_demand_mean_value'])}",
                "- 结论：更高发行因子会抬升最终质押率，更高 gas 需求会通过更强燃烧降低净供给。",
                "",
            ]
        )

    stress = _read("stress_test.csv")
    if stress is not None:
        final = _final_rows(stress, ["scenario", "run"])
        by_scenario = final.groupby("scenario", as_index=False)[["total_supply", "staking_ratio", "base_fee"]].mean()
        sections.extend(["## 压力测试"])
        for row in by_scenario.itertuples(index=False):
            sections.append(
                f"- {row.scenario}: 总供给 {row.total_supply:,.2f} ETH, 质押率 {row.staking_ratio:.2%}, Base Fee {row.base_fee:.2f} Gwei"
            )
        sections.extend(
            [
                "- 结论：高需求场景最容易抬升费用并增强通缩压力；低需求场景下费用迅速回落；大规模 slashing 主要削弱质押池规模。",
                "",
            ]
        )

    report = "\n".join(sections).strip() + "\n"
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "summary.md"), "w", encoding="utf-8") as f:
        f.write(report)
    return report


if __name__ == "__main__":
    print(generate_report())
