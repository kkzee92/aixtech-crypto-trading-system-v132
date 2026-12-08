"""CLI for paper-only demo (v132)."""
import argparse
import pandas as pd
import numpy as np
from .strategies import generate_signals
from .security import redact_secrets, validate_input

def generate_synthetic(n: int = 200, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    prices = 100 + np.cumsum(rng.normal(0, 1.5, n))
    high = prices + rng.uniform(0.5, 2.0, n)
    low = prices - rng.uniform(0.5, 2.0, n)
    volume = rng.uniform(1000, 5000, n)
    open_ = prices.shift(1).fillna(prices) if hasattr(prices, "shift") else prices
    return pd.DataFrame({"open": open_, "close": prices, "high": high, "low": low, "volume": volume})

def main():
    parser = argparse.ArgumentParser(description="Paper-only crypto trading info system demo (v132)")
    parser.add_argument("command", choices=["demo"], help="Command to run")
    parser.add_argument("--asset-class", default="major", help="Asset class: major, high_vol, stable, perp, defi, meme, etc.")
    args = parser.parse_args()

    if args.command == "demo":
        df = generate_synthetic()
        if not validate_input(df):
            print("Invalid input data")
            return
        signals = generate_signals(df, asset_class=args.asset_class)
        print(redact_secrets(str(signals)))

if __name__ == "__main__":
    main()
