"""
screener_risk_AB.py  ―  A(AIスクリーナー)× B(リスク/ポジションサイジング)統合版
================================================================================
元手 ¥100,000 を対象に:
  A) 実財務データ + 価格モメンタムで多因子スコアリングし銘柄をランク付け
  正直BT) 過去再現できる価格因子(モメンタム+低ボラ)だけを月次リバランスで
          8年間バックテストし、選択ロジックが指数に勝てるか out-of-sample 検証
  B) 上位銘柄に対し ¥100,000・1トレード2%リスク・ATR損切りで購入株数を算出、
     1ヶ月後の結果分布と破産確率をモンテカルロ

注意: A の財務指標(PER/ROE等)は yfinance の現在スナップショットで、過去時点を
再現できない=厳密なバックテストはできない(リーク)。そのため "勝てるか" の
検証は価格因子のみで行い、財務因子は「今日の候補出し」専用と明確に分離する。
"""
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, yfinance as yf

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 30)

UNIVERSE = ["AAPL","MSFT","NVDA","GOOGL","AMZN","META","JPM","V","JNJ","PG",
            "KO","PEP","HD","WMT","XOM","CVX","UNH","MA","COST","MCD",
            "CSCO","PFE","DIS","NKE","ADBE","CRM","ABBV","TXN"]
BENCHMARK = "SPY"


def z(s: pd.Series) -> pd.Series:
    s = s.astype(float)
    return (s - s.mean()) / (s.std(ddof=0) + 1e-12)


# ----------------------------------------------------------------------
# データ取得
# ----------------------------------------------------------------------
def fetch_prices(tickers, period="9y"):
    df = yf.download(tickers, period=period, interval="1d",
                     auto_adjust=True, progress=False, group_by="column")
    return df  # MultiIndex columns: (field, ticker)


def fetch_fundamentals(tickers):
    rows = []
    for t in tickers:
        try:
            info = yf.Ticker(t).info
            rows.append({
                "ticker": t,
                "sector": info.get("sector", "?"),
                "pe": info.get("trailingPE", np.nan),
                "pb": info.get("priceToBook", np.nan),
                "roe": info.get("returnOnEquity", np.nan),
                "rev_growth": info.get("revenueGrowth", np.nan),
                "debt_eq": info.get("debtToEquity", np.nan),
                "mktcap": info.get("marketCap", np.nan),
            })
        except Exception as e:
            rows.append({"ticker": t, "sector": "?", "pe": np.nan, "pb": np.nan,
                         "roe": np.nan, "rev_growth": np.nan, "debt_eq": np.nan,
                         "mktcap": np.nan})
    return pd.DataFrame(rows).set_index("ticker")


# ----------------------------------------------------------------------
# A) ライブ多因子スクリーナー(今日の候補)
# ----------------------------------------------------------------------
def live_screen(prices, fund):
    close = prices["Close"][UNIVERSE].dropna(how="all")
    last = close.iloc[-1]
    mom6 = close.iloc[-1] / close.iloc[-127] - 1            # 6ヶ月モメンタム
    vol20 = close.pct_change().iloc[-20:].std()             # 直近ボラ

    f = fund.copy()
    # 負のPER/PBRは "割安" ではなく赤字/債務超過のサイン → 無意味なのでNaN化
    f.loc[f["pe"] <= 0, "pe"] = np.nan
    f.loc[f["pb"] <= 0, "pb"] = np.nan
    f["mom6"] = mom6
    f["vol20"] = vol20
    f["price"] = last

    # 因子スコア(高いほど良い向きに符号調整)
    value   = (-z(f["pe"]) - z(f["pb"])) / 2                # 割安(PER/PBR低)
    quality = ( z(f["roe"]) + z(f["rev_growth"]) - z(f["debt_eq"].fillna(f["debt_eq"].median()))) / 3
    moment  =  z(f["mom6"])
    lowvol  = -z(f["vol20"])
    f["score"] = (value.fillna(0) + quality.fillna(0) + moment.fillna(0) + 0.5*lowvol.fillna(0))
    f["value_z"], f["quality_z"], f["mom_z"] = value, quality, moment

    cols = ["sector","price","pe","pb","roe","rev_growth","mom6","score"]
    ranked = f.sort_values("score", ascending=False)
    print("\n" + "="*92)
    print("  A) ライブ多因子スクリーナー  上位10銘柄(value+quality+momentum+lowvol)")
    print("="*92)
    show = ranked[cols].head(10).copy()
    show["price"] = show["price"].round(2)
    show["roe"] = (show["roe"]*100).round(1)
    show["rev_growth"] = (show["rev_growth"]*100).round(1)
    show["mom6"] = (show["mom6"]*100).round(1)
    show["score"] = show["score"].round(2)
    show.columns = ["sector","price$","PER","PBR","ROE%","増収%","6Mモメ%","スコア"]
    print(show.to_string())
    return ranked


# ----------------------------------------------------------------------
# 正直バックテスト: 価格因子のみ(モメンタム+低ボラ)月次リバランス
# ----------------------------------------------------------------------
def backtest_price_factor(prices, top_k=5, cost_bps=10):
    close = prices["Close"][UNIVERSE].dropna(how="all").ffill()
    bench = prices["Close"][BENCHMARK].reindex(close.index).ffill()
    month_ends = close.resample("ME").last().index
    month_ends = [d for d in month_ends if d in close.index or close.index[close.index<=d].size]

    dates = close.index
    rebal_dates = []
    for me in close.resample("ME").last().index:
        pos = dates[dates <= me]
        if len(pos): rebal_dates.append(pos[-1])
    rebal_dates = sorted(set(rebal_dates))

    cost = cost_bps/10000.0
    prev_w = {}
    strat_rets, ew_rets, dates_out = [], [], []

    for i in range(len(rebal_dates)-1):
        d, dn = rebal_dates[i], rebal_dates[i+1]
        idx = dates.get_loc(d)
        if idx < 130:  # 因子計算に十分な履歴
            continue
        window = close.iloc[idx-130:idx+1]
        mom = window.iloc[-1] / window.iloc[-127] - 1
        vol = window.pct_change().iloc[-20:].std()
        score = z(mom) - z(vol)
        score = score.dropna()
        if len(score) < top_k:
            continue
        picks = score.sort_values(ascending=False).head(top_k).index.tolist()
        w = {t: 1.0/top_k for t in picks}

        # 次月リターン(等加重)
        ret_next = (close.loc[dn, picks] / close.loc[d, picks] - 1).mean()
        # ターンオーバーコスト
        names = set(w) | set(prev_w)
        turnover = sum(abs(w.get(t,0) - prev_w.get(t,0)) for t in names)
        ret_next -= turnover * cost
        prev_w = w

        ew_next = (close.loc[dn, UNIVERSE] / close.loc[d, UNIVERSE] - 1).mean()
        strat_rets.append(ret_next); ew_rets.append(ew_next); dates_out.append(dn)

    s = pd.Series(strat_rets, index=dates_out)
    ew = pd.Series(ew_rets, index=dates_out)
    bench_m = bench.reindex(dates_out).pct_change().fillna(0)
    # ベンチは月次で取り直し
    bench_ret = (bench.reindex(dates_out) / bench.reindex(dates_out).shift(1) - 1).fillna(0)

    def stats(r):
        eq = (1+r).cumprod()
        ann = (1+r.mean())**12 - 1
        sharpe = r.mean()/r.std()*np.sqrt(12) if r.std()>0 else 0
        mdd = ((eq-eq.cummax())/eq.cummax()).min()
        return eq.iloc[-1]-1, ann, sharpe, mdd

    print("\n" + "="*92)
    print(f"  正直バックテスト(価格因子のみ・月次・コスト{cost_bps}bps)  期間: "
          f"{dates_out[0].date()} → {dates_out[-1].date()}  リバランス {len(s)}回")
    print("="*92)
    print(f"  {'戦略':<22} | {'累積':>9} | {'年率':>7} | {'Sharpe':>7} | {'MaxDD':>8}")
    for name, r in [("AIスクリーナー上位5", s),
                    ("全銘柄等加重(参考)", ew),
                    (f"{BENCHMARK} Buy&Hold", bench_ret)]:
        tot, ann, sh, mdd = stats(r)
        print(f"  {name:<20} | {tot*100:>8.1f}% | {ann*100:>6.1f}% | {sh:>7.2f} | {mdd*100:>7.1f}%")
    return s, ew, bench_ret


# ----------------------------------------------------------------------
# B) リスク/ポジションサイジング + 1ヶ月モンテカルロ
# ----------------------------------------------------------------------
def atr(prices, ticker, n=14):
    high = prices["High"][ticker]; low = prices["Low"][ticker]; cl = prices["Close"][ticker]
    tr = pd.concat([(high-low),(high-cl.shift()).abs(),(low-cl.shift()).abs()],axis=1).max(axis=1)
    return tr.rolling(n).mean().iloc[-1]


def position_sizing(prices, picks, capital_jpy=100_000, risk_per_trade=0.02,
                    max_weight=0.30, atr_mult=2.0):
    # 為替
    try:
        fx = yf.download("JPY=X", period="5d", interval="1d", auto_adjust=True,
                         progress=False)["Close"].iloc[-1]
        fx = float(fx) if np.isscalar(fx) or fx.size==1 else float(fx.iloc[-1])
    except Exception:
        fx = 157.0
    capital_usd = capital_jpy / fx
    print("\n" + "="*92)
    print(f"  B) ポジションサイジング  元手 ¥{capital_jpy:,}  (=${capital_usd:,.0f}, "
          f"USDJPY={fx:.1f})  1トレード許容損失={risk_per_trade*100:.0f}%  "
          f"損切り={atr_mult}×ATR  上限比率={max_weight*100:.0f}%")
    print("="*92)
    close = prices["Close"]
    rows = []
    risk_budget_usd = capital_usd * risk_per_trade
    for t in picks:
        price = float(close[t].iloc[-1])
        a = atr(prices, t)
        stop_dist = atr_mult * a
        # リスク基準の株数(2%損失で止まる量)と上限比率の株数の小さい方
        shares_risk = risk_budget_usd / stop_dist
        shares_cap = (capital_usd * max_weight) / price
        shares = min(shares_risk, shares_cap)          # 端株(小数株)前提
        rows.append({"ticker":t, "price":price, "atr":a, "stop_dist":stop_dist,
                     "shares":shares})
    tmp = pd.DataFrame(rows).set_index("ticker")

    # ★レバレッジ防止: 配分合計が元手を超えたら全体を比例縮小(借入しない)
    tmp["alloc"] = tmp["shares"] * tmp["price"]
    total = tmp["alloc"].sum()
    if total > capital_usd:
        scale = capital_usd / total
        tmp["shares"] *= scale
        tmp["alloc"] = tmp["shares"] * tmp["price"]

    rows = []
    for t, r in tmp.iterrows():
        max_loss_usd = r["shares"] * r["stop_dist"]   # この銘柄が損切りに当たった時の損失
        rows.append({"ticker":t, "price$":round(r["price"],2), "ATR$":round(r["atr"],2),
                     "stop$":round(r["price"]-r["stop_dist"],2), "株数":round(r["shares"],3),
                     "配分$":round(r["alloc"],2), "配分¥":round(r["alloc"]*fx),
                     "比率%":round(r["alloc"]/capital_usd*100,1),
                     "この銘柄の最大損失¥":round(max_loss_usd*fx)})
    pos = pd.DataFrame(rows).set_index("ticker")
    print(pos.to_string())
    invested = pos["配分$"].sum()
    print(f"\n  投資額合計: ${invested:,.0f} (¥{invested*fx:,.0f}) / 現金残: "
          f"¥{capital_jpy-invested*fx:,.0f}  | 全建玉同時損切り時の総損失: "
          f"¥{pos['この銘柄の最大損失¥'].sum():,.0f} "
          f"({pos['この銘柄の最大損失¥'].sum()/capital_jpy*100:.1f}%)")
    return pos, fx, capital_usd


def monte_carlo_month(prices, picks, capital_jpy, fx, days=21, n_sim=200_000):
    close = prices["Close"][picks].dropna()
    daily = close.pct_change().dropna()
    port_daily = daily.mean(axis=1)                   # 等加重ポートの日次
    vol = port_daily.std()
    rng = np.random.default_rng(0)
    print("\n" + "="*92)
    print(f"  B) 1ヶ月(21営業日)後の結果分布  ポート日次ボラ={vol*100:.2f}%  ({n_sim:,}回試行)")
    print("="*92)
    print(f"  {'前提ドリフト':<16} | {'中央値':>8} | {'平均':>8} | {'損失確率':>8} | "
          f"{'-10%以下':>8} | {'+20%以上':>8}")
    # ドリフトは予測不能なので3シナリオで提示(楽観に頼らない)
    for label, mu_annual in [("0%(優位性無し)",0.0),("+7%(市場平均)",0.07),
                             ("+15%(強気・参考)",0.15)]:
        mu_d = (1+mu_annual)**(1/252)-1
        sims = rng.normal(mu_d, vol, size=(n_sim, days))
        eq = np.prod(1+sims, axis=1)
        end = capital_jpy * eq
        print(f"  {label:<16} | ¥{np.median(end):>7,.0f} | ¥{np.mean(end):>7,.0f} | "
              f"{np.mean(eq<1)*100:>6.1f}% | {np.mean(eq<0.9)*100:>6.1f}% | {np.mean(eq>1.2)*100:>6.1f}%")
    print("\n  ※ドリフト(期待リターン)は誰にも予測できないため複数提示。"
          "ボラ(=リスク)は実データ由来。中央値≒あなたが最も経験しやすい結果。")


if __name__ == "__main__":
    print("実データ取得中(価格9年 + 財務スナップショット)...")
    prices = fetch_prices(UNIVERSE + [BENCHMARK], period="9y")
    fund = fetch_fundamentals(UNIVERSE)

    ranked = live_screen(prices, fund)
    backtest_price_factor(prices, top_k=5, cost_bps=10)

    picks = ranked.head(5).index.tolist()
    print(f"\n>>> Bでサイジングする上位5銘柄: {picks}")
    pos, fx, cap_usd = position_sizing(prices, picks, capital_jpy=100_000)
    monte_carlo_month(prices, picks, 100_000, fx)
