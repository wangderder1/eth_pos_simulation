"""Command entry for running experiments, plots, and reports."""

from __future__ import annotations

import argparse
import os


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ethereum PoS economics simulation toolkit")
    subparsers = parser.add_subparsers(dest="command", required=True)

    baseline = subparsers.add_parser("baseline")
    baseline.add_argument("--timesteps", type=int, default=1000)
    baseline.add_argument("--runs", type=int, default=1)

    sweep = subparsers.add_parser("sweep")
    sweep.add_argument("--timesteps", type=int, default=2000)
    sweep.add_argument("--runs", type=int, default=2)

    stress = subparsers.add_parser("stress")
    stress.add_argument("--timesteps", type=int, default=2000)
    stress.add_argument("--runs", type=int, default=2)

    plots = subparsers.add_parser("plots")
    plots.add_argument("--file", default="baseline.csv")

    subparsers.add_parser("report")
    subparsers.add_parser("test")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    os.environ.setdefault("MPLCONFIGDIR", os.path.join(os.getcwd(), ".mplconfig"))

    if args.command == "baseline":
        from experiments.run_baseline import run

        run(timesteps=args.timesteps, runs=args.runs)
    elif args.command == "sweep":
        from experiments.run_param_sweep import run

        run(timesteps=args.timesteps, runs=args.runs)
    elif args.command == "stress":
        from experiments.run_stress_test import run_all

        run_all(timesteps=args.timesteps, runs=args.runs)
    elif args.command == "plots":
        from analysis.plots import generate_all

        generate_all(args.file)
    elif args.command == "report":
        from analysis.report import generate_report

        print(generate_report())
    elif args.command == "test":
        import pytest
        import sys

        sys.exit(pytest.main(["tests", "-q"]))


if __name__ == "__main__":
    main()
