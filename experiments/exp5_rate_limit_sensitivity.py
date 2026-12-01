# Experiment 5: Sensitivity to the Provider Rate Limit

from common import SEEDS, save
from fads_sim import run_many, summarise

LIMITS = [30, 40, 50, 60]
POLICIES = ["P0", "P2"]


def main():
    rows = []
    for limit in LIMITS:
        runs = run_many(POLICIES, SEEDS, dict(provider_limit=limit))
        for p in POLICIES:
            s = summarise(runs[p])
            rows.append(dict(
                provider_limit_per_min=limit, policy=p,
                delivered_pct=round(100 * s["delivery"]["mean"], 2),
                requests_per_msg=round(s["requests_per_msg"]["mean"], 3),
                rejections_429_per_msg=round(s["rejections_429_per_msg"]["mean"], 3),
                latency_p95_min=round(s["latency_p95_min"]["mean"], 1),
            ))
    save("exp5_rate_limit_sensitivity", rows, dict(seeds=len(SEEDS)))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
