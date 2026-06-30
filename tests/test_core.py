"""
Network-free unit tests for the core, reusable functions.
合成データのみを使い、外部通信なしで「リーク防止・指標・IRR」を検証する。
"""
import numpy as np
import pandas as pd

import daytrade_ai as dt
import accumulate_10y as acc


def _synth(n=300, seed=0):
    idx = pd.date_range("2020-01-01", periods=n, freq="h", tz="UTC")
    rng = np.random.default_rng(seed)
    price = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    return pd.DataFrame(
        {"Open": price, "High": price * 1.005, "Low": price * 0.995,
         "Close": price, "Volume": rng.integers(1_000, 10_000, n)},
        index=idx,
    )


def test_rsi_bounds_and_monotonic():
    r = dt.rsi(pd.Series(np.linspace(1, 100, 200)), 14).dropna()
    assert (r >= 0).all() and (r <= 100).all()
    assert r.iloc[-1] > 99            # strictly rising series -> RSI ~ 100


def test_make_features_has_no_nan_and_binary_target():
    feat = dt.make_features(_synth())
    assert len(feat) > 0
    assert feat["target"].isin([0, 1]).all()
    assert not feat.isnull().any().any()


def test_target_is_next_bar_direction_no_lookahead():
    """target[t] must equal sign(close[t+1] > close[t]) — forward, not leaked."""
    df = _synth()
    feat = dt.make_features(df)
    close = df["Close"]
    for t in list(feat.index[:60]):
        loc = close.index.get_loc(t)
        expected = int(close.iloc[loc + 1] > close.iloc[loc])
        assert int(feat.loc[t, "target"]) == expected


def test_metrics_total_return():
    m = dt.metrics(pd.Series([0.1, -0.1, 0.05]), bars_per_year=252)
    assert abs(m["total_return"] - ((1.1 * 0.9 * 1.05) - 1)) < 1e-9
    assert m["max_dd"] <= 0


def test_irr_monthly_recovers_known_rate():
    # invest 100, receive 110 after 12 months  ->  ~10% annual
    cfs = [-100.0] + [0.0] * 11 + [110.0]
    irr = acc.irr_monthly(cfs)
    assert 0.05 < irr < 0.15
