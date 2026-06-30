# Trading-AI Reality Check 📉🤖

> **Can an AI reliably day-trade or predict the market for profit?**
> A reproducible, cost-aware, leakage-free investigation — and an honest answer.
>
> **AIで相場を当てて稼げるのか?** を、取引コスト込み・データリーク無しで実データ検証した、再現可能なリポジトリ。**結論は「正直に No」**です。

[![CI](https://github.com/8910work-cell/trading-ai-reality-check/actions/workflows/ci.yml/badge.svg)](https://github.com/8910work-cell/trading-ai-reality-check/actions)
![python](https://img.shields.io/badge/python-3.12%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

---

## TL;DR (結論)

Across **5 independent experiments on real market data**, an ML day-trading / stock-selection AI **never produced a reliable edge that survives transaction costs** and beats simply buying-and-holding an index.

| # | 実験 | 結果 |
|---|------|------|
| 1 | テクニカル指標 + 勾配ブースティングで次バーの方向を予測 (BTC 1h / SPY・QQQ 日足) | 精度 ≈ コイン投げ。**コスト控除後は指数に負ける** |
| 2 | 確信度ゲート(自信のある時だけ取引) | 取引を絞っても**正のリターンにならない**(損が小さいだけ) |
| 3 | 「1ヶ月で最大利益」= レバ最大化のモンテカルロ | 期待値は宝くじ構造、**中央値は沈み破産確率が増す** |
| 4 | 多因子スクリーナー + リスク/ポジションサイジング (実財務データ) | スクリーナーは**等加重にも指数にも負ける**。利点は最大DDが浅い点のみ |
| 5 | ¥100,000 + 毎月¥10,000 の10年積立 (実価格・実為替) | **AI選択は最下位グループ。インデックス積立が勝つ** |

**The signal isn't in the prediction — it's in low cost, diversification, contributions, time, and tax efficiency.**
お金を生むのは「予測の的中」ではなく「低コスト×分散×積立×時間×非課税」。AIの正当な価値は **リスク管理と規律** であって、超過利益ではありませんでした。

> ⚠️ **Not investment advice.** Educational research only. Past performance ≠ future results.
> 本リポジトリは教育・検証目的であり投資助言ではありません。

---

## なぜ信頼できるのか (Methodology)

これは「都合のいいバックテスト」を避けるために、次を厳守しています:

- **No look-ahead leakage** — すべての特徴量は時刻 `t` までの情報のみ。目的変数だけ `t+1`。
- **Time-ordered split** — シャッフル無し。テスト期間は完全に未来。
- **Realistic costs** — ポジション変更ごとに手数料/スプレッドを控除し、感度分析(0/5/10/20bps)。
- **Honest benchmarks** — 常に Buy & Hold / 等加重 / インデックスと比較。
- **FX & tax included** — 円建て(実 USDJPY)、新NISA(非課税) vs 課税口座(20.315%)。
- **Separation of concerns** — 過去再現できない財務スナップショットは「今日の候補出し」専用にし、勝敗判定には**価格因子のみ**を使用。

This separation is the point: it is *easy* to produce a beautiful equity curve by cheating. This repo deliberately refuses to.

---

## Results (実データ抜粋)

### 1ヶ月後の現実 (¥100,000, 実ボラ由来)
健全に運用する限り、¥100,000 が1ヶ月で大きく増えることは構造上ありえません(+20%の確率 ≈ 0.1%)。逆に破産もしません。

### 10年積立 (2017–2026, 実データ, 円建て, 元本 ¥1,230,000)

| 戦略 | 最終額 (NISA非課税) | IRR年率 | 最大下落 |
|---|---|---|---|
| AIスクリーナー上位5 | ¥3,355,530 | 19.0% | −21.0% |
| 全銘柄 等加重(無思考) | **¥4,027,607** | 22.4% | −16.4% |
| S&P500 (SPY) | ¥3,934,204 | 22.0% | −20.1% |
| 全世界株 (ACWI/オルカン相当) | ¥3,452,214 | 19.5% | −21.7% |

> この10年は米株絶好調 + 大幅円安という追い風込み。将来は **年4〜6%程度**を基本シナリオに置くのが健全。

Plots: [`results/`](results/)

---

## Repository layout

```
.
├── daytrade_ai.py                 # 実験1: テクニカル指標 + 勾配ブースティングの方向予測
├── experiment2_confidence_gate.py # 実験2: 確信度ゲート + 資産曲線
├── experiment3_max_profit.py      # 実験3: レバレッジ vs 1ヶ月後分布 (モンテカルロ)
├── screener_risk_AB.py            # 実験4: 多因子スクリーナー + リスク/サイジング
├── accumulate_10y.py              # 実験5: 10年積立シミュレーション (実為替・税)
├── tests/                         # pure-function unit tests (no network)
├── results/                       # 生成された資産曲線 (PNG)
└── .github/workflows/ci.yml       # pytest CI
```

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python daytrade_ai.py                 # 予測 + コスト感度
python experiment2_confidence_gate.py # 確信度ゲート + プロット保存
python experiment3_max_profit.py      # レバレッジのモンテカルロ
python screener_risk_AB.py            # スクリーナー + サイジング
python accumulate_10y.py              # 10年積立シミュレーション
```

データは [`yfinance`](https://github.com/ranaroussi/yfinance) 経由で実取得します(要ネット接続)。

## Tests

```bash
pip install pytest && pytest -q
```
ユニットテストはネットワーク非依存(合成データ)で、特徴量のリーク防止・RSI境界・指標計算・IRRを検証します。

---

## License
MIT © 2026 8910work-cell
