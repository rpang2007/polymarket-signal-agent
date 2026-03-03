from scoring.score import compute_fair_prob, compute_edge, compute_confidence
from scoring.policy import decide_action
from polymarket_client import fetch_markets
from evidence_fetch import fetch_evidence
import json
import os
from datetime import datetime, UTC
from email.utils import parsedate_to_datetime


def _to_float(x, default=0.0):
    try:
        return float(x)
    except Exception:
        return default


def _norm(x, lo, hi):
    if hi <= lo:
        return 0.5
    x = max(lo, min(hi, x))
    return (x - lo) / (hi - lo)


def _freshness_from_evidence(evidence):
    if not evidence:
        return 0.45

    now = datetime.now(UTC)
    best = None

    for e in evidence:
        ts = e.get("timestamp")
        if not ts:
            continue
        try:
            dt = parsedate_to_datetime(ts)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            else:
                dt = dt.astimezone(UTC)
            age_days = max(0.0, (now - dt).total_seconds() / 86400.0)
            # 0 days => 1.0, 30+ days => near 0
            score = max(0.0, 1.0 - min(age_days, 30.0) / 30.0)
            if best is None or score > best:
                best = score
        except Exception:
            continue

    if best is None:
        return 0.5
    return round(best, 3)


def score_market(m):
    question = m.get("question") or m.get("title") or "N/A"

    market_prob = _to_float(
        m.get("probability") or m.get("lastTradePrice") or m.get("price"), 0.5
    )
    volume = _to_float(m.get("volume") or m.get("volume24hr") or 0.0)
    liquidity = _to_float(m.get("liquidity") or 0.0)

    evidence = fetch_evidence(question, limit=3)
    evidence_count = len(evidence)

    spread_proxy = abs(0.5 - market_prob)
    source_consensus_delta = (0.5 - market_prob) * 0.2
    recency_signal = 0.6 if evidence_count > 0 else 0.4
    liquidity_quality = _norm(liquidity, 0, 100000)
    uncertainty_penalty = 1.0 - _norm(volume, 0, 150000)

    fair_prob = compute_fair_prob(
        market_prob,
        source_consensus_delta,
        recency_signal,
        liquidity_quality,
        uncertainty_penalty,
    )
    edge = compute_edge(fair_prob, market_prob)

    data_quality = 0.5 + 0.5 * _norm(volume, 0, 150000)
    source_agreement = 1.0 - min(1.0, spread_proxy * 2)
    freshness = _freshness_from_evidence(evidence)
    confidence = compute_confidence(data_quality, source_agreement, freshness)

    action = decide_action(edge, confidence, conf_min=70, edge_thresh=0.025)

    q_lower = question.lower()
    blocked_phrases = ["jesus christ", "gta vi", "meme", "joke"]
    risk_flags = []

    if any(p in q_lower for p in blocked_phrases):
        action = "HOLD"
        risk_flags.append("blocked_topic")

    if confidence < 65:
        risk_flags.append("low_confidence")

    if abs(edge) < 0.025:
        risk_flags.append("weak_edge")

    if volume < 50000:
        risk_flags.append("low_volume")

    if evidence_count == 0:
        risk_flags.append("no_external_evidence")

    if freshness < 0.35:
        risk_flags.append("stale_evidence")

    if action == "BUY":
        reason = (
            f"BUY: edge {round(edge,4)} > 0.025 and confidence {confidence} >= 65 "
            f"with volume {round(volume,2)}, evidence_count={evidence_count}, freshness={freshness}"
        )
    elif action == "SELL":
        reason = (
            f"SELL: edge {round(edge,4)} < -0.025 and confidence {confidence} >= 65 "
            f"with volume {round(volume,2)}, evidence_count={evidence_count}, freshness={freshness}"
        )
    else:
        reason = (
            f"HOLD: confidence={confidence}, edge={round(edge,4)}, freshness={freshness}, "
            f"flags={','.join(risk_flags) if risk_flags else 'none'}"
        )

    return {
        "question": question,
        "market_prob": round(market_prob, 4),
        "fair_prob": round(fair_prob, 4),
        "edge": round(edge, 4),
        "confidence": confidence,
        "action": action,
        "reason": reason,
        "risk_flags": risk_flags,
        "volume": round(volume, 2),
        "liquidity": round(liquidity, 2),
        "evidence_count": evidence_count,
        "freshness": freshness,
        "evidence": evidence,
    }


def run_live_demo():
    markets = fetch_markets(20)

    filtered = []
    banned = ["gta vi", "jesus christ", "meme", "joke"]
    for m in markets:
        q = ((m.get("question") or m.get("title") or "").lower())
        if any(b in q for b in banned):
            continue
        filtered.append(m)

    scored = [score_market(m) for m in filtered[:10]]
    scored = sorted(scored, key=lambda x: abs(x.get("edge", 0.0)), reverse=True)[:3]

    result = {
        "timestamp": datetime.now(UTC).isoformat(),
        "count": len(scored),
        "signals": scored,
    }

    out_dir = "/Users/ryanpang/polymarket-signal-agent/outputs/reports"
    log_dir = "/Users/ryanpang/polymarket-signal-agent/outputs/logs"
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(log_dir, exist_ok=True)

    out = f"{out_dir}/latest_signals.json"
    with open(out, "w") as f:
        json.dump(result, f, indent=2)

    log_path = f"{log_dir}/signals.jsonl"
    with open(log_path, "a") as lf:
        lf.write(json.dumps(result) + "\n")

    print(json.dumps(result, indent=2))
    print(f"saved: {out}")
    print(f"logged: {log_path}")


if __name__ == "__main__":
    run_live_demo()
