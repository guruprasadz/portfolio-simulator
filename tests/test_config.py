from pathlib import Path

import pytest
import yaml

from portfolio_sim.config import load_config


def test_load_config_accepts_valid_configuration(tmp_path: Path) -> None:
    config = {
        "portfolio": {"initial_capital": 10_000_000, "tickers": ["SPY", "AGG"]}
    }
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")

    loaded = load_config(path)

    assert loaded["portfolio"]["initial_capital"] == 10_000_000
    assert loaded["portfolio"]["tickers"] == ["SPY", "AGG"]


@pytest.mark.parametrize(
    "portfolio",
    [
        {"initial_capital": 0, "tickers": ["SPY"]},
        {"initial_capital": -1, "tickers": ["SPY"]},
        {"initial_capital": 100, "tickers": []},
        {"initial_capital": 100, "tickers": ["SPY", "SPY"]},
    ],
)
def test_load_config_rejects_invalid_portfolio(tmp_path: Path, portfolio: dict) -> None:
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump({"portfolio": portfolio}), encoding="utf-8")

    with pytest.raises(ValueError):
        load_config(path)
