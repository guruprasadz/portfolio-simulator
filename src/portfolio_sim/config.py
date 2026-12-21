"""Configuration loading and validation."""
from pathlib import Path
from typing import Any

import yaml


def load_config(path: str | Path = "config/default.yaml") -> dict[str, Any]:
    """Load YAML configuration and validate essential portfolio settings."""
    with Path(path).open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    portfolio = config["portfolio"]
    if portfolio["initial_capital"] <= 0:
        raise ValueError("initial_capital must be positive")
    if not portfolio["tickers"]:
        raise ValueError("At least one ticker is required")
    if len(set(portfolio["tickers"])) != len(portfolio["tickers"]):
        raise ValueError("Ticker list must not contain duplicates")
    return config
