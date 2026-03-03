# Polymarket Signal Agent (MVP)

A constrained, explainable signal engine for Polymarket contracts.

## What it does

- Pulls live market data from Polymarket
- Scores contracts with deterministic rules (not pure LLM guessing)
- Applies guardrails (confidence threshold + blocked topics)
- Attaches external evidence (HN / DuckDuckGo / Google News RSS fallback)
- Weights confidence with evidence recency
- Outputs auditable JSON + appends run logs

## Current output fields

Each signal includes:

- `question`
- `market_prob`
- `fair_prob`
- `edge`
- `confidence`
- `action` (`BUY` / `SELL` / `HOLD`)
- `reason`
- `risk_flags`
- `volume`, `liquidity`
- `evidence_count`, `freshness`, `evidence[]`

## Project structure

```text
src/
  main.py              # baseline single-market demo
  main_v2.py           # multi-market ranked demo with guardrails+evidence
  polymarket_client.py # Polymarket API fetch
  evidence_fetch.py    # external evidence fetchers + fallback
  backtest_stub.py     # simple run/action summary
  scoring/
    score.py
    policy.py
outputs/
  reports/
  logs/
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests
```

## Run

### Main v2 run

```bash
source ~/polymarket-signal-agent/.venv/bin/activate
python ~/polymarket-signal-agent/src/main_v2.py
```

### Clean summary mode

```bash
source ~/polymarket-signal-agent/.venv/bin/activate
python ~/polymarket-signal-agent/src/main_v2.py >/dev/null
python -c 'import json; d=json.load(open("/Users/ryanpang/polymarket-signal-agent/outputs/reports/latest_signals.json")); print("Polymarket Signal Agent | " + str(d.get("timestamp"))); [print("- " + str(s.get("action")).ljust(4) + " | conf=" + str(s.get("confidence")) + " | edge=" + str(s.get("edge")) + " | ev=" + str(s.get("evidence_count")) + " | " + str(s.get("question"))) for s in d.get("signals", [])]'
```

## Backtest stub summary

```bash
source ~/polymarket-signal-agent/.venv/bin/activate
python ~/polymarket-signal-agent/src/backtest_stub.py
```

## Why this is not just a chatbot

- LLM is not directly deciding trades
- Decisioning uses explicit formulas + policy thresholds
- Signals are structured and reproducible
- Evidence is attached and recency-aware

## Next steps

- Evidence quality scoring (dedupe + diversity weighting)
- Better query rewrite / keyword mapping by market category
- Calibration + richer backtesting
- Optional embeddings-based relevance layer
