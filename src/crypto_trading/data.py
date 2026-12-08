"""Synthetic data utilities for paper-only research (v132)."""
import pandas as pd
import numpy as np

def generate_synthetic_ohlcv(n: int = 200, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    close = 100 + np.cumsum(rng.normal(0, 1.2, n))
    high = close + rng.uniform(0.3, 1.8, n)
    low = close - rng.uniform(0.3, 1.8, n)
    volume = rng.uniform(800, 6000, n)
    open_ = close.shift(1).fillna(close)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume})
