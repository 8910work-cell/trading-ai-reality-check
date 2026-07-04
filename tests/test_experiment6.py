"""
Network-free unit tests for experiment6_fable_ai pure functions.
合成データのみで、リーク防止・ポジション変換・コスト控除・検定を検証する。
"""
import numpy as np
import pandas as pd

import experiment6_fable_ai as ex6


def _synth(n=400, seed=1):
    idx = pd.bdate_range("2015-01-01", periods=n)
    rng = np.random.default_rng(seed)
    price = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    return pd.DataFrame(
        {"Open": price * (1 + rng.normal(0, 0.002, n)),
         "High": price * 1.006, "Low": price * 0.994, "Close": price,
         "Volume": rng.integers(1_000, 10_000, n).astype(float)},
        index=idx,
    )


def test_make_features_clean_and_binary_target():
    feat = ex6.make_features(_synth(), cross=_synth(seed=2))
    assert not feat.isna().any().any()
    assert set(feat["y"].unique()) <= {0, 1}
    # y_ret は翌日のリターン: 最終行は NaN になるため dropna 済みで消えている
    assert len(feat) < 400


def test_no_lookahead_leakage():
    """未来の価格を変えても、それより前の特徴量は 1 ビットも変わらない。"""
    df1 = _synth()
    df2 = df1.copy()
    df2.iloc[-50:] *= 1.5                      # 未来 50 日を大きく改変
    f1 = ex6.make_features(df1)
    f2 = ex6.make_features(df2)
    common = f1.index.intersection(f2.index)
    cut = common[common < df1.index[-51]]      # 改変点より確実に過去
    cols = [c for c in f1.columns if c not in ("y", "y_ret")]
    pd.testing.assert_frame_equal(f1.loc[cut, cols], f2.loc[cut, cols])


def test_positions_from_proba_modes():
    p = pd.Series([0.2, 0.48, 0.52, 0.9])
    assert ex6.positions_from_proba(p, "long_flat").tolist() == [0, 0, 1, 1]
    assert ex6.positions_from_proba(p, "long_short").tolist() == [-1, -1, 1, 1]
    assert ex6.positions_from_proba(p, "gated", 0.55).tolist() == [-1, 0, 0, 1]


def test_evaluate_costs_reduce_returns_and_count_trades():
    idx = pd.bdate_range("2020-01-01", periods=6)
    y_ret = pd.Series(0.01, index=idx)
    pos = pd.Series([1, 1, 0, 1, 0, 1], index=idx, dtype=float)
    free = ex6.evaluate(pos, y_ret, cost_bps=0)
    paid = ex6.evaluate(pos, y_ret, cost_bps=10)
    assert paid["final"] < free["final"]
    assert free["n_trades"] == 5               # 初日の建玉 + 4 回の変更
    # コスト0のとき: ポジション日 4 日 × 1% のログリターン
    assert np.isclose(free["final"], np.exp(0.04))


def test_binom_pvalue_sanity():
    assert ex6.binom_pvalue(500, 1000) > 0.4   # コイン投げ → 有意でない
    assert ex6.binom_pvalue(600, 1000) < 1e-6  # 60% 的中 → 強く有意


def test_bootstrap_ci_centered():
    rng = np.random.default_rng(0)
    diff = rng.normal(0.5, 1.0, 2000)
    lo, hi = ex6.bootstrap_ci(diff, n_boot=500)
    assert lo < 0.5 < hi and lo > 0            # 真の平均0.5を含み、0は含まない
