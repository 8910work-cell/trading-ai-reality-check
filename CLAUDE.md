# CLAUDE.md — project context for cloud / mobile sessions

This file orients any Claude Code session (including phone-driven cloud
sessions at claude.ai/code) working in this repo. Keep it short and current.

## What this repo is
`trading-ai-reality-check` — a reproducible, cost-aware, leakage-free
investigation showing that AI day-trading / market prediction does **not**
beat low-cost index buy-and-hold after costs. It is also the owner's **portfolio
repo #1**. See `README.md` for the experiments and results.

## The bigger goal
The owner (GitHub **8910work-cell**) is building a **public OSS track record** to
get hired via GitHub-history-based platforms (Findy スキル偏差値, LAPRAS,
Forkwell) and bounty boards (IssueHunt, Algora). The strategy: use AI as a
labor multiplier to ship quality public code and merged PRs to real projects.

## Current status
- ✅ This repo is public with README, network-free tests (`pytest -q`), and CI.
- 🔄 **Open OSS PR**: https://github.com/ranaroussi/yfinance/pull/2881
  (fixes yfinance #2745 — `get_history_metadata` losing/raising on a failed
  `tradingPeriods` fetch). Watch for review; help respond and get it merged.
- 🚧 **Ready to submit PR**: branch `fix/sec-filings-calendar-null-guard` in
  `8910work-cell/yfinance` — guards `_fetch_sec_filings` and `_fetch_calendar`
  against null/empty Yahoo result (same pattern as PRs #2869/#2877). Session
  API access prevented auto-submit to ranaroussi/yfinance; owner must open PR
  via GitHub web UI: compare `8910work-cell:fix/sec-filings-calendar-null-guard`
  → `ranaroussi/yfinance:dev`.

## How to continue (playbook)
1. **Respond to PR #2881 review** when maintainers comment (highest priority —
   a merge is the strongest signal).
2. **Find a 2nd contribution**: prefer **fresh, uncontested** `good first issue`s
   (low comment count, recently created) in libraries the owner actually uses
   (pandas, numpy, scikit-learn, matplotlib, yfinance).
3. **Always verify the bug still exists on the project's current default/dev
   branch by reading the code before writing a fix** — yfinance #2865 was
   already fixed; reading code first avoided a wasted PR.

## Conventions
- Commits must be authored as `8910work-cell <8910work@gmail.com>` so they count
  toward the owner's GitHub profile (email is verified/primary on GitHub).
- yfinance: PRs target the **`dev`** branch; tests use **`unittest`**.
- Quality/honesty bar: small surgical diffs, network-free regression tests,
  red→green verification, and no overstated claims.

## Tests
```bash
pip install -r requirements.txt pytest && pytest -q
```
