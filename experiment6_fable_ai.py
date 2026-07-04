"""
experiment6_fable_ai.py
=======================
実験6: 「モデルが賢くなれば株で勝てるのか?」を、フロンティア世代のAI
(Claude Fable 5 世代) が本気で設計した予測パイプラインで検証する。

実験1〜5より強化した点:
  - 特徴量 ~40個: マルチホライズンのモメンタム/リバーサル、実現ボラ、RSI、
    MACD、ボリンジャーz、出来高z、レンジ、オーバーナイトギャップ、
    クロスアセット (NASDAQ の特徴量で S&P500 を予測)、カレンダー効果
  - モデル: 勾配ブースティング + ランダムフォレスト + ロジスティック回帰の
    確率平均アンサンブル
  - 検証: 単純な train/test 1回ではなく、拡張ウィンドウの walk-forward
    (63営業日ごとに再学習して次の63日を予測) — 実運用と同じ形
  - 統計的検定: 的中率の二項検定 + 超過リターンのブートストラップ95%CI

データ: `arch` パッケージ同梱の実データ (S&P500 / NASDAQ 日足 1999–2018,
出典 Yahoo Finance)。ネットワーク不要で誰でも同じ結果を再現できる。

正直な検証ルール (実験1〜5と同じ):
  1. すべての特徴量は時刻 t までの情報のみ。目的変数は t+1 のリターン。
  2. walk-forward — 学習データは常にテスト期間より過去。シャッフル無し。
  3. ポジション変更ごとに取引コストを控除 (0 / 5 / 10 bps 感度分析)。
  4. Buy & Hold と比較し、統計的有意性まで確認する。
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

TRADING_DAYS = 252


# ----------------------------------------------------------------------
# 1. データ (arch パッケージ同梱の実データ — ネットワーク不要)
# ----------------------------------------------------------------------
def load_real_data():
    """S&P500 / NASDAQ の実日足 (1999-01-04 〜 2018-12-31, 5031営業日)。"""
    from arch.data import nasdaq, sp500
    spx = sp500.load()[["Open", "High", "Low", "Close", "Volume"]].dropna()
    ndx = nasdaq.load()[["Open", "High", "Low", "Close", "Volume"]].dropna()
    return spx, ndx


# ----------------------------------------------------------------------
# 2. 特徴量 (すべて時刻 t までの情報のみ)
# ----------------------------------------------------------------------
def rsi(series: pd.Series, n: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0).rolling(n).mean()
    down = (-delta.clip(upper=0)).rolling(n).mean()
    rs = up / (down + 1e-12)
    return 100 - 100 / (1 + rs)


def make_features(df: pd.DataFrame, cross: pd.DataFrame | None = None) -> pd.DataFrame:
    """特徴量行列を返す。cross を渡すと相手指数の特徴量も加える。"""
    out = pd.DataFrame(index=df.index)
    close, vol = df["Close"], df["Volume"]
    logret = np.log(close / close.shift(1))

    # マルチホライズンのモメンタム / リバーサル
    for k in [1, 2, 3, 5, 10, 21, 63, 126, 252]:
        out[f"ret_{k}"] = logret.rolling(k).sum()

    # 実現ボラティリティ (複数窓) とその比
    for k in [5, 21, 63]:
        out[f"vol_{k}"] = logret.rolling(k).std()
    out["vol_ratio"] = out["vol_5"] / (out["vol_63"] + 1e-12)

    # 移動平均乖離
    for k in [5, 21, 63, 200]:
        out[f"ma_gap_{k}"] = close / close.rolling(k).mean() - 1

    # RSI / MACD / ボリンジャーz
    out["rsi_14"] = rsi(close, 14)
    out["rsi_2"] = rsi(close, 2)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    out["macd"] = macd / close
    out["macd_sig"] = (macd - macd.ewm(span=9, adjust=False).mean()) / close
    ma20, sd20 = close.rolling(20).mean(), close.rolling(20).std()
    out["boll_z"] = (close - ma20) / (sd20 + 1e-12)

    # 出来高・レンジ・ギャップ
    out["vol_z"] = (vol - vol.rolling(21).mean()) / (vol.rolling(21).std() + 1e-12)
    out["range_hl"] = (df["High"] - df["Low"]) / close
    out["gap_open"] = np.log(df["Open"] / close.shift(1))
    out["close_pos"] = (close - df["Low"]) / (df["High"] - df["Low"] + 1e-12)

    # 連騰・連落 (直近5日の陽線数)
    out["up_days_5"] = (logret > 0).rolling(5).sum()

    # カレンダー効果
    out["dow"] = df.index.dayofweek
    out["month"] = df.index.month

    # クロスアセット (相手指数のモメンタム・ボラ・相対強弱)
    if cross is not None:
        cclose = cross["Close"].reindex(df.index).ffill()
        cret = np.log(cclose / cclose.shift(1))
        for k in [1, 5, 21, 63]:
            out[f"x_ret_{k}"] = cret.rolling(k).sum()
        out["x_vol_21"] = cret.rolling(21).std()
        out["rel_str_21"] = out["ret_21"] - out["x_ret_21"]

    # 目的変数: 翌日のログリターン (これだけが未来)
    out["y_ret"] = logret.shift(-1)
    out["y"] = (out["y_ret"] > 0).astype(int)
    return out.dropna()


FEATURE_COLS = None  # 実行時に決定 (y/y_ret 以外すべて)


def _xy(feat: pd.DataFrame):
    cols = [c for c in feat.columns if c not in ("y", "y_ret")]
    return feat[cols].values, feat["y"].values


# ----------------------------------------------------------------------
# 3. アンサンブルモデル
# ----------------------------------------------------------------------
def build_models(seed: int = 0):
    return [
        HistGradientBoostingClassifier(
            max_depth=4, learning_rate=0.05, max_iter=300,
            l2_regularization=1.0, random_state=seed),
        RandomForestClassifier(
            n_estimators=300, max_depth=6, min_samples_leaf=20,
            n_jobs=-1, random_state=seed),
        make_pipeline(StandardScaler(),
                      LogisticRegression(C=0.1, max_iter=1000)),
    ]


# ----------------------------------------------------------------------
# 4. walk-forward 予測 (拡張ウィンドウ, 63日ごとに再学習)
# ----------------------------------------------------------------------
def walk_forward_proba(feat: pd.DataFrame, min_train: int = 1260,
                       retrain_every: int = 63, seed: int = 0) -> pd.Series:
    """各テスト日について「その日より過去のみ」で学習した P(上昇) を返す。"""
    X, y = _xy(feat)
    proba = pd.Series(np.nan, index=feat.index)
    for start in range(min_train, len(feat), retrain_every):
        end = min(start + retrain_every, len(feat))
        models = build_models(seed)
        preds = []
        for m in models:
            m.fit(X[:start], y[:start])
            preds.append(m.predict_proba(X[start:end])[:, 1])
        proba.iloc[start:end] = np.mean(preds, axis=0)
    return proba.dropna()


# ----------------------------------------------------------------------
# 5. 戦略評価 (コスト込み)
# ----------------------------------------------------------------------
def positions_from_proba(proba: pd.Series, mode: str = "long_flat",
                         gate: float = 0.55) -> pd.Series:
    """予測確率 → ポジション (+1 ロング / 0 ノーポジ / -1 ショート)。"""
    if mode == "long_flat":
        return (proba > 0.5).astype(float)
    if mode == "long_short":
        return np.sign(proba - 0.5).astype(float)
    if mode == "gated":
        pos = pd.Series(0.0, index=proba.index)
        pos[proba > gate] = 1.0
        pos[proba < 1 - gate] = -1.0
        return pos
    raise ValueError(mode)


def evaluate(pos: pd.Series, y_ret: pd.Series, cost_bps: float) -> dict:
    """ポジション系列を翌日リターンに適用し、コスト控除後の成績を返す。"""
    pos, y_ret = pos.align(y_ret, join="inner")
    turnover = pos.diff().abs().fillna(pos.abs())     # 初日の建玉もコスト対象
    strat = pos * y_ret - turnover * cost_bps / 1e4
    equity = np.exp(strat.cumsum())
    n_years = len(strat) / TRADING_DAYS
    cagr = equity.iloc[-1] ** (1 / n_years) - 1
    sharpe = strat.mean() / (strat.std() + 1e-12) * np.sqrt(TRADING_DAYS)
    dd = (equity / equity.cummax() - 1).min()
    return {"final": equity.iloc[-1], "cagr": cagr, "sharpe": sharpe,
            "max_dd": dd, "equity": equity,
            "n_trades": int((turnover > 0).sum())}


def bootstrap_ci(diff: np.ndarray, n_boot: int = 5000, seed: int = 0):
    """日次超過リターン平均の95%ブートストラップCI。"""
    rng = np.random.default_rng(seed)
    means = np.array([rng.choice(diff, len(diff), replace=True).mean()
                      for _ in range(n_boot)])
    return np.percentile(means, [2.5, 97.5])


def binom_pvalue(hits: int, n: int) -> float:
    """的中率が50%を上回るかの片側二項検定 (正規近似)。"""
    from math import erf, sqrt
    z = (hits - 0.5 * n) / sqrt(0.25 * n)
    return 1 - 0.5 * (1 + erf(z / sqrt(2)))


# ----------------------------------------------------------------------
# 6. メイン
# ----------------------------------------------------------------------
def main():
    spx, ndx = load_real_data()
    print(f"実データ: S&P500 {spx.index[0].date()} 〜 {spx.index[-1].date()} "
          f"({len(spx)}営業日) + NASDAQ (クロスアセット特徴量)")

    feat = make_features(spx, cross=ndx)
    proba = walk_forward_proba(feat)
    y_ret = feat["y_ret"].loc[proba.index]
    y = feat["y"].loc[proba.index]

    test_days = len(proba)
    print(f"\nwalk-forward テスト期間: {proba.index[0].date()} 〜 "
          f"{proba.index[-1].date()} ({test_days}営業日, "
          f"学習は常にそれ以前のデータのみ)")

    # --- 予測精度 ---
    pred = (proba > 0.5).astype(int)
    hits = int((pred == y).sum())
    acc = hits / test_days
    base = max(y.mean(), 1 - y.mean())
    pval = binom_pvalue(hits, test_days)
    print(f"\n方向的中率: {acc:.4f}  (常に上昇と予測: {base:.4f}, "
          f"p値(>50%): {pval:.3f})")

    # --- 戦略成績 (コスト感度) ---
    bh = evaluate(pd.Series(1.0, index=proba.index), y_ret, 0)
    print(f"\nBuy & Hold      : 最終 {bh['final']:.2f}x  CAGR {bh['cagr']:+.2%}"
          f"  Sharpe {bh['sharpe']:.2f}  最大DD {bh['max_dd']:.1%}")

    results = {}
    for mode, label in [("long_flat", "ロング/ノーポジ"),
                        ("long_short", "ロング/ショート"),
                        ("gated", "確信度ゲート(55%)")]:
        pos = positions_from_proba(proba, mode)
        for cost in [0, 5, 10]:
            r = evaluate(pos, y_ret, cost)
            results[(mode, cost)] = r
            print(f"{label:<12s} {cost:>2d}bps: 最終 {r['final']:.2f}x  "
                  f"CAGR {r['cagr']:+.2%}  Sharpe {r['sharpe']:.2f}  "
                  f"最大DD {r['max_dd']:.1%}  取引 {r['n_trades']}回")

    # --- 統計的検定: 5bps コストの long/flat は B&H に勝るか ---
    strat5 = results[("long_flat", 5)]
    pos = positions_from_proba(proba, "long_flat")
    turnover = pos.diff().abs().fillna(pos.abs())
    strat_ret = (pos * y_ret - turnover * 5 / 1e4).values
    diff = strat_ret - y_ret.values
    lo, hi = bootstrap_ci(diff)
    print(f"\n超過リターン(long/flat 5bps − B&H) 日次平均: {diff.mean():+.6f}"
          f"  95%CI [{lo:+.6f}, {hi:+.6f}]"
          f"  → {'有意にプラス' if lo > 0 else '有意な優位性なし'}")

    # --- プロット ---
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(bh["equity"], label="Buy & Hold (S&P500)", lw=1.8)
        for (mode, cost), style in [(("long_flat", 5), "-"),
                                    (("long_short", 5), "--"),
                                    (("gated", 5), ":")]:
            ax.plot(results[(mode, cost)]["equity"],
                    style, lw=1.2, label=f"{mode} @5bps")
        ax.set_yscale("log")
        ax.set_title("Experiment 6: Fable-generation ensemble AI vs Buy & Hold "
                     "(real S&P500 daily, walk-forward, 5bps cost)")
        ax.legend()
        fig.tight_layout()
        fig.savefig("results/equity_fable_spx.png", dpi=120)
        print("\nプロット保存: results/equity_fable_spx.png")
    except Exception as e:  # matplotlib が無い環境でも数値結果は出す
        print(f"(プロット省略: {e})")

    return results


if __name__ == "__main__":
    main()
