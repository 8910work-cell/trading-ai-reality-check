# 企画書: 普段のコーディングで必ず役立つ Claude Code スキル群の調査と実装

> **この文書の目的**: 調査結果・設計・実装手順・進捗をすべて 1 ファイルに収め、
> 途中でセッションやモデル(Opus 等)が交代しても、この文書だけを読めば
> 作業をそのまま引き継げるようにする。

- **リポジトリ**: `8910work-cell/trading-ai-reality-check`
- **作業ブランチ**: `claude/coding-skills-research-nfonx3`(3 リポジトリ共通のブランチ名だが、実装先は本リポジトリのみ)
- **コミット規約**: author は必ず `8910work-cell <8910work@gmail.com>`(CLAUDE.md 参照)
- **検証コマンド**: `pip install -r requirements.txt pytest pyyaml && pytest -q`(ネットワーク不要で全テストが通ること)

---

## 1. 背景と目的

このリポジトリはオーナーのポートフォリオ第 1 号であり、OSS 貢献の実績づくり
(yfinance PR #2881 など)を AI で加速することが上位目標(CLAUDE.md 参照)。
日々のコーディング作業(バグ修正、テスト、コミット、OSS PR、セッション引き継ぎ)を
毎回ゼロから指示するのではなく、**再利用可能な手順 = スキル**として
`.claude/skills/` にコード化して資産化する。

スキル化の判断基準(公式ドキュメントより):
「同じ指示・チェックリスト・複数ステップの手順を繰り返し貼り付けているなら、
それはスキルにすべき」。CLAUDE.md の手順的な記述(赤→緑検証、PR 前のバグ実在確認など)は
まさにこれに該当する。

## 2. 調査結果サマリ

### 2.1 スキルの仕様(Claude Code 公式ドキュメントより)

- スキルは `SKILL.md` を持つディレクトリ。置き場所で適用範囲が決まる:
  - プロジェクト: `.claude/skills/<name>/SKILL.md`(このリポジトリで使用。Git にコミットして共有)
  - 個人: `~/.claude/skills/<name>/SKILL.md`
  - プラグイン / エンタープライズ管理設定
- ディレクトリ名がそのままコマンド名になる(`.claude/skills/commit/` → `/commit`)。
- **呼び出しは 2 系統**: ユーザーが `/name` で明示起動、または Claude が
  `description` を見て自動起動。frontmatter で制御する:
  - `disable-model-invocation: true` … 副作用のある操作(コミット、デプロイ等)は
    ユーザーだけが起動できるようにする
  - `user-invocable: false` … コマンドとして意味のない背景知識は Claude 専用にする
- **主な frontmatter フィールド**(すべて任意、`description` 推奨):
  `name`, `description`, `when_to_use`, `argument-hint`, `arguments`,
  `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`,
  `model`, `effort`, `context: fork`(サブエージェント実行), `agent`, `hooks`, `paths`, `shell`
- **動的コンテキスト注入**: 本文中の `` !`コマンド` `` はスキル送信前にシェルで実行され、
  出力に置換される(例: `` !`git diff HEAD` `` で現在の diff を注入)。
- **引数**: `$ARGUMENTS`, `$0`/`$1`(位置引数), `arguments:` で名前付き引数。
- **ライフサイクル**: 一度起動したスキル本文はセッションに残り続ける
  (コンパクション時は直近スキルを優先して最大約 5,000 トークン/スキル、合計 25,000 トークンで再添付)。
  → 本文は簡潔に保つことが重要。
- description + when_to_use はスキル一覧上 1,536 文字で切り詰められる。重要な用途を先頭に書く。

### 2.2 スキル執筆ベストプラクティス(platform.claude.com より)

1. **簡潔第一**: コンテキストウィンドウは公共財。「Claude が既に知っていること」は書かない。
   SKILL.md 本文は 500 行以下。詳細は別ファイルに分離(progressive disclosure)。
2. **description は三人称**で「何をするか + いつ使うか」を書き、ユーザーが自然に言う
   キーワードを含める(自動起動の精度が description で決まる)。
3. **自由度の設計**: 壊れやすい操作は低自由度(正確なコマンドを指定)、
   文脈依存の作業は高自由度(ヒューリスティクスを示す)。
4. **ワークフローはチェックリスト形式**にし、検証ループ
   (validator 実行 → 修正 → 再実行)を組み込む。
5. **参照ファイルは SKILL.md から 1 階層まで**。深いネストは部分読みを誘発する。
6. **命名**: 小文字・数字・ハイフンのみ、64 文字以内。動名詞形または名詞句。
   `helper`/`utils` のような曖昧名は禁止。予約語(anthropic, claude)不可。
7. **評価を先に作る**: スキルなしでの失敗例を観察してから最小限の指示を書く。
8. 時限的な情報(「2025 年 8 月以前は…」)を書かない。用語は統一する。

### 2.3 既存スキルの調査(車輪の再発明を避ける)

**バンドル済みスキル**(Claude Code に同梱、再実装不要):
`/code-review`(diff のバグ・品質レビュー)、`/simplify`(簡素化)、`/verify`(変更をエンドツーエンドで検証)、
`/run`(アプリ起動)、`/debug`、`/batch`、`/loop`(定期実行)、`/deep-research`、
`/dataviz`、`/claude-api`、`/security-review`、`/review`(GitHub PR レビュー)、`/init`、
`/fewer-permission-prompts`、`/update-config` など。

**公式スキルリポジトリ** [anthropics/skills](https://github.com/anthropics/skills):
`skill-creator`(スキル作成・評価・A/B 比較)、`mcp-builder`、`webapp-testing`、
`web-artifacts-builder`、文書系(pdf/docx/pptx/xlsx)、デザイン系など 17 種。
開発ワークフロー(TDD、コミット、OSS 貢献、引き継ぎ)そのものを扱うスキルは
バンドル・公式のどちらにも**存在しない** → ここが本企画で実装する空白地帯。

**このアカウントで有効な claude.ai スキル**: skill-creator, xlsx, pptx, pdf, docx
(文書系のみ。コーディングワークフロー系は未整備)。

### 2.4 選定基準

次の 3 条件をすべて満たすものだけを実装する:

1. **毎日使う**: ほぼすべてのコーディングセッションで発生する作業である
2. **既存と重複しない**: バンドル済み・公式スキルでカバーされない
3. **手順が反復的**: 毎回同じチェックリスト/規約を口頭で伝えている
   (= CLAUDE.md や過去セッションで実際に繰り返した実績がある)

## 3. 実装するスキル(設計)

`trading-ai-reality-check/.claude/skills/` に以下 6 スキルを実装する。
汎用スキル(1–4, 6)は他リポジトリにもコピーして使える設計にする。

| # | スキル名 | 起動 | 概要 |
|---|---------|------|------|
| 1 | `tdd-cycle` | 両方 | 赤→緑→リファクタの regression テスト駆動修正手順 |
| 2 | `debugging` | 両方 | 再現→切り分け→根本原因→修正→回帰テストの体系的デバッグ |
| 3 | `summarize-changes` | 両方 | `git diff` を動的注入して変更要約とリスク指摘 |
| 4 | `commit` | ユーザーのみ | 規約準拠(author 固定・小さな diff)のコミット作成 |
| 5 | `oss-contribution` | 両方 | OSS PR プレイブック(issue 選定→バグ実在確認→赤→緑→PR) |
| 6 | `handoff` | ユーザーのみ | セッション/モデル交代用の引き継ぎ文書を生成 |

### 設計詳細

1. **`tdd-cycle`** — 修正前に失敗するテストを書き(赤)、修正して通し(緑)、
   両方の実行結果を証拠として残す。ネットワーク不要のテストを強制。
   yfinance PR #2881 で実際に使った品質バーのコード化。
2. **`debugging`** — 推測で直さない。最小再現→二分探索での切り分け→
   根本原因の特定(症状ではなく)→修正→回帰テスト追加、の順序を強制。
   「既に直っていないか現行 dev ブランチを先に読む」(yfinance #2865 の教訓)を含む。
3. **`summarize-changes`** — `` !`git status` ``・`` !`git diff HEAD` `` を注入し、
   変更の要約・リスク(エラー処理漏れ、ハードコード、テスト不足)を列挙。
   コミット前・PR 前のセルフレビューに使う。
4. **`commit`** — `disable-model-invocation: true`(勝手にコミットさせない)。
   author を `8910work-cell <8910work@gmail.com>` に固定、論理単位で分割、
   命令形サブジェクト 50 字以内、本文に「なぜ」を書く。`allowed-tools` で git を事前承認。
5. **`oss-contribution`** — CLAUDE.md のプレイブックをスキル化。
   fresh で競合の少ない good first issue の選定基準、**修正を書く前に
   現行デフォルト/dev ブランチでバグの実在をコードを読んで確認**、
   小さな外科的 diff + ネットワーク不要の回帰テスト、PR 説明の書き方
   (誇張しない、red→green の証拠を貼る)、yfinance は dev ブランチ・unittest。
6. **`handoff`** — `` !`git status` `` 等で現状を注入し、
   「目的/完了済み/未完了/次の一手/検証方法/落とし穴」構造の引き継ぎ文書を
   `docs/handoff/` に生成。モデル交代・コンパクション・翌日再開に備える。
   (本企画書自体がこの形式の実例。)

### 共通実装規約

- frontmatter: `description` は三人称・トリガー語込み・1,024 文字以内
- 本文: 各 60 行以下(500 行制限に対し大幅マージン)、チェックリスト形式
- 副作用のあるスキル(commit)は `disable-model-invocation: true`
- 本文の用語は英語(コード・コマンド)+ 日本語混在を避け、**英語で統一**
  (他 OSS リポジトリへコピーしても使えるように)

## 4. 検証計画

1. **静的検証(自動テスト)**: `tests/test_skills.py` を追加し、全 SKILL.md について
   - frontmatter が有効な YAML であること
   - `description` が存在し 1,024 文字以内・三人称(I/You で始まらない)であること
   - ディレクトリ名が `[a-z0-9-]{1,64}` に一致すること
   - 本文が 500 行以下であること
   を pytest で検証する(ネットワーク不要、既存 CI にそのまま乗る)。
2. **回帰確認**: `pytest -q` が全テスト green のままであること。
3. **手動確認(次回セッション)**: `/commit` 等を実際に起動して挙動を観察し、
   description のトリガー精度が悪ければ調整する(§2.2-7 の評価ループ)。

## 5. 進捗チェックリスト(引き継ぎ者はここから再開)

- [x] 調査: スキル仕様(code.claude.com/docs/en/skills)
- [x] 調査: 執筆ベストプラクティス(platform.claude.com)
- [x] 調査: バンドル済み・公式・有効スキルの棚卸し(§2.3)
- [x] 企画書作成(本ファイル)
- [x] 実装: `tdd-cycle`
- [x] 実装: `debugging`
- [x] 実装: `summarize-changes`
- [x] 実装: `commit`
- [x] 実装: `oss-contribution`
- [x] 実装: `handoff`
- [x] `tests/test_skills.py` 追加、`pytest -q` green(9 passed。pyyaml 無し環境のフォールバックも検証済み)
- [x] コミット(author 規約遵守)& `git push -u origin claude/coding-skills-research-nfonx3`
- [x] 第 2 イテレーション: 6 スキルを catan-ai へ展開(テストコマンド・生成物ルールを
      Node 用に調整、`test_skills.mjs` + CI ステップ追加、`.gitignore` で
      `.claude/skills/` のみ追跡に変更、回帰 12 passed 確認、push 済み)
- [ ] (将来)skill-creator で評価・description チューニング
- [ ] (将来)`~/.claude/skills` への昇格を検討(クラウドセッションはコンテナが
      使い捨てのため、当面は各リポジトリへのコミットが正)
- **注**: yfinance リポジトリは upstream への PR 用フォークなので、diff を汚さないよう
  スキルは置かない。

## 6. 引き継ぎ時の注意(モデル交代しても守ること)

- push 先は `claude/coding-skills-research-nfonx3` のみ。他ブランチへ push しない。
- コミット author は `8910work-cell <8910work@gmail.com>`
  (`git -c user.name=8910work-cell -c user.email=8910work@gmail.com commit ...`)。
- push は `git push -u origin <branch>`。ネットワークエラー時のみ 2s/4s/8s/16s の
  バックオフで最大 4 回リトライ。
- 品質バー: 小さな外科的 diff、ネットワーク不要テスト、誇張しない説明(CLAUDE.md)。
- スキル本文を書くときは §2.2 のベストプラクティス(簡潔・三人称 description・
  チェックリスト・検証ループ)に従うこと。
