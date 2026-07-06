# 個人開発アプリ企画・仕様書集

個人開発で収益化を狙えるアプリケーション 6 本の企画と詳細仕様書。
各仕様書は市場調査に基づくニーズ検証・収益モデル・機能要件に加え、
**画面レイアウト / UI コンポーネント / デザインシステムまで踏み込んだ実装可能レベル**で記述している。

作成日: 2026-07-03

## 企画一覧

| # | アプリ名 | 一言コンセプト | 形態 | 主な収益源 | 市場の根拠 | 想定月商(12ヶ月後・現実ケース) |
|---|---------|--------------|------|-----------|-----------|------|
| 1 | [推しログ](./01-oshilog.md) | 推し活の予算・グッズ・遠征を一元管理 | モバイルアプリ (iOS/Android) | フリーミアム+サブスク(月480円)+広告 | 推し活市場 約4.1兆円 / 人口約1,400万人 | 約25万円 |
| 2 | [スッと請求](./02-sutto-seikyu.md) | フリーランス向け「請求書だけ」超軽量SaaS | Web SaaS | サブスク(月580円) | インボイス・電帳法対応の恒常的ペイン | 約17万円 |
| 3 | [リパーパスAI](./03-repurpose-ai.md) | 動画/音声1本をブログ・SNS・ショート台本に自動展開 | Web SaaS | サブスク(月1,980円〜) | コンテンツ変換に月$19-99の支払い意思(海外実証済) | 約40万円 |
| 4 | [コーチベース](./04-coachbase.md) | パーソナルジム/オンラインコーチ特化CRM | Web SaaS (モバイル対応) | サブスク(月4,980円〜) B2B | 業種特化CRMは汎用より高単価・低解約(海外実証済) | 約30万円 |
| 5 | [つみたてコンパス](./05-tsumitate-compass.md) | 新NISA世代の積立シミュレーション&一元管理 | Web + PWA | フリーミアム+サブスク(月380円)+証券口座アフィリエイト | 新NISA利用率35.6%・20-30代は4割超 | 約20万円 |
| 6 | [ヤルカネ](./06-yarukane.md) | お金を賭けて習慣化するデポジット型アプリ | モバイルアプリ (iOS/Android) | 没収デポジット手数料+サブスク | ヘルスケアアプリ市場CAGR 17%・「継続率」が業界未解決課題 | 約15万円 |

## 選定基準

1. **1人で作りきれる規模** — MVP を 1〜3 ヶ月(平日夜+週末)で出荷できること。
2. **支払い意思が実証されている** — 類似カテゴリで既に誰かがお金を払っている市場のみ。ゼロから需要を作る企画は除外。
3. **ニッチで戦う** — freee や マネーフォワード と正面衝突しない。「大手には小さすぎ、汎用ツールでは痒い所に届かない」領域を狙う。
4. **ランニングコストが売上に比例** — 固定費が月数千円以内で始められ、赤字が構造化しない。
5. **継続課金 or 従量で LTV が積み上がる** — 買い切りのみのモデルは避ける。

## リスク分散の考え方

6 本は市場・形態・収益モデルが重ならないように設計している:

- **B2C 趣味消費**(推しログ) / **B2B 業務**(スッと請求, コーチベース) / **クリエイター**(リパーパスAI) / **金融**(つみたてコンパス) / **行動変容**(ヤルカネ)
- 推奨着手順: **② スッと請求 → ③ リパーパスAI → ① 推しログ**。②は技術リスク最小で課金導線の学習に最適、③は単価が高く英語圏展開可、①は当たれば最大だがマーケ依存度が高い。

## 市場調査ソース

- [財務省 経済トレンド「推し活」](https://www.mof.go.jp/public_relations/finance/2025011/202511f.pdf) / [推し活市場 約4.1兆円 推計](https://netshop.impress.co.jp/n/2026/03/31/15839) / [Oshicoco 推し活人口1,384万人調査](https://prtimes.jp/main/html/rd/p/000000100.000095735.html)
- [ロイヤリティマーケティング 新NISA利用率調査](https://prtimes.jp/main/html/rd/p/000000811.000004376.html) / [日本証券業協会 NISA調査](https://www.jsda.or.jp/shiryoshitsu/toukei/shin-nisa-chousa/gaiyou_2025.pdf)
- [Superframeworks: Micro SaaS ideas for solopreneurs](https://superframeworks.com/articles/best-micro-saas-ideas-solopreneurs) / [ideaproof.io: 50 Micro SaaS ideas with revenue data](https://ideaproof.io/lists/micro-saas-ideas)
- [フラー ヘルスケアアプリ市場動向](https://prtimes.jp/main/html/rd/p/000000484.000005362.html) / [患者中心ヘルスケアアプリ市場 CAGR 17.21%](https://www.atpress.ne.jp/news/0929068)
- [freee 経費計算アプリ活用](https://www.freee.co.jp/kb/kb-kaigyou/expense-calculation-app/) / [創業手帳 個人事業主のインボイス対応](https://sogyotecho.jp/kojinjigyounusi-inboisu-kaikeisofuto/)
- [Qiita 個人開発で売上が初任給を超えた話](https://qiita.com/nakapon9517/items/14bf412fe169824cc824) / [Zenn 個人開発ルーティン](https://zenn.dev/uzuprg/articles/8b83ee58fc45bd)
