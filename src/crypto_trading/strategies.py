"""Multi-factor adaptive strategies per asset class (v132).

Enhancements over v131: ATR-based volatility adaptation for thresholds and scoring,
improved multi-horizon ROC, refined regime detection with ATR normalization,
stronger liquidity filters, improved adaptive regime weighting, expanded asset classes (meme).
Paper-only research system.
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any

def _rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / (loss + 1e-8)
    return 100 - (100 / (1 + rs))

def _macd_hist(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.Series:
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    return macd - signal_line

def _bb_percent_b(series: pd.Series, period: int = 20, std_dev: float = 2.0) -> pd.Series:
    ma = series.rolling(period).mean()
    std = series.rolling(period).std()
    upper = ma + std_dev * std
    lower = ma - std_dev * std
    return (series - lower) / (upper - lower + 1e-8)

def _donchian_percent(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 20) -> pd.Series:
    upper = high.rolling(period).max()
    lower = low.rolling(period).min()
    return (close - lower) / (upper - lower + 1e-8)

def _keltner_percent(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 20, mult: float = 2.0) -> pd.Series:
    ema = close.ewm(span=period, adjust=False).mean()
    atr = (high - low).rolling(period).mean()
    upper = ema + mult * atr
    lower = ema - mult * atr
    return (close - lower) / (upper - lower + 1e-8)

def _cci(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 20) -> pd.Series:
    tp = (high + low + close) / 3
    sma = tp.rolling(period).mean()
    mad = tp.rolling(period).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True)
    return (tp - sma) / (0.015 * mad + 1e-8)

def _stochastic(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    lowest_low = low.rolling(period).min()
    highest_high = high.rolling(period).max()
    return 100 * (close - lowest_low) / (highest_high - lowest_low + 1e-8)

def _williams_r(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> pd.Series:
    highest_high = high.rolling(period).max()
    lowest_low = low.rolling(period).min()
    return -100 * (highest_high - close) / (highest_high - lowest_low + 1e-8)

def _momentum(series: pd.Series, period: int = 10) -> pd.Series:
    return series - series.shift(period)

def _roc(series: pd.Series, period: int = 12) -> pd.Series:
    return (series - series.shift(period)) / (series.shift(period) + 1e-8) * 100

def _mfi(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, period: int = 14) -> pd.Series:
    typical = (high + low + close) / 3
    money_flow = typical * volume
    positive_flow = money_flow.where(typical > typical.shift(1), 0).rolling(period).sum()
    negative_flow = money_flow.where(typical < typical.shift(1), 0).rolling(period).sum()
    mfi = 100 - (100 / (1 + positive_flow / (negative_flow + 1e-8)))
    return mfi

def _cmf(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, period: int = 20) -> pd.Series:
    mfm = ((close - low) - (high - close)) / (high - low + 1e-8)
    mfv = mfm * volume
    return mfv.rolling(period).sum() / (volume.rolling(period).sum() + 1e-8)

def _obv_proxy(close: pd.Series, volume: pd.Series) -> pd.Series:
    direction = np.sign(close.diff().fillna(0))
    return (direction * volume).cumsum()

def _sar_proxy(high: pd.Series, low: pd.Series, close: pd.Series) -> float:
    if len(close) < 5:
        return 0.0
    recent_high = high.tail(10).max()
    recent_low = low.tail(10).min()
    mid = (recent_high + recent_low) / 2
    if close.iloc[-1] > mid * 1.002:
        return 1.0
    elif close.iloc[-1] < mid * 0.998:
        return -1.0
    return 0.0

def _supertrend_proxy(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 10, mult: float = 3.0) -> float:
    if len(close) < period + 5:
        return 0.0
    atr = (high - low).rolling(period).mean().iloc[-1] or 0.01
    hl2 = (high + low) / 2
    upper = hl2.iloc[-1] + mult * atr
    lower = hl2.iloc[-1] - mult * atr
    if close.iloc[-1] > upper:
        return 1.0
    elif close.iloc[-1] < lower:
        return -1.0
    return 0.0

def _adx_proxy(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> float:
    plus_dm = high.diff().clip(lower=0)
    minus_dm = (-low.diff()).clip(lower=0)
    tr = pd.concat([high - low, (high - close.shift()).abs(), (low - close.shift()).abs()], axis=1).max(axis=1)
    plus_di = 100 * (plus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-8))
    minus_di = 100 * (minus_dm.rolling(period).mean() / (tr.rolling(period).mean() + 1e-8))
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di + 1e-8)
    return float(dx.rolling(period).mean().iloc[-1] or 0)

def _ichimoku_proxy(high: pd.Series, low: pd.Series, close: pd.Series) -> float:
    if len(close) < 52:
        return 0.0
    tenkan = (high.rolling(9).max() + low.rolling(9).min()) / 2
    kijun = (high.rolling(26).max() + low.rolling(26).min()) / 2
    senkou_a = ((tenkan + kijun) / 2).shift(26)
    senkou_b = ((high.rolling(52).max() + low.rolling(52).min()) / 2).shift(26)
    cloud_top = max(senkou_a.iloc[-1], senkou_b.iloc[-1])
    cloud_bot = min(senkou_a.iloc[-1], senkou_b.iloc[-1])
    if close.iloc[-1] > cloud_top and tenkan.iloc[-1] > kijun.iloc[-1]:
        return 1.0
    elif close.iloc[-1] < cloud_bot and tenkan.iloc[-1] < kijun.iloc[-1]:
        return -1.0
    return 0.0

def _vwap_proxy(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series, period: int = 20) -> float:
    if len(close) < period:
        return 0.0
    typical = (high + low + close) / 3
    vwap = (typical * volume).rolling(period).sum() / (volume.rolling(period).sum() + 1e-8)
    return float((close.iloc[-1] - vwap.iloc[-1]) / (close.iloc[-1] + 1e-8))

def _heikin_ashi_proxy(open_: pd.Series, high: pd.Series, low: pd.Series, close: pd.Series) -> float:
    if len(close) < 5:
        return 0.0
    ha_close = (open_ + high + low + close) / 4
    ha_open = (open_.shift(1) + close.shift(1)) / 2
    ha_open = ha_open.fillna(ha_close)
    if ha_close.iloc[-1] > ha_open.iloc[-1] and ha_close.iloc[-1] > ha_close.iloc[-2]:
        return 1.0
    elif ha_close.iloc[-1] < ha_open.iloc[-1] and ha_close.iloc[-1] < ha_close.iloc[-2]:
        return -1.0
    return 0.0

def _volume_profile_proxy(close: pd.Series, volume: pd.Series, bins: int = 10) -> float:
    if len(close) < 20:
        return 0.5
    recent = close.tail(50)
    vol_recent = volume.tail(50)
    hist, edges = np.histogram(recent, bins=bins, weights=vol_recent)
    max_vol = hist.max()
    total = hist.sum() + 1e-8
    return float(max_vol / total)

def _hurst_proxy(series: pd.Series, lags: int = 20) -> float:
    """Simplified Hurst exponent proxy ( >0.5 trend, <0.5 mean-reversion)."""
    if len(series) < lags * 2:
        return 0.5
    lags_range = range(2, lags)
    tau = [np.std(np.subtract(series[lag:], series[:-lag])) for lag in lags_range]
    poly = np.polyfit(np.log(lags_range), np.log(tau), 1)
    return float(poly[0] * 2.0)  # approximate H

def _atr(high: pd.Series, low: pd.Series, close: pd.Series, period: int = 14) -> float:
    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)
    return float(tr.rolling(period).mean().iloc[-1] or 0.01)

def generate_signals(df: pd.DataFrame, asset_class: str = "major") -> List[Dict[str, Any]]:
    if len(df) < 50:
        return []
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]
    open_ = df.get("open", close.shift(1).fillna(close))
    atr = _atr(high, low, close)
    vol = close.pct_change().rolling(20).std().iloc[-1] or 0.02
    atr_norm = atr / (close.iloc[-1] + 1e-8)
    adaptive_thresh = max(1.5, min(3.0, 2.0 + (vol - 0.02) * 20 + atr_norm * 10))

    returns = close.pct_change().dropna().tail(30)
    if len(returns) > 5:
        hist, _ = np.histogram(returns, bins=8, density=True)
        hist = hist[hist > 0]
        entropy = -np.sum(hist * np.log(hist + 1e-8)) / np.log(len(hist) + 1e-8) if len(hist) > 1 else 0.5
    else:
        entropy = 0.5

    hurst = _hurst_proxy(close)
    rsi = _rsi(close).iloc[-1]
    macd_h = _macd_hist(close).iloc[-1]
    bb_b = _bb_percent_b(close).iloc[-1]
    donchian_b = _donchian_percent(high, low, close).iloc[-1]
    keltner_b = _keltner_percent(high, low, close).iloc[-1]
    cci = _cci(high, low, close).iloc[-1]
    stoch = _stochastic(high, low, close).iloc[-1]
    will_r = _williams_r(high, low, close).iloc[-1]
    mom = _momentum(close).iloc[-1]
    roc = _roc(close).iloc[-1]
    mfi = _mfi(high, low, close, volume).iloc[-1]
    cmf = _cmf(high, low, close, volume).iloc[-1]
    adx = _adx_proxy(high, low, close)
    sar_dir = _sar_proxy(high, low, close)
    st_dir = _supertrend_proxy(high, low, close)
    ichi_dir = _ichimoku_proxy(high, low, close)
    vwap_dev = _vwap_proxy(high, low, close, volume)
    ha_dir = _heikin_ashi_proxy(open_, high, low, close)
    vp_conc = _volume_profile_proxy(close, volume)
    ema9 = close.ewm(span=9).mean().iloc[-1]
    ema21 = close.ewm(span=21).mean().iloc[-1]
    ema50 = close.ewm(span=50).mean().iloc[-1]
    ema200 = close.ewm(span=200).mean().iloc[-1] if len(close) > 200 else close.ewm(span=100).mean().iloc[-1]
    trend = 1 if (ema9 > ema21 > ema50 > ema200) else (-1 if (ema9 < ema21 < ema50 < ema200) else 0)
    ema_short = close.ewm(span=5).mean().iloc[-1]
    ema_med = close.ewm(span=13).mean().iloc[-1]
    mtf_align = 1 if ema_short > ema_med else (-1 if ema_short < ema_med else 0)

    vol_delta = (volume.diff().fillna(0) * np.sign(close.diff().fillna(0))).rolling(10).mean().iloc[-1]
    vol_ma = volume.rolling(20).mean().iloc[-1] or 1
    vol_confirm = volume.iloc[-1] > vol_ma * 1.15
    obv = _obv_proxy(close, volume)
    obv_slope = obv.diff().rolling(10).mean().iloc[-1] or 0
    liquidity = df.get("liquidity_proxy", volume).iloc[-1] if "liquidity_proxy" in df.columns else vol_ma

    # Asset-class specific weighting + regime adaptation (expanded for meme)
    if asset_class in ("high_vol", "small_alt", "meme"):
        rsi_w, bb_w, macd_w, stoch_w, cci_w, don_w, kel_w, mom_w, mfi_w = 0.16, 0.10, 0.07, 0.14, 0.09, 0.10, 0.10, 0.10, 0.14
        thresh_mult = 1.32 if asset_class == "meme" else 1.28
    elif asset_class == "stable":
        rsi_w, bb_w, macd_w, stoch_w, cci_w, don_w, kel_w, mom_w, mfi_w = 0.10, 0.32, 0.07, 0.07, 0.04, 0.09, 0.11, 0.08, 0.12
        thresh_mult = 0.60
    elif asset_class == "perp":
        rsi_w, bb_w, macd_w, stoch_w, cci_w, don_w, kel_w, mom_w, mfi_w = 0.15, 0.11, 0.18, 0.09, 0.07, 0.09, 0.11, 0.10, 0.10
        thresh_mult = 1.04
    elif asset_class == "defi":
        rsi_w, bb_w, macd_w, stoch_w, cci_w, don_w, kel_w, mom_w, mfi_w = 0.13, 0.13, 0.14, 0.09, 0.07, 0.11, 0.11, 0.12, 0.10
        thresh_mult = 1.10
    else:
        rsi_w, bb_w, macd_w, stoch_w, cci_w, don_w, kel_w, mom_w, mfi_w = 0.15, 0.13, 0.15, 0.11, 0.07, 0.11, 0.11, 0.09, 0.08
        thresh_mult = 1.0

    # Regime boost incorporating Hurst (trending if H>0.55) and ATR
    alignment = (st_dir == trend) and (sar_dir == trend) and (ichi_dir == trend or ichi_dir == 0) and (ha_dir == trend or ha_dir == 0)
    mtf_boost = 0.85 if mtf_align == trend and abs(trend) == 1 else 1.0
    entropy_boost = 0.9 if entropy < 0.6 and abs(trend) == 1 else 1.0
    hurst_boost = 0.92 if (hurst > 0.55 and abs(trend) == 1) or (hurst < 0.45 and abs(trend) == 0) else 1.0
    atr_boost = 0.95 if atr_norm < 0.03 and abs(trend) == 1 else 1.0
    if abs(trend) == 1 and adx > 20 and vol_confirm and alignment and np.sign(obv_slope) == trend:
        thresh_mult *= 0.66 * mtf_boost * entropy_boost * hurst_boost * atr_boost
    elif adx < 14 or entropy > 0.85 or (hurst > 0.6 and abs(trend) == 0) or atr_norm > 0.08:
        thresh_mult *= 1.20

    score = (
        (50 - rsi) / 50 * rsi_w +
        (0.5 - bb_b) * 2 * bb_w +
        np.tanh(macd_h / (close.iloc[-1] * 0.001 + 1e-8)) * macd_w +
        (50 - stoch) / 50 * stoch_w +
        np.tanh(cci / 100) * cci_w +
        (0.5 - donchian_b) * 2 * don_w +
        (0.5 - keltner_b) * 2 * kel_w +
        np.tanh(mom / (close.iloc[-1] * 0.01 + 1e-8)) * mom_w +
        (50 - mfi) / 50 * mfi_w +
        np.tanh(cmf * 5) * 0.06 +
        np.tanh(roc / 5) * 0.05 +
        np.tanh(vol_delta / (vol_ma + 1e-8)) * 0.05 +
        np.tanh(obv_slope / (vol_ma + 1e-8)) * 0.06 +
        (adx / 50) * 0.07 * (1 if trend != 0 else 0.5) +
        st_dir * 0.05 +
        sar_dir * 0.04 +
        ichi_dir * 0.05 +
        np.tanh(vwap_dev * 50) * 0.06 +
        mtf_align * 0.04 +
        ha_dir * 0.04 +
        (vp_conc - 0.3) * 0.04 +
        (np.log1p(liquidity) / 20) * 0.04 if asset_class in ("defi", "meme") else 0 +
        np.tanh((0.02 - atr_norm) * 20) * 0.03
    ) * (1 if trend >= 0 else -1)

    signals = []
    last_close = float(close.iloc[-1])
    if score > adaptive_thresh * thresh_mult * 0.22:
        signals.append({
            "side": "buy",
            "asset_class": asset_class,
            "price": last_close,
            "score": float(score),
            "rsi": float(rsi),
            "mfi": float(mfi),
            "cmf": float(cmf),
            "roc": float(roc),
            "bb_percent_b": float(bb_b),
            "hurst": float(hurst),
            "entropy": float(entropy),
            "atr": float(atr),
            "adx_proxy": float(adx),
            "supertrend_dir": float(st_dir),
            "heikin_ashi_dir": float(ha_dir),
            "vol_confirm": bool(vol_confirm),
            "reason": "multi_factor_bullish_v132"
        })
    elif score < -adaptive_thresh * thresh_mult * 0.22:
        signals.append({
            "side": "sell",
            "asset_class": asset_class,
            "price": last_close,
            "score": float(score),
            "rsi": float(rsi),
            "mfi": float(mfi),
            "cmf": float(cmf),
            "roc": float(roc),
            "bb_percent_b": float(bb_b),
            "hurst": float(hurst),
            "entropy": float(entropy),
            "atr": float(atr),
            "adx_proxy": float(adx),
            "supertrend_dir": float(st_dir),
            "heikin_ashi_dir": float(ha_dir),
            "vol_confirm": bool(vol_confirm),
            "reason": "multi_factor_bearish_v132"
        })
    else:
        signals.append({
            "side": "hold",
            "asset_class": asset_class,
            "price": last_close,
            "score": float(score),
            "hurst": float(hurst),
            "entropy": float(entropy),
            "atr": float(atr),
            "reason": "neutral"
        })
    return signals
