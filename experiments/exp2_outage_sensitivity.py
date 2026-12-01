# Experiment 2: Sensitivity to Gateway Outage Length

from common import SEEDS, save
from fads_sim import run_many, summarise

OUTAGE_MINUTES = [5, 15, 30, 60]
POLICIES = ["P0", "P2"]


def main():
    rows = []
    for minutes in OUTAGE_MINUTES:
        runs = run_many(POLICIES, SEEDS, dict(bad_mean=minutes * 60))
        for p in POLICIES:
            s = summarise(runs[p])
            rows.append(dict(
                outage_mean_min=minutes, policy=p,
                delivered_pct=round(100 * s["delivery"]["mean"], 2),
                requests_per_msg=round(s["requests_per_msg"]["mean"], 3),
            ))
    save("exp2_outage_sensitivity", rows, dict(seeds=len(SEEDS)))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
