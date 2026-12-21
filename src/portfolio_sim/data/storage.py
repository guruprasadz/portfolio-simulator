"""Typed persistence for normalized market-data snapshots."""
from __future__ import annotations

import json
from pathlib import Path

from portfolio_sim.data.schemas import MarketDataBundle


def _write_parquet_atomic(frame, destination: Path) -> None:
    """Write a Parquet file through a temporary path before publishing it."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    frame.to_parquet(temporary, engine="pyarrow", index=False)
    temporary.replace(destination)


def persist_bundle(
    bundle: MarketDataBundle,
    ticker: str,
    output_directory: str | Path,
) -> dict[str, Path]:
    """Persist bars and corporate actions under an immutable snapshot ID.

    The output layout is partition-friendly and never overwrites a different
    retrieval snapshot:
      snapshot_id=<id>/ticker=<symbol>/{bars,distributions,splits}.parquet
    """
    root = Path(output_directory) / f"snapshot_id={bundle.snapshot.snapshot_id}"
    ticker_directory = root / f"ticker={ticker.upper()}"
    paths = {
        "bars": ticker_directory / "bars.parquet",
        "distributions": ticker_directory / "distributions.parquet",
        "splits": ticker_directory / "splits.parquet",
        "metadata": root / "snapshot.json",
    }

    _write_parquet_atomic(bundle.bars, paths["bars"])
    _write_parquet_atomic(bundle.distributions, paths["distributions"])
    _write_parquet_atomic(bundle.splits, paths["splits"])

    if not paths["metadata"].exists():
        paths["metadata"].parent.mkdir(parents=True, exist_ok=True)
        temporary = paths["metadata"].with_name("snapshot.json.tmp")
        temporary.write_text(
            json.dumps(bundle.snapshot.to_dict(), indent=2, sort_keys=True),
            encoding="utf-8",
        )
        temporary.replace(paths["metadata"])
    return paths
