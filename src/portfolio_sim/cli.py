"""Command-line entry point."""
import argparse
from pathlib import Path

import pandas as pd

from portfolio_sim.backtest.engine import run_equal_weight
from portfolio_sim.config import load_config
from portfolio_sim.data.validation import audit_directory
from portfolio_sim.data.yahoo import download_history, load_history


def main() -> None:
    parser = argparse.ArgumentParser(prog="portfolio-sim")
    parser.add_argument("command", choices=["download", "audit", "backtest"])
    parser.add_argument("--config", default="config/default.yaml")
    parser.add_argument("--strategy", default="equal_weight", choices=["equal_weight"])
    parser.add_argument("--no-rebalance", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    tickers = config["portfolio"]["tickers"]

    if args.command == "download":
        download_history(
            tickers,
            config["data"]["start"],
            config["data"]["end"],
            config["data"]["raw_directory"],
            config["data"].get("normalized_directory"),
        )
        print(f"Downloaded {len(tickers)} ticker histories.")
        print(
            "Normalized Parquet snapshots written to "
            f"{config['data'].get('normalized_directory', 'data/normalized')}."
        )
    elif args.command == "audit":
        report = audit_directory(
            config["data"]["raw_directory"],
            config["data"].get("calendar", "XNYS"),
        )
        Path("reports").mkdir(exist_ok=True)
        report.to_csv("reports/yahoo_coverage_report.csv", index=False)
        print(report.to_string(index=False))
        print("Saved reports/yahoo_coverage_report.csv")
    elif args.command == "backtest":
        frames = []
        for ticker in tickers:
            path = Path(config["data"]["raw_directory"]) / f"{ticker}.csv"
            frame = load_history(ticker, config["data"]["raw_directory"])
            frames.append(frame["Adj Close"].rename(ticker))
        prices = pd.concat(frames, axis=1).dropna().sort_index()
        result, metrics = run_equal_weight(
            prices,
            config["portfolio"]["initial_capital"],
            config["backtest"]["transaction_cost_bps"],
            not args.no_rebalance,
        )
        Path("reports").mkdir(exist_ok=True)
        result.to_csv("reports/equal_weight_nav.csv")
        pd.Series(metrics).to_csv("reports/equal_weight_metrics.csv", header=["value"])
        print(pd.Series(metrics).to_string())


if __name__ == "__main__":
    main()
