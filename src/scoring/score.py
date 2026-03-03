def clamp(x, lo=0.01, hi=0.99):
 return max(lo, min(hi, x))

def compute_fair_prob(market_prob, source_consensus_delta, recency_signal, liquidity_quality, uncertainty_penalty):
 fair = (
 market_prob
 + 0.20 * source_consensus_delta
 + 0.10 * recency_signal
 + 0.10 * liquidity_quality
 - 0.10 * uncertainty_penalty
 )
 return clamp(fair)

def compute_edge(fair_prob, market_prob):
 return fair_prob - market_prob

def compute_confidence(data_quality, source_agreement, freshness):
 c = 100 * (0.4 * data_quality + 0.3 * source_agreement + 0.3 * freshness)
 return round(max(0, min(100, c)), 1)
