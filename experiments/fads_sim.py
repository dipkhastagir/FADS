# FADS: Discrete-Event Simulation of the Notification Dispatcher

import collections
import copy
import random
from multiprocessing import Pool

import numpy as np

DAY = 86400

CONFIG = dict(
    days=7, workers=2, batch=25, tick=60, provider_limit=40, invalid=0.02,
    good_mean=8 * 3600, bad_mean=15 * 60, p_ok_good=0.98, p_ok_bad=0.10,
    daily_batch=1500, scan_rate=0.75,
)

POLICIES = {
    "P0": dict(max_attempts=3),
    "P1": dict(max_attempts=3, backoff=True),
    "P1b": dict(max_attempts=6, backoff=True),
    "A1": dict(max_attempts=3, defer_429=True),
    "A2": dict(max_attempts=3, defer_429=True, pacer=True),
    "A3": dict(max_attempts=3, defer_429=True, pacer=True, backoff=True),
    "P2": dict(max_attempts=3, defer_429=True, pacer=True, backoff=True, breaker=True),
}

POLICY_NAMES = {
    "P0": "Existing: next tick, 3 attempts",
    "P1": "Backoff + jitter, 3 attempts",
    "P1b": "Backoff + jitter, 6 attempts",
    "A1": "429 deferral only",
    "A2": "429 deferral + pacer",
    "A3": "429 deferral + pacer + backoff",
    "P2": "FADS (proposed)",
}


def gateway_timeline(rng, horizon, cfg):
    t, good, intervals = 0.0, True, []
    while t < horizon:
        d = rng.expovariate(1 / (cfg["good_mean"] if good else cfg["bad_mean"]))
        intervals.append((t, t + d, good))
        t += d
        good = not good
    return intervals


def arrivals(rng, cfg):
    times = []
    for d in range(cfg["days"]):
        base = d * DAY
        for _ in range(cfg["daily_batch"]):
            times.append(base + 9 * 3600 + rng.uniform(0, 60))
        for s in range(8 * 12, 20 * 12):
            for _ in range(np.random.poisson(cfg["scan_rate"] * 5)):
                times.append(base + s * 300 + rng.uniform(0, 5))
    times.sort()
    return [dict(t0=t, invalid=rng.random() < cfg["invalid"], k=0, att=0, next=t, st="P", tdone=None)
            for t in times]


def run(policy, seed, cfg=CONFIG):
    f = POLICIES[policy]
    backoff, defer_429 = f.get("backoff", False), f.get("defer_429", False)
    pacer, breaker = f.get("pacer", False), f.get("breaker", False)
    max_attempts = f["max_attempts"]

    rng = random.Random(seed)
    np.random.seed(seed)
    horizon = cfg["days"] * DAY + DAY
    timeline = gateway_timeline(rng, horizon, cfg)
    gi = 0

    def gateway_up(t):
        nonlocal gi
        while timeline[gi][1] < t:
            gi += 1
        return timeline[gi][2]

    msgs = arrivals(rng, cfg)
    sent_window = collections.deque()
    bucket = dict(tok=25.0, t=0.0)
    cb = dict(state="closed", until=0, cool=120, hist=collections.deque(maxlen=20))
    ticks = sorted(w * cfg["tick"] / cfg["workers"] + k * cfg["tick"]
                   for k in range(int(horizon / cfg["tick"])) for w in range(cfg["workers"]))
    attempts = rejected_429 = outage_attempts = 0
    pending, ai = collections.deque(), 0

    for tick in ticks:
        while ai < len(msgs) and msgs[ai]["t0"] <= tick:
            pending.append(msgs[ai])
            ai += 1
        if breaker:
            if cb["state"] == "open" and tick >= cb["until"]:
                cb["state"] = "half"
            if cb["state"] == "open":
                continue
        batch = [m for m in pending if m["st"] in "PR" and m["next"] <= tick]
        batch = batch[:1 if (breaker and cb["state"] == "half") else cfg["batch"]]
        t = tick
        for m in batch:
            if pacer:
                rate = (cfg["provider_limit"] - 2) / 60
                bucket["tok"] = min(25.0, bucket["tok"] + (t - bucket["t"]) * rate)
                bucket["t"] = t
                if bucket["tok"] < 1:
                    break
                bucket["tok"] -= 1
            t += rng.uniform(0.15, 0.45)
            while sent_window and sent_window[0] <= t - 60:
                sent_window.popleft()
            attempts += 1
            up = gateway_up(t)
            if not up:
                outage_attempts += 1
            if m["invalid"]:
                m["st"] = "F"
                m["att"] += 1
                continue
            if len(sent_window) >= cfg["provider_limit"]:
                rejected_429 += 1
                m["att"] += 1
                if defer_429:
                    m["next"], m["st"] = t + 30, "R"
                    continue
                ok = False
            else:
                sent_window.append(t)
                ok = rng.random() < (cfg["p_ok_good"] if up else cfg["p_ok_bad"])
            m["att"] += 1
            if breaker:
                cb["hist"].append(ok)
            if ok:
                m["st"], m["tdone"] = "S", t
                if breaker and cb["state"] == "half":
                    cb["state"], cb["cool"] = "closed", 120
                    cb["hist"].clear()
                continue
            m["k"] += 1
            if m["k"] >= max_attempts:
                m["st"] = "F"
            else:
                m["st"] = "R"
                m["next"] = t + min(1800, 120 * 2 ** (m["k"] - 1)) * rng.uniform(0.5, 1.5) if backoff else t
            if breaker:
                h = cb["hist"]
                if cb["state"] == "half" or (len(h) >= 10 and sum(1 for x in h if not x) / len(h) >= 0.5):
                    if cb["state"] == "half":
                        cb["cool"] = min(960, cb["cool"] * 2)
                    cb["state"], cb["until"] = "open", t + cb["cool"]
                    h.clear()
                    m["k"] = max(0, m["k"] - 1)
                    m["st"], m["next"] = "R", cb["until"]
                    break
        if len(pending) > 5000:
            pending = collections.deque(m for m in pending if m["st"] in "PR")

    valid = [m for m in msgs if not m["invalid"] and m["t0"] < cfg["days"] * DAY]
    delivered = [m for m in valid if m["st"] == "S"]
    latency = np.array([m["tdone"] - m["t0"] for m in delivered]) / 60
    n = len(valid)
    return dict(
        delivery=len(delivered) / n,
        abandoned=sum(m["st"] == "F" for m in valid) / n,
        requests_per_msg=sum(m["att"] for m in valid) / n,
        rejections_429_per_msg=rejected_429 / n,
        outage_request_share=outage_attempts / attempts,
        latency_p50_min=float(np.percentile(latency, 50)),
        latency_p95_min=float(np.percentile(latency, 95)),
        messages=n,
    )


def _job(args):
    policy, seed, overrides = args
    cfg = copy.deepcopy(CONFIG)
    cfg.update(overrides)
    return policy, seed, run(policy, seed, cfg)


def run_many(policies, seeds, overrides=None, processes=None):
    jobs = [(p, s, overrides or {}) for p in policies for s in seeds]
    with Pool(processes) as pool:
        out = pool.map(_job, jobs)
    grouped = {p: [] for p in policies}
    for p, _, r in out:
        grouped[p].append(r)
    return grouped


def summarise(runs):
    keys = runs[0].keys()
    return {k: dict(mean=float(np.mean([r[k] for r in runs])), std=float(np.std([r[k] for r in runs])))
            for k in keys}
