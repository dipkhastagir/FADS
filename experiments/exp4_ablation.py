# Experiment 4: FADS Component Ablation

from common import SEEDS, save
from fads_sim import POLICY_NAMES, run_many, summarise

POLICIES = ["P0", "A1", "A2", "A3", "P2"]


def main():
    runs = run_many(POLICIES, SEEDS)
    rows = []
    for p in POLICIES:
        s = summarise(runs[p])
        rows.append(dict(
            policy=p, name=POLICY_NAMES[p],
            delivered_pct=round(100 * s["delivery"]["mean"], 2),
            abandoned_per_10k=round(1e4 * s["abandoned"]["mean"]),
            requests_per_msg=round(s["requests_per_msg"]["mean"], 3),
            rejections_429_per_msg=round(s["rejections_429_per_msg"]["mean"], 3),
            outage_request_share_pct=round(100 * s["outage_request_share"]["mean"], 2),
            latency_p50_min=round(s["latency_p50_min"]["mean"], 1),
            latency_p95_min=round(s["latency_p95_min"]["mean"], 1),
        ))
    save("exp4_ablation", rows, dict(seeds=len(SEEDS)))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
