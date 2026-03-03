import requests

URL = "https://gamma-api.polymarket.com/markets"

def fetch_markets(limit=5):
	resp = requests.get(URL, params={"limit": limit, "active": "true", "closed": "false"}, timeout=20)
	resp.raise_for_status()
	return resp.json()

if __name__ == "__main__":
	markets = fetch_markets(5)
	print(f"fetched: {len(markets)} markets")
	for m in markets[:3]:
		q = m.get("question") or m.get("title") or "N/A"
		print("-", q[:120])
