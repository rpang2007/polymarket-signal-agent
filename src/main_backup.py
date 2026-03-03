from scoring.score import compute_fair_prob, compute_edge, compute_confidence
from scoring.policy import decide_action
from polymarket_client import fetch_markets
import json, os
from datetime import datetime, UTC

def run_live_demo():
	markets = fetch_markets(10)
	m = markets[0]
	market_prob = float(m.get("probability") or m.get("lastTradePrice") or m.get("price") or 0.50)
	source_consensus_delta = 0.05
	recency_signal = 0.60
	liquidity_quality = 0.60
	uncertainty_penalty = 0.30
	fair_prob = compute_fair_prob(market_prob, source_consensus_delta, recency_signal, liquidity_quality, uncertainty_penalty)
	edge = compute_edge(fair_prob, market_prob)
	confidence = compute_confidence(0.70, 0.65, 0.75)
	action = decide_action(edge, confidence)
	result = {
		"timestamp": datetime.now(UTC).isoformat(),
		"question": m.get("question") or m.get("title"),
		"market_prob": round(market_prob, 4),
		"fair_prob": round(fair_prob, 4),
		"edge": round(edge, 4),
		"confidence": confidence,
		"action": action
	}
	os.makedirs("/Users/ryanpang/polymarket-signal-agent/outputs/reports", exist_ok=True)
	out = "/Users/ryanpang/polymarket-signal-agent/outputs/reports/latest_signal.json"
	with open(out, "w") as f:
		json.dump(result, f, indent=2)
	print(result)
	print(f"saved: {out}")

if __name__ == "__main__":
	run_live_demo()
