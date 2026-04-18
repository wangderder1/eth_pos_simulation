"""Visualization helpers for simulation outputs."""

from __future__ import annotations

import os

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

matplotlib.rcParams["font.sans-serif"] = ["SimHei", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False

RESULTS_DIR = "results"
PLOTS_DIR = os.path.join(RESULTS_DIR, "plots")


def load_data(filename: str = "baseline.csv") -> pd.DataFrame:
    return pd.read_csv(os.path.join(RESULTS_DIR, filename))


def plot_supply_evolution(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    for run_id in sorted(df["run"].unique()):
        run_df = df[df["run"] == run_id]
        ax.plot(run_df["day"], run_df["total_supply"] / 1e6, alpha=0.6, label=f"Run {run_id}")
    ax.set_xlabel("Days")
    ax.set_ylabel("Total supply (million ETH)")
    ax.set_title("ETH Total Supply Evolution")
    ax.grid(True, alpha=0.3)
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "01_supply_evolution.png"), dpi=150)
    plt.close(fig)


def plot_staking_ratio(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    for run_id in sorted(df["run"].unique()):
        run_df = df[df["run"] == run_id]
        ax.plot(run_df["day"], run_df["staking_ratio"] * 100, alpha=0.6)
    ax.axhspan(15, 50, color="#f4d35e", alpha=0.15)
    ax.set_xlabel("Days")
    ax.set_ylabel("Staking ratio (%)")
    ax.set_title("Staking Ratio Evolution")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "02_staking_ratio.png"), dpi=150)
    plt.close(fig)


def plot_yield(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    for run_id in sorted(df["run"].unique()):
        run_df = df[df["run"] == run_id]
        ax.plot(run_df["day"], run_df["staking_yield"] * 100, alpha=0.6)
    ax.set_xlabel("Days")
    ax.set_ylabel("Annual staking yield (%)")
    ax.set_title("Nominal Staking Yield")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "03_staking_yield.png"), dpi=150)
    plt.close(fig)


def plot_issuance_vs_burn(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    run_df = df[df["run"] == df["run"].min()]
    ax.plot(run_df["day"], run_df["cumulative_issuance"] / 1e3, label="Cumulative issuance", color="#3a86ff")
    ax.plot(run_df["day"], run_df["cumulative_burned"] / 1e3, label="Cumulative burned", color="#ef476f")
    ax.set_xlabel("Days")
    ax.set_ylabel("ETH (thousands)")
    ax.set_title("Issuance vs Burn")
    ax.grid(True, alpha=0.3)
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "04_issuance_vs_burn.png"), dpi=150)
    plt.close(fig)


def plot_net_supply_change(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    run_df = df[df["run"] == df["run"].min()].copy()
    run_df["net_change"] = run_df["total_supply"].diff()
    run_df["day_int"] = run_df["day"].astype(int)
    daily = run_df.groupby("day_int")["net_change"].sum()
    ax.bar(daily.index, daily.values, color=np.where(daily.values >= 0, "#ff7f51", "#2a9d8f"), width=1.0)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Days")
    ax.set_ylabel("Daily net supply change (ETH)")
    ax.set_title("Daily Net Supply Change")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "05_net_supply_change.png"), dpi=150)
    plt.close(fig)


def plot_base_fee(df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))
    run_df = df[df["run"] == df["run"].min()]
    ax.plot(run_df["day"], run_df["base_fee"], alpha=0.8, color="#264653", linewidth=0.8)
    ax.set_xlabel("Days")
    ax.set_ylabel("Base fee (Gwei)")
    ax.set_title("Base Fee Dynamics")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "06_base_fee.png"), dpi=150)
    plt.close(fig)


def plot_param_sweep_heatmap(df: pd.DataFrame) -> None:
    if "issuance_factor_value" not in df.columns or "gas_demand_mean_value" not in df.columns:
        return
    final = df.sort_values(["subset", "run", "timestep"]).groupby(["subset", "run"]).tail(1)
    heatmap_df = final.pivot_table(
        index="issuance_factor_value",
        columns="gas_demand_mean_value",
        values="staking_ratio",
        aggfunc="mean",
    )
    fig, ax = plt.subplots(figsize=(10, 6))
    sns.heatmap(heatmap_df, annot=True, fmt=".2%", cmap="YlGnBu", ax=ax)
    ax.set_title("Mean Final Staking Ratio")
    ax.set_xlabel("Gas demand mean")
    ax.set_ylabel("Issuance factor")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "07_param_sweep_heatmap.png"), dpi=150)
    plt.close(fig)


def plot_param_sweep_supply(df: pd.DataFrame) -> None:
    if "issuance_factor_value" not in df.columns:
        return
    final = df.sort_values(["subset", "run", "timestep"]).groupby(["subset", "run"]).tail(1)
    fig, ax = plt.subplots(figsize=(11, 6))
    sns.scatterplot(
        data=final,
        x="issuance_factor_value",
        y="total_supply",
        hue="gas_demand_mean_value",
        palette="viridis",
        s=90,
        ax=ax,
    )
    ax.set_title("Final Supply Across Parameter Sweep")
    ax.set_xlabel("Issuance factor")
    ax.set_ylabel("Final total supply (ETH)")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "08_param_sweep_supply_scatter.png"), dpi=150)
    plt.close(fig)


def plot_stress_scenarios(df: pd.DataFrame) -> None:
    if "scenario" not in df.columns:
        return
    final = df.sort_values(["scenario", "run", "timestep"]).groupby(["scenario", "run"]).tail(1)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    sns.barplot(data=final, x="scenario", y="total_supply", hue="scenario", legend=False, ax=axes[0], palette="Set2")
    axes[0].set_title("Stress Test Final Supply")
    axes[0].set_xlabel("")
    axes[0].set_ylabel("ETH")
    axes[0].tick_params(axis="x", rotation=15)
    sns.barplot(data=final, x="scenario", y="staking_ratio", hue="scenario", legend=False, ax=axes[1], palette="Set3")
    axes[1].set_title("Stress Test Final Staking Ratio")
    axes[1].set_xlabel("")
    axes[1].set_ylabel("Ratio")
    axes[1].tick_params(axis="x", rotation=15)
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "09_stress_scenarios.png"), dpi=150)
    plt.close(fig)


def plot_stress_paths(df: pd.DataFrame) -> None:
    if "scenario" not in df.columns:
        return
    fig, ax = plt.subplots(figsize=(12, 6))
    scenario_means = (
        df.groupby(["scenario", "timestep"], as_index=False)["total_supply"]
        .mean()
        .sort_values(["scenario", "timestep"])
    )
    for scenario, group in scenario_means.groupby("scenario"):
        ax.plot(group["timestep"], group["total_supply"], label=scenario)
    ax.set_title("Stress Test Supply Paths")
    ax.set_xlabel("Timestep")
    ax.set_ylabel("Total supply (ETH)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "10_stress_supply_paths.png"), dpi=150)
    plt.close(fig)


def generate_all(filename: str = "baseline.csv") -> None:
    os.makedirs(PLOTS_DIR, exist_ok=True)
    df = load_data(filename)
    if "staking_ratio" not in df.columns:
        df["staking_ratio"] = df["staked_supply"] / df["total_supply"]
    if "day" not in df.columns:
        df["day"] = df["timestep"] * 12 * 32 / 86400
    if "staking_yield" not in df.columns:
        df["staking_yield"] = (166.3 * df["staked_supply"].pow(0.5)) / df["staked_supply"].clip(lower=1.0)

    plot_supply_evolution(df)
    plot_staking_ratio(df)
    plot_yield(df)
    plot_issuance_vs_burn(df)
    plot_net_supply_change(df)
    plot_base_fee(df)

    if filename == "param_sweep.csv":
        plot_param_sweep_heatmap(df)
        plot_param_sweep_supply(df)
    if filename == "stress_test.csv":
        plot_stress_scenarios(df)
        plot_stress_paths(df)


if __name__ == "__main__":
    generate_all()
