# Experiment 3: Lease Timeout and Fencing Trade-off (Monte Carlo)

import numpy as np

from common import save

LEASES_SEC = [60, 120, 300, 600, 1200]


def simulate(lease, fencing, n=200_000, seed=0, p_stall=0.01, p_crash=0.0005,
             median_stall=20, sigma=1.6, tick=30, batch=25):
    rng = np.random.default_rng(seed)
    stall = rng.random(n) < p_stall
    duration = np.exp(np.log(median_stall) + sigma * rng.standard_normal(n))
    position = rng.integers(0, batch, n)
    inflight = rng.random(n) < 0.9
    reclaimed = stall & (duration > lease + rng.uniform(0, tick, n))
    remaining = batch - position - 1
    duplicates = np.where(reclaimed, inflight.astype(int) if fencing else remaining + inflight, 0)
    crash = rng.random(n) < p_crash
    recovery = (lease + rng.uniform(0, tick, crash.sum())) / 60
    return duplicates.sum() / (n * batch) * 1e4, recovery.mean(), reclaimed.mean() * 1e4


def main():
    rows = []
    for lease in LEASES_SEC:
        base = simulate(lease, False)
        fenced = simulate(lease, True)
        rows.append(dict(
            lease_min=lease // 60,
            duplicates_per_10k_unfenced=round(base[0], 2),
            duplicates_per_10k_fenced=round(fenced[0], 2),
            crash_recovery_min=round(base[1], 1),
            reclaims_per_10k_batches=round(base[2], 1),
        ))
    save("exp3_lease_fencing", rows, dict(batches=200_000, stall_probability=0.01))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
