def decide_action(edge, confidence, conf_min=60, edge_thresh=0.03):
	if confidence < conf_min:
		return "HOLD"
	if edge >= edge_thresh:
		return "BUY"
	if edge <= -edge_thresh:
		return "SELL"
	return "HOLD"
