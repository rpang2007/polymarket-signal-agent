import json
from collections import Counter

LOG_PATH = "/Users/ryanpang/polymarket-signal-agent/outputs/logs/signals.jsonl"


def main():
    runs = 0
    signal_count = 0
    actions = Counter()
    avg_conf = []

    with open(LOG_PATH, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            runs += 1
            row = json.loads(line)
            sigs = row.get("signals", [])
            signal_count += len(sigs)
            for s in sigs:
                actions[s.get("action", "UNKNOWN")] += 1
                avg_conf.append(float(s.get("confidence", 0)))

    mean_conf = round(sum(avg_conf) / len(avg_conf), 2) if avg_conf else 0.0

    print("Backtest Stub Summary")
    print("---------------------")
    print(f"runs: {runs}")
    print(f"signals: {signal_count}")
    print(f"actions: {dict(actions)}")
    print(f"avg_confidence: {mean_conf}")


if __name__ == "__main__":
    main()
