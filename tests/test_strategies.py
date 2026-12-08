import pandas as pd
import numpy as np
from crypto_trading.strategies import generate_signals

def test_generate_signals_basic():
    rng = np.random.default_rng(42)
    n = 100
    close = 100 + np.cumsum(rng.normal(0, 1, n))
    df = pd.DataFrame({
        "open": close,
        "high": close + 1,
        "low": close - 1,
        "close": close,
        "volume": rng.uniform(1000, 5000, n)
    })
    signals = generate_signals(df, "major")
    assert len(signals) >= 1
    assert signals[0]["side"] in ("buy", "sell", "hold")
    assert "score" in signals[0]
    assert "hurst" in signals[0] or signals[0]["side"] == "hold"
    assert "atr" in signals[0] or signals[0]["side"] == "hold"

def test_asset_class_meme():
    rng = np.random.default_rng(43)
    n = 80
    close = 50 + np.cumsum(rng.normal(0, 2, n))
    df = pd.DataFrame({
        "open": close,
        "high": close + 2,
        "low": close - 2,
        "close": close,
        "volume": rng.uniform(500, 10000, n)
    })
    signals = generate_signals(df, "meme")
    assert len(signals) >= 1
