# Trading Strategies (v132)

Paper-only multi-factor adaptive signals per asset class.

## Indicators Used
- RSI (14)
- MACD histogram
- Bollinger %B
- Donchian channel position (20)
- Supertrend proxy
- Enhanced Keltner channel position
- CCI (20)
- Stochastic (14)
- Williams %R (14)
- Momentum (10)
- Rate of Change (ROC, 12)
- Money Flow Index (MFI, 14) proxy
- Chaikin Money Flow (CMF, 20) proxy
- ADX proxy
- Parabolic SAR direction proxy
- OBV proxy / volume confirmation
- Ichimoku cloud proxy
- VWAP deviation proxy
- Heikin-Ashi direction proxy
- Volume profile / VPOC concentration stub
- Multi-horizon EMAs (9/21/50/200)
- Multi-timeframe alignment stub
- Returns entropy for regime weighting
- Hurst exponent proxy for trend vs mean-reversion
- ATR (Average True Range) for volatility adaptation
- Volume delta and confirmation
- Liquidity proxy (for DeFi/Meme)

## Asset Class Adaptation
Weights and thresholds adapt based on asset class (major, high_vol/small_alt/meme, stable, perp, defi) and detected regime (trend strength via ADX + multi-horizon + Supertrend/SAR/Ichimoku/Heikin-Ashi alignment + volume/OBV/MFI/CMF confirmation + multi-TF + entropy + Hurst + ATR-normalized vol).

## Risk Gates
Signals are subject to adaptive thresholds (scaled by ATR) and can be vetoed by anomaly detection (volatility spikes, residual extremes, autocorrelation, entropy extremes, Hurst extremes, ATR extremes, etc.). Circuit breakers protect against cascading issues.

## Output
Signals include side (buy/sell/hold), score, key indicator values (including MFI, CMF, ROC, Hurst, ATR), and reason. All paper-only; no execution.
