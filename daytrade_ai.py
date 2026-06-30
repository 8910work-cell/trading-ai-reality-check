"""
daytrade_ai.py
================
デイトレード予測AIの検証用パイプライン。

設計方針（記事ベースの定番手法を、学術的な注意点を守って実装）:
  - 特徴量: テクニカル指標（リターン, 移動平均乖離, RSI, MACD, ボリンジャー, ボラ, 出来高, 時間帯）
  - モデル:  HistGradientBoostingClassifier（sklearn内蔵, LightGBM相当の勾配ブースティング）
  - 目的変数: 次バーのリターンの符号（上がるか/下がるか）の2値分類

不正な好成績を避けるための「正直な」検証ルール:
  1. 時系列順に train/test 分割（シャッフルしない）。テスト期間は完全に未来。
  2. すべての特徴量は時刻 t までの情報のみで計算 → 未来情報リーク無し。
  3. ポジションは t の特徴量で決定し、t→t+1 のリターンを取る。
  4. 取引コスト（手数料+スプレッド+スリッページ）をポジション変更時に控除。
  5. Buy & Hold ベンチマークと比較。コスト感度（0/5/10/20bps）も表示。
"""

import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import HistGradientBoostingClassifier


# ----------------------------------------------------------------------
# 1. データ取得
# ----------------------------------------------------------------------
def get_data(ticker: str, period: str, interval: str) -> pd.DataFrame:
    df = yf.download(ticker, period=period, interval=interval,
                     progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.rename(columns=str.title)
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    df.index = pd.to_datetime(df.index)
    return df


# ----------------------------------------------------------------------
# 2. 特徴量エンジニアリング（すべて過去情報のみ）
# ----------------------------------------------------------------------
def rsi(series: pd.Series, n: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0).rolling(n).mean()
    down = (-delta.clip(upper=0)).rolling(n).mean()
    rs = up / (down + 1e-12)
    return 100 - 100 / (1 + rs)


def make_features(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    close = df["Close"]
    logret = np.log(close / close.shift(1))

    # ラグ付きリターン（モメンタム/反転）
    for k in [1, 2, 3, 6, 12, 24]:
        out[f"ret_{k}"] = logret.rolling(k).sum()

    # 移動平均乖離率
    for n in [5, 10, 20, 50]:
        sma = close.rolling(n).mean()
        out[f"sma_dev_{n}"] = (close - sma) / sma

    # RSI
    out["rsi_14"] = rsi(close, 14)

    # MACD
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    out["macd"] = macd / close
    out["macd_hist"] = (macd - signal) / close

    # ボリンジャー位置（zスコア）
    m20 = close.rolling(20).mean()
    s20 = close.rolling(20).std()
    out["boll_z"] = (close - m20) / (s20 + 1e-12)

    # ボラティリティ
    out["vol_12"] = logret.rolling(12).std()
    out["vol_24"] = logret.rolling(24).std()

    # 出来高（過去平均比）
    vol = df["Volume"]
    out["vol_ratio"] = vol / (vol.rolling(24).mean() + 1e-12)

    # 高安レンジ
    out["hl_range"] = (df["High"] - df["Low"]) / close

    # 時間帯/曜日の季節性（循環エンコード）
    hour = df.index.hour
    dow = df.index.dayofweek
    out["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    out["hour_cos"] = np.cos(2 * np.pi * hour / 24)
    out["dow_sin"] = np.sin(2 * np.pi * dow / 7)
    out["dow_cos"] = np.cos(2 * np.pi * dow / 7)

    # 目的変数: 次バーのリターン符号（>0 で 1）
    fwd_ret = logret.shift(-1)
    out["target"] = (fwd_ret > 0).astype(int)
    out["fwd_ret"] = fwd_ret  # バックテスト用に実リターンも保持
    return out.dropna()


# ----------------------------------------------------------------------
# 3. バックテスト指標
# ----------------------------------------------------------------------
def metrics(strategy_ret: pd.Series, bars_per_year: float) -> dict:
    eq = (1 + strategy_ret).cumprod()
    total = eq.iloc[-1] - 1
    ann_factor = bars_per_year
    mean, std = strategy_ret.mean(), strategy_ret.std()
    sharpe = (mean / std) * np.sqrt(ann_factor) if std > 0 else 0.0
    roll_max = eq.cummax()
    max_dd = ((eq - roll_max) / roll_max).min()
    return {"total_return": total, "sharpe": sharpe, "max_dd": max_dd, "equity": eq}


def run_asset(ticker, period, interval, bars_per_year,
              cost_bps_list=(0, 5, 10, 20), prob_threshold=0.5):
    print("\n" + "=" * 72)
    print(f"  資産: {ticker}  | 粒度: {interval} | 期間: {period}")
    print("=" * 72)

    raw = get_data(ticker, period, interval)
    feat = make_features(raw)
    print(f"サンプル数(特徴量計算後): {len(feat)}  期間: {feat.index.min()} -> {feat.index.max()}")

    feature_cols = [c for c in feat.columns if c not in ("target", "fwd_ret")]
    X = feat[feature_cols].values
    y = feat["target"].values
    fwd = feat["fwd_ret"].values

    # 時系列分割（先頭70%学習・末尾30%テスト）
    n = len(feat)
    split = int(n * 0.70)
    Xtr, Xte = X[:split], X[split:]
    ytr, yte = y[:split], y[split:]
    fwd_te = fwd[split:]
    idx_te = feat.index[split:]

    model = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.05, max_depth=4,
        l2_regularization=1.0, random_state=42, early_stopping=True,
        validation_fraction=0.15)
    model.fit(Xtr, ytr)

    proba = model.predict_proba(Xte)[:, 1]
    pred = (proba > prob_threshold).astype(int)

    acc = (pred == yte).mean()
    base_rate = max(yte.mean(), 1 - yte.mean())  # 多数派を常に当てる素朴ベースライン
    print(f"\n[分類精度] テスト精度={acc:.4f} | 多数派ベースライン={base_rate:.4f} "
          f"| 上昇バー割合={yte.mean():.4f}")

    # ロングのみ戦略: P(up)>閾値 で建玉(=1)、それ以外フラット(=0)
    position = pred.astype(float)
    gross_ret = position * fwd_te  # コスト前の戦略リターン

    bh = metrics(pd.Series(fwd_te, index=idx_te), bars_per_year)
    print(f"\n[ベンチマーク Buy&Hold] 累積={bh['total_return']*100:+.2f}% "
          f"Sharpe={bh['sharpe']:.2f} MaxDD={bh['max_dd']*100:.2f}%")

    n_trades = int(np.sum(np.abs(np.diff(np.concatenate([[0], position])))))
    print(f"[戦略] 建玉回数(片道)={n_trades}  保有割合={position.mean()*100:.1f}%")

    print("\n[取引コスト感度] (片道bps, ポジ変更時に往復控除)")
    print(f"  {'cost_bps':>8} | {'純リターン':>10} | {'Sharpe':>7} | {'MaxDD':>8} | vs B&H")
    results = {}
    for cost_bps in cost_bps_list:
        cost = (cost_bps / 10000.0)
        pos_change = np.abs(np.diff(np.concatenate([[0.0], position])))
        net_ret = gross_ret - pos_change * cost
        m = metrics(pd.Series(net_ret, index=idx_te), bars_per_year)
        verdict = "勝" if m["total_return"] > bh["total_return"] else "負"
        print(f"  {cost_bps:>8} | {m['total_return']*100:>9.2f}% | "
              f"{m['sharpe']:>7.2f} | {m['max_dd']*100:>7.2f}% | {verdict}")
        results[cost_bps] = m
    return {"acc": acc, "base_rate": base_rate, "bh": bh, "strat": results,
            "n_trades": n_trades, "n_test": len(yte)}


if __name__ == "__main__":
    # BTC 1時間足: デイトレ的（24時間・サンプル豊富）。~730日。
    run_asset("BTC-USD", period="730d", interval="1h",
              bars_per_year=24 * 365)
    # クロスチェック: 株価指数ETF 日足（短期スイング）
    run_asset("SPY", period="10y", interval="1d", bars_per_year=252)
    run_asset("QQQ", period="10y", interval="1d", bars_per_year=252)
