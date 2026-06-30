"""
accumulate_10y.py
=================
初期 ¥100,000 + 毎月 ¥10,000 積立(DCA)を、10年の実データでシミュレート。
円換算(実USDJPY反映)・新NISA(非課税)vs課税口座・IRR・最大下落・資産曲線。

比較する4戦略:
  1. AIスクリーナー上位5(価格因子・月次リバランス)
  2. 全銘柄を等加重(無思考バスケット)
  3. S&P500 (SPY) 積立  ← インデックスの代表
  4. 全世界株 (ACWI) 積立 ← eMAXIS Slim オルカン相当
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, yfinance as yf
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from screener_risk_AB import UNIVERSE, z

INIT_JPY = 100_000
MONTHLY_JPY = 10_000
TAX = 0.20315          # 日本の譲渡益課税
COST_BPS = 10


def get_close(tickers, period="10y"):
    df = yf.download(tickers, period=period, interval="1d", auto_adjust=True,
                     progress=False, group_by="column")
    return df["Close"]


def monthly_rebal_dates(index):
    out = []
    for me in pd.Series(index, index=index).resample("ME").last().index:
        pos = index[index <= me]
        if len(pos): out.append(pos[-1])
    return sorted(set(out))


def ai_screener_monthly_yen(close_u, fx, rebal, top_k=5):
    """AIスクリーナー上位5の月次・円建てリターン系列を返す。"""
    rets, idx = [], []
    prev_w = {}
    for i in range(len(rebal)-1):
        d, dn = rebal[i], rebal[i+1]
        loc = close_u.index.get_loc(d)
        if loc < 130:
            continue
        win = close_u.iloc[loc-130:loc+1]
        mom = win.iloc[-1]/win.iloc[-127]-1
        vol = win.pct_change().iloc[-20:].std()
        score = (z(mom)-z(vol)).dropna()
        if len(score) < top_k:
            continue
        picks = score.sort_values(ascending=False).head(top_k).index.tolist()
        w = {t:1/top_k for t in picks}
        # USDリターン → 円建てに変換(為替変化込み)
        usd_ret = (close_u.loc[dn, picks]/close_u.loc[d, picks]-1).mean()
        fx_ret = fx.loc[dn]/fx.loc[d]-1
        yen_ret = (1+usd_ret)*(1+fx_ret)-1
        names = set(w)|set(prev_w)
        turn = sum(abs(w.get(t,0)-prev_w.get(t,0)) for t in names)
        yen_ret -= turn*(COST_BPS/10000)
        prev_w = w
        rets.append(yen_ret); idx.append(dn)
    return pd.Series(rets, index=idx)


def basket_monthly_yen(close, cols, fx, rebal):
    rets, idx = [], []
    for i in range(len(rebal)-1):
        d, dn = rebal[i], rebal[i+1]
        loc = close.index.get_loc(d)
        if loc < 130:
            continue
        usd_ret = (close.loc[dn, cols]/close.loc[d, cols]-1).mean() if isinstance(cols, list) \
                  else (close.loc[dn, cols]/close.loc[d, cols]-1)
        fx_ret = fx.loc[dn]/fx.loc[d]-1
        rets.append((1+usd_ret)*(1+fx_ret)-1); idx.append(dn)
    return pd.Series(rets, index=idx)


def accumulate(yen_rets):
    """初期+毎月積立を入れて資産推移(円)を作る。"""
    value = INIT_JPY
    invested = INIT_JPY
    path, cfs = [], [(-INIT_JPY)]      # IRR用キャッシュフロー
    for r in yen_rets:
        value += MONTHLY_JPY           # 月初に積立
        invested += MONTHLY_JPY
        cfs.append(-MONTHLY_JPY)
        value *= (1+r)                 # その月のリターン
        path.append(value)
    cfs[-1] += value                   # 最終資産を回収
    return np.array(path), invested, cfs


def irr_monthly(cfs):
    """月次IRRを二分法で解き年率化。"""
    def npv(rate):
        return sum(cf/((1+rate)**i) for i, cf in enumerate(cfs))
    lo, hi = -0.9, 1.0
    if npv(lo)*npv(hi) > 0:
        return float("nan")
    for _ in range(200):
        mid = (lo+hi)/2
        if npv(mid) > 0: lo = mid
        else: hi = mid
    return (1+mid)**12 - 1


def max_dd(yen_rets):
    eq = (1+yen_rets).cumprod()
    return ((eq-eq.cummax())/eq.cummax()).min()


def run():
    print("実データ取得中(価格10年 + USDJPY10年)...")
    close = get_close(UNIVERSE + ["SPY", "ACWI"], period="10y").ffill()
    fx = get_close("JPY=X", period="10y").ffill()       # USDJPY
    if isinstance(fx, pd.DataFrame):                     # 単一ティッカーは1次元化
        fx = fx.iloc[:, 0]
    common = close.index.intersection(fx.index)
    close, fx = close.loc[common], fx.loc[common]
    rebal = monthly_rebal_dates(close.index)
    fx = fx.reindex(rebal).ffill()
    close_u = close[UNIVERSE]

    strategies = {
        "AIスクリーナー上位5": ai_screener_monthly_yen(close_u, fx, rebal),
        "全銘柄 等加重":        basket_monthly_yen(close, UNIVERSE, fx, rebal),
        "S&P500 (SPY)":      basket_monthly_yen(close, "SPY", fx, rebal),
        "全世界株 (ACWI/オルカン相当)": basket_monthly_yen(close, "ACWI", fx, rebal),
    }
    # 期間を最短に揃える
    start = max(s.index.min() for s in strategies.values())
    end = min(s.index.max() for s in strategies.values())
    for k in strategies:
        strategies[k] = strategies[k].loc[start:end]
    months = len(next(iter(strategies.values())))

    print("\n" + "="*100)
    print(f"  10年積立シミュレーション(実データ)  期間: {start.date()} → {end.date()}  ({months}ヶ月)")
    print(f"  初期 ¥{INIT_JPY:,} + 毎月 ¥{MONTHLY_JPY:,}積立 / コスト{COST_BPS}bps / 為替: 実USDJPY反映")
    print("="*100)
    invested_total = INIT_JPY + MONTHLY_JPY*months
    print(f"  投資元本合計: ¥{invested_total:,}\n")
    print(f"  {'戦略':<26} | {'最終(NISA非課税)':>15} | {'最終(課税後)':>13} | {'損益':>11} | "
          f"{'倍率':>5} | {'IRR年率':>7} | {'最大下落':>7}")

    paths = {}
    for name, rets in strategies.items():
        path, invested, cfs = accumulate(rets)
        final = path[-1]
        gain = final - invested
        after_tax = invested + gain*(1-TAX) if gain > 0 else final
        irr = irr_monthly(cfs)
        mdd = max_dd(rets)
        paths[name] = path
        print(f"  {name:<24} | ¥{final:>14,.0f} | ¥{after_tax:>12,.0f} | "
              f"¥{gain:>+10,.0f} | {final/invested:>4.2f}x | {irr*100:>6.1f}% | {mdd*100:>6.1f}%")

    # 預金(0%)比較
    print(f"  {'銀行預金(0%)参考':<24} | ¥{invested_total:>14,.0f} | ¥{invested_total:>12,.0f} | "
          f"¥{0:>+10,.0f} | 1.00x |   0.0% |   0.0%")

    # 資産曲線
    dates = next(iter(strategies.values())).index
    plt.figure(figsize=(11,6))
    for name, path in paths.items():
        plt.plot(dates, path, lw=1.6, label=name)
    contrib_line = INIT_JPY + MONTHLY_JPY*np.arange(1, len(dates)+1)
    plt.plot(dates, contrib_line, "k--", lw=1.2, label="投資元本(累計)")
    plt.title("¥100,000 + 毎月¥10,000積立 の10年推移(実データ・円建て)")
    plt.ylabel("資産額(円)"); plt.legend(); plt.grid(alpha=0.3)
    plt.gca().yaxis.set_major_formatter(plt.FuncFormatter(lambda x,_: f"¥{x/1e4:.0f}万"))
    plt.tight_layout(); plt.savefig("accumulate_10y.png", dpi=110)
    print("\n  資産曲線を保存: accumulate_10y.png")


if __name__ == "__main__":
    run()
