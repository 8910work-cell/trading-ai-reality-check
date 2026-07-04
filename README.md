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

Across **6 independent experiments on real market data**, an ML day-trading / stock-selection AI **never produced a reliable edge that survives transaction costs** and beats simply buying-and-holding an index.

| # | 実験 | 結果 |
|---|------|------|
| 1 | テクニカル指標 + 勾配ブースティングで次バーの方向を予測 (BTC 1h / SPY・QQQ 日足) | 精度 ≈ コイン投げ。**コスト控除後は指数に負ける** |
| 2 | 確信度ゲート(自信のある時だけ取引) | 取引を絞っても**正のリターンにならない**(損が小さいだけ) |
| 3 | 「1ヶ月で最大利益」= レバ最大化のモンテカルロ | 期待値は宝くじ構造、**中央値は沈み破産確率が増す** |
| 4 | 多因子スクリーナー + リスク/ポジションサイジング (実財務データ) | スクリーナーは**等加重にも指数にも負ける**。利点は最大DDが浅い点のみ |
| 5 | ¥100,000 + 毎月¥10,000 の10年積立 (実価格・実為替) | **AI選択は最下位グループ。インデックス積立が勝つ** |
| 6 | 「モデルが賢くなれば勝てるのか?」— フロンティアAI世代の本気アンサンブル (約40特徴量 + walk-forward, 実S&P500 20年) | 的中率52.7%は**「常に上昇」と言うだけの54.4%に届かない**。コスト0なら勝てるが、**5bpsで超過リターンは統計的に有意でなくなり**(95%CIが0を跨ぐ)、10bpsで消える |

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

### 実験6: 「フロンティアAIが本気を出せば勝てるのか?」 (実S&P500 日足 1999–2018)

「モデルが賢くなったから今度こそ」を、この世代のAIが設計し得る最良構成
(約40特徴量・クロスアセット・3モデル確率平均アンサンブル・63営業日ごと再学習の walk-forward)
で検証。データは [`arch`](https://pypi.org/project/arch/) 同梱の実S&P500/NASDAQ日足なので**ネット接続なしで誰でも再現可能**。

テスト期間 2005–2018 (3,518営業日, 学習は常にそれ以前のみ):

| 戦略 (5bpsコスト) | 最終資産 | CAGR | Sharpe | 最大DD |
|---|---|---|---|---|
| Buy & Hold (S&P500) | 2.11x | +5.5% | 0.29 | −56.8% |
| AI ロング/ノーポジ | 2.26x | +6.0% | 0.39 | −22.5% |
| AI ロング/ショート | 2.42x | +6.6% | 0.34 | −39.2% |
| AI 確信度ゲート(55%) | 1.25x | +1.6% | 0.12 | −34.8% |

- 方向的中率 **52.7%** — 50%よりは有意に高い (p≈0.001) が、**「常に上昇」と予測するだけの54.4%を下回る**。
- コスト0bpsならロング/ショートで7.3x とB&Hに勝つが、**10bpsでは0.81xと元本割れ**。エッジは薄すぎてコストに食われる。
- 見かけ上B&Hに近い5bpsのロング/ノーポジも、日次超過リターンのブートストラップ95%CIは **[−0.021%, +0.026%] と0を跨ぎ、統計的優位性なし**。実態は予測ではなく「高ボラ期に降りる」ボラ・タイミング効果 (2008年を回避しただけ) で、DDが浅いのはその副産物。

**結論: モデルを賢くしても結論は変わらなかった。** エッジの不在はモデルの知能の問題ではなく、市場の効率性とコストの問題。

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
├── experiment6_fable_ai.py        # 実験6: フロンティアAI世代アンサンブル + walk-forward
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
python experiment6_fable_ai.py        # アンサンブル + walk-forward (ネット接続不要)
```

データは [`yfinance`](https://github.com/ranaroussi/yfinance) 経由で実取得します(要ネット接続)。実験6のみ `arch` パッケージ同梱の実データを使うためオフラインで再現できます。

## Tests

```bash
pip install pytest && pytest -q
```
ユニットテストはネットワーク非依存(合成データ)で、特徴量のリーク防止・RSI境界・指標計算・IRRを検証します。

---

## License
MIT © 2026 8910work-cell
