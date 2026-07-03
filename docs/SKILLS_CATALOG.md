# 世の中の便利な Claude Code スキル総合カタログ(2026-07 調査)

> **目的**: リポジトリに依存せず、今後のあらゆるコーディング仕事で使えるスキル/
> プラグインを世の中から網羅的に調査した結果。導入コマンド付き。
> 個人開発マシンでは §6 の「おすすめ導入セット」から入れるのが最短。

**用語**: スキル = `SKILL.md` を持つ手順書(agentskills.io オープン標準。
Claude Code / Cursor / Codex / Gemini CLI など 30+ エージェントで互換)。
プラグイン = スキル+コマンド+フック+MCP をまとめた配布単位。

---

## 1. ビルトイン(インストール不要、Claude Code 同梱)

すべてのセッションで最初から使える。まずこれを使い切るのが基本。

| コマンド | 用途 |
|---|---|
| `/code-review` | 現在の diff のバグ・品質レビュー(検証パス付き) |
| `/verify` | 変更が本当に動くかアプリを実際に動かして確認 |
| `/run` | プロジェクトのアプリを起動・操作 |
| `/simplify` | 変更コードの簡素化・重複除去 |
| `/debug` | デバッグ支援 |
| `/security-review` | ブランチ上の変更のセキュリティレビュー |
| `/review` | GitHub PR のレビュー |
| `/loop` | プロンプトの定期実行(ポーリング・監視) |
| `/batch` | 一括処理 |
| `/deep-research` | 多ソース・検証付きリサーチレポート |
| `/dataviz` | チャート/ダッシュボード作成の設計ガイド |
| `/claude-api` | Claude API リファレンス(モデル ID・料金・パラメータ) |
| `/init` | CLAUDE.md の初期生成 |
| `/fewer-permission-prompts` | 権限プロンプト削減の allowlist 生成 |
| `/update-config` | settings.json / hooks の設定 |

## 2. 公式プラグインマーケットプレイス(anthropics/claude-plugins-official)

導入: `/plugin install <名前>@claude-plugins-official`
(初回は `/plugin marketplace add anthropics/claude-plugins-official`)

### 2.1 LSP プラグイン(最優先。コード知能が全作業の土台になる)

主要言語ごとに 1 つ入れる。定義ジャンプ・参照検索・リアルタイム型エラーを
Claude が使えるようになり、以後のあらゆる編集が安全になる。

`typescript-lsp` / `pyright-lsp`(Python) / `rust-analyzer-lsp` / `gopls-lsp`(Go) /
`clangd-lsp`(C/C++) / `jdtls-lsp`(Java) / `kotlin-lsp` / `ruby-lsp` / `php-lsp` /
`swift-lsp` / `csharp-lsp` / `lua-lsp`

### 2.2 開発ワークフロー(Anthropic 内製)

| プラグイン | 用途 |
|---|---|
| `feature-dev` | 機能開発の構造化ワークフロー |
| `pr-review-toolkit` | PR レビュー一式 |
| `code-review` | コードレビュー強化版 |
| `commit-commands` | コミット関連コマンド集 |
| `code-simplifier` | 簡素化 |
| `code-modernization` | レガシーコードの近代化 |
| `security-guidance` | セキュリティガイダンス |
| `ralph-loop` | 自律コーディングループ(長時間の反復作業) |
| `hookify` | フックの簡単作成 |
| `claude-md-management` | CLAUDE.md の管理・整理 |
| `skill-creator` | スキルの作成・評価(eval/A-B 比較/description チューニング) |
| `mcp-server-dev` / `plugin-dev` / `agent-sdk-dev` | MCP/プラグイン/SDK 開発 |
| `frontend-design` | 汎用的な見た目を避けるフロントエンド設計(公式 No.1 人気: 約 83 万導入) |
| `session-report` | セッションレポート生成 |
| `explanatory-output-style` / `learning-output-style` | 出力スタイル変更 |

### 2.3 外部連携(external_plugins)

| プラグイン | 用途 |
|---|---|
| `context7` | ライブラリの最新公式ドキュメントを取得(幻覚 API 対策の定番。約 35 万導入) |
| `playwright` | ブラウザ自動操作・E2E テスト |
| `serena` | セマンティックなコード検索・編集ツールキット |
| `github` / `gitlab` | ホスティング連携 |
| `greptile` | コードベース理解・レビュー |
| `linear` / `asana` | 課題管理連携 |
| `terraform` / `firebase` / `laravel-boost` | インフラ/BaaS/フレームワーク |
| `discord` / `telegram` / `imessage` | 通知・チャット連携 |

## 3. superpowers(obra 作、MIT、約 75 万導入)— 開発方法論そのもの

導入: `/plugin marketplace add obra/superpowers-marketplace` →
`/plugin install superpowers@superpowers-marketplace`

「コードを書く前に仕様を引き出し、TDD を強制し、レビューで塞ぐ」という
**一貫した開発プロセス**を自動起動のスキル群として提供。単発スキルの
寄せ集めではなく方法論として設計されている点が人気の理由。

| スキル | 内容 |
|---|---|
| `brainstorming` | ソクラテス式に要件を引き出し設計を精緻化 |
| `writing-plans` / `executing-plans` | 実装計画の作成とチェックポイント付き実行 |
| `test-driven-development` | RED-GREEN-REFACTOR を強制(テスト前にコードを書くと書き直させる) |
| `systematic-debugging` | 4 フェーズの根本原因分析 |
| `verification-before-completion` | 「直った」と言う前に検証 |
| `requesting-code-review` / `receiving-code-review` | レビュー依頼/受領の作法 |
| `using-git-worktrees` | worktree で並行開発を隔離 |
| `finishing-a-development-branch` | マージ/PR 判断とブランチ後始末 |
| `subagent-driven-development` / `dispatching-parallel-agents` | サブエージェント並列開発 |
| `writing-skills` | スキル自作のベストプラクティス |

実験版: `obra/superpowers-lab`、コミュニティ版: `obra/superpowers-skills`

## 4. ベンダー/企業公式のスキル(信頼性が高い順に採用推奨)

| スキル | 提供元 | 用途 |
|---|---|---|
| `webapp-testing` | Anthropic (anthropics/skills) | Playwright でローカル Web アプリを検証 |
| `mcp-builder` | Anthropic | MCP サーバー作成ガイド |
| `artifacts-builder` | Anthropic | React+Tailwind の複雑な成果物構築 |
| `differential-review` | Trail of Bits | git 履歴分析付きセキュリティ diff レビュー |
| `static-analysis` | Trail of Bits | CodeQL / Semgrep / SARIF 静的解析 |
| `semgrep-rule-creator` | Trail of Bits | 脆弱性検出ルール作成 |
| `yeet` | OpenAI | stage→commit→push→PR 作成を一気に |
| `gh-fix-ci` | OpenAI | 失敗した GitHub Actions をログから修正 |
| `gh-address-comments` | OpenAI | PR レビューコメントへの対応 |
| `security-best-practices` | OpenAI | 言語別セキュリティレビュー |
| `pytest-skill` / `jest-skill` / `playwright-skill` / `cypress-skill` | TestMu AI | 各フレームワークのテスト生成 |
| `sentry-workflow` | Sentry | 本番エラー→修正のエンドツーエンド |
| `wrangler` | Cloudflare | Workers/KV/R2/D1 のデプロイ管理 |
| `next-best-practices` | Vercel | Next.js 推奨パターン |
| `terraform-style-guide` | HashiCorp | 公式スタイルの HCL 生成 |
| `netlify-deploy` / `vercel-deploy` | Netlify / OpenAI | デプロイ自動化 |
| Expo 公式スキル / `shadcn/ui` | Expo / shadcn | モバイル/UI コンポーネント |

## 5. 探すときの入口(マーケットプレイス/キュレーション)

- [anthropics/skills](https://github.com/anthropics/skills) — 公式スキルリポジトリ(標準仕様 `spec/` とテンプレート付き)
- [VoltAgent/awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills) — 公式チーム+コミュニティの 1000+ スキル(最も活発)
- [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) / [travisvn 版](https://github.com/travisvn/awesome-claude-skills) / [BehiSecc 版](https://github.com/BehiSecc/awesome-claude-skills)(セキュリティ寄り)
- [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) — スキルに限らない Claude Code 資源の定番リスト(36k+ ★)
- 検索型マーケット: [skillsmp.com](https://skillsmp.com/)(200 万+ 収載)、[skillhub.club](https://www.skillhub.club/)(AI 評価付き 7,000+)、[agentskill.club](https://www.agentskill.club/)、[lobehub.com/skills](https://lobehub.com/skills)
- 注意: マーケット収載スキルは玉石混交。**プロンプトインジェクションの温床になり得る**ので、
  導入前に SKILL.md と同梱スクリプトを必ず読む(`allowed-tools` で広い権限を
  自己付与していないか特に確認)。

## 6. おすすめ導入セット(個人マシンでの初期設定)

```
# 1) 公式マーケットプレイス登録
/plugin marketplace add anthropics/claude-plugins-official

# 2) 主要言語の LSP(まずこれ)
/plugin install pyright-lsp@claude-plugins-official
/plugin install typescript-lsp@claude-plugins-official

# 3) 日常ワークフロー
/plugin install context7@claude-plugins-official        # 最新ドキュメント参照
/plugin install pr-review-toolkit@claude-plugins-official
/plugin install skill-creator@claude-plugins-official   # スキル自作・評価

# 4) 開発方法論(TDD/デバッグ/レビューを自動起動で強制したい場合)
/plugin marketplace add obra/superpowers-marketplace
/plugin install superpowers@superpowers-marketplace

# 5) 自作パーソナルスキル(このリポジトリの personal-skills/ を全プロジェクトに導入)
bash personal-skills/install.sh
```

選定の考え方(実測レビュー系記事の共通結論):
**入れすぎない**。スキル一覧はコンテキストを消費し、description の競合で
誤起動も増える。「主要言語 LSP 1 つ + ドキュメント参照 1 つ + ワークフロー少数」から
始めて、実際に困った時に足すのが最速。

## 7. 本リポジトリのパーソナルスキルパック

`personal-skills/` に、どのリポジトリ・言語でも使える汎用スキル 6 種を収録:
`tdd-cycle` `debugging` `summarize-changes` `commit` `oss-contribution` `handoff`
(設計根拠は `docs/SKILLS_PLAN.md`)。

`bash personal-skills/install.sh` で `~/.claude/skills/` にコピーされ、
**全プロジェクトで**自動的に使えるようになる。プロジェクト側 `.claude/skills/` に
同名スキルがある場合はパーソナル側が優先される(公式仕様)。

---

### 調査ソース

- [Claude Code skills 公式ドキュメント](https://code.claude.com/docs/en/skills) /
  [スキル執筆ベストプラクティス](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official)(plugins / external_plugins 実ディレクトリ)
- [obra/superpowers](https://github.com/obra/superpowers)
- §5 記載の各 awesome リスト・マーケットプレイス
- 人気統計: 2026-06 時点の公式ディレクトリ導入数(frontend-design 約 83 万、
  superpowers 約 75 万、context7 約 35 万)
