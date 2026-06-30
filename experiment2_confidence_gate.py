"""
experiment2_confidence_gate.py
==============================
「確信度が高いときだけ取引する」= コスト問題への最善の対抗策を検証。
予測確率が 0.5 から十分離れている（モデルが自信を持っている）ときだけ建玉し、
取引回数を絞ってコストを抑えられるか? を、現実的コスト 5bps で検証する。
あわせて BTC と SPY の資産曲線を PNG 保存する。
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingClassifier
from daytrade_ai import get_data, make_features, metrics


def fit_predict(ticker, period, interval):
    feat = make_features(get_data(ticker, period, interval))
    cols = [c for c in feat.columns if c not in ("target", "fwd_ret")]
    X, y, fwd = feat[cols].values, feat["target"].values, feat["fwd_ret"].values
    split = int(len(feat) * 0.70)
    model = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.05, max_depth=4, l2_regularization=1.0,
        random_state=42, early_stopping=True, validation_fraction=0.15)
    model.fit(X[:split], y[:split])
    proba = model.predict_proba(X[split:])[:, 1]
    return proba, fwd[split:], feat.index[split:]


def confidence_gate_sweep(ticker, period, interval, bars_per_year, cost_bps=5):
    proba, fwd_te, idx = fit_predict(ticker, period, interval)
    cost = cost_bps / 10000.0
    print("\n" + "=" * 60)
    print(f"  {ticker} 確信度ゲート検証 (コスト={cost_bps}bps/片道)")
    print("=" * 60)
    bh = metrics(pd.Series(fwd_te, index=idx), bars_per_year)
    print(f"Buy&Hold: {bh['total_return']*100:+.2f}%  Sharpe={bh['sharpe']:.2f}")
    print(f"\n  {'gate':>6} | {'建玉回数':>8} | {'保有率':>6} | {'純Ret':>9} | {'Sharpe':>7} | vsB&H")
    best = None
    for gate in [0.00, 0.02, 0.05, 0.08, 0.10, 0.15]:
        # |P(up)-0.5| > gate のときだけロング、それ以外フラット
        position = (proba > 0.5 + gate).astype(float)
        pos_change = np.abs(np.diff(np.concatenate([[0.0], position])))
        net = position * fwd_te - pos_change * cost
        m = metrics(pd.Series(net, index=idx), bars_per_year)
        n_tr = int(pos_change.sum())
        win = "勝" if m["total_return"] > bh["total_return"] else "負"
        print(f"  {gate:>6.2f} | {n_tr:>8} | {position.mean()*100:>5.1f}% | "
              f"{m['total_return']*100:>8.2f}% | {m['sharpe']:>7.2f} | {win}")
        if best is None or m["total_return"] > best[1]:
            best = (gate, m["total_return"], m["equity"])
    return bh, best, idx


def plot_equity(ticker, period, interval, bars_per_year, fname):
    proba, fwd_te, idx = fit_predict(ticker, period, interval)
    cost = 5 / 10000.0
    pos = (proba > 0.5).astype(float)
    pos_change = np.abs(np.diff(np.concatenate([[0.0], pos])))
    net = pos * fwd_te - pos_change * cost
    strat_eq = (1 + pd.Series(net, index=idx)).cumprod()
    bh_eq = (1 + pd.Series(fwd_te, index=idx)).cumprod()
    plt.figure(figsize=(10, 5))
    plt.plot(idx, bh_eq, label="Buy & Hold", lw=1.6)
    plt.plot(idx, strat_eq, label="AI戦略 (5bpsコスト)", lw=1.6)
    plt.axhline(1.0, color="gray", ls="--", lw=0.8)
    plt.title(f"{ticker} {interval} テスト期間 資産曲線")
    plt.ylabel("資産倍率"); plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(fname, dpi=110)
    print(f"  -> 保存: {fname}")


if __name__ == "__main__":
    confidence_gate_sweep("BTC-USD", "730d", "1h", 24 * 365, cost_bps=5)
    confidence_gate_sweep("SPY", "10y", "1d", 252, cost_bps=5)
    print("\n資産曲線を保存中...")
    plot_equity("BTC-USD", "730d", "1h", 24 * 365, "equity_btc_1h.png")
    plot_equity("SPY", "10y", "1d", 252, "equity_spy_1d.png")
