# FADS: Failure-Aware Dispatch Scheduling for Reliable SMS and Email Notifications over a Relational Message Queue

Source code, simulation experiments and results for the extended abstract presented at the **IEEE CS BDC Symposium 2026**, IEEE Computer Society Bangladesh Chapter, 4–5 December 2026.

**Authors:** Dip Khastagir, Md. Shohan Molla, Rashna Rahman Richita, Sandiya Akter Boby
Department of Computer Science, Faculty of Science and Technology, American International University-Bangladesh (AIUB), Dhaka 1229, Bangladesh

## Overview

Automated SMS and email notifications such as invoice reminders, stock alerts and payroll messages are essential for small businesses, yet third-party gateways fail in bursts, throttle traffic and occasionally stall. This repository contains:

1. **SMS/Email Notification Management System**: an event-driven notification platform built with ASP.NET Core, SQL Server, Dapper and Hangfire, whose message queue lives in the operational database.
2. **FADS**: a failure-aware dispatch scheduler that separates permanent, transient and rate-limit failures, paces all workers below the provider limit with a shared token bucket, applies exponential backoff with jitter to transient errors only, and pauses dispatch during outages with a circuit breaker. A lease fencing token guards against duplicate sends after worker crashes.
3. **Experiments**: a discrete-event simulation of the platform's dispatcher and a Monte Carlo study of lease fencing that reproduce every number in the paper, plus additional ablation and sensitivity studies.

![FADS pipeline](experiments/figures/fig1_pipeline.png)

## Key Results

Dispatch policies over 20 seven-day simulation runs (about 280,000 messages):

| Policy | Delivered (%) | Abandoned /10k | Requests /msg | 429s /msg | Latency p50 / p95 (min) |
|---|---|---|---|---|---|
| P0 Existing: next tick, 3 attempts | 97.41 ± 1.90 | 259 | 1.435 | 0.196 | 12.7 / 35.2 |
| P1 Backoff + jitter, 3 attempts | 97.46 ± 1.90 | 254 | 1.427 | 0.193 | 12.7 / 35.2 |
| P1b Backoff + jitter, 6 attempts | 99.80 ± 0.70 | 20 | 1.468 | 0.198 | 13.2 / 39.3 |
| **P2 FADS (proposed)** | **99.96 ± 0.02** | **4** | **1.038** | **0.010** | 14.4 / 45.7 |

Component ablation (each row adds one mechanism):

| Configuration | Delivered (%) | Abandoned /10k | Requests /msg | Requests sent into outages (%) |
|---|---|---|---|---|
| Existing policy | 97.41 | 259 | 1.435 | 4.89 |
| + 429 deferral | 98.47 | 153 | 1.257 | 5.17 |
| + token-bucket pacer | 98.44 | 156 | 1.068 | 5.33 |
| + backoff with jitter | 98.71 | 129 | 1.068 | 5.09 |
| + circuit breaker (FADS) | 99.96 | 4 | 1.038 | 0.75 |

Deferring rate-limit rejections outside the retry budget recovers about 40% of abandoned messages, the pacer removes most wasted gateway requests, and the circuit breaker eliminates nearly all remaining losses by not spending attempts inside outages.

Robustness:

- **Outage length:** with 60-minute outages, delivery under the existing policy falls to 92.32% while FADS holds 99.93%.
- **Provider rate limit:** at 30 requests/min, the existing policy delivers 93.72% using 1.98 requests per message; FADS delivers 99.96% using 1.04.
- **Lease fencing:** fencing cuts duplicate sends about 13-fold at every lease length, so a 2-minute lease gives fewer duplicates (0.46 per 10k) than the unfenced 10-minute default (0.87 per 10k) while recovering five times faster (2.2 vs 10.2 minutes).

![Policy comparison](experiments/figures/fig2_policy_comparison.png)
![Sensitivity](experiments/figures/fig3_sensitivity.png)
![Ablation](experiments/figures/fig4_ablation.png)

## Repository Structure

```
FADS/
├── SMSNotificationSystem/          ASP.NET Core notification platform
│   ├── BackgroundJobs/             Hangfire trigger-scan and dispatch jobs
│   ├── Controllers/                MVC controllers
│   ├── Data/                       Dapper context and database initialiser
│   ├── Repositories/               Data access layer
│   ├── Services/                   Dispatch, trigger and gateway services
│   ├── SQL/                        Database, tables, views, stored procedures, seed data
│   └── Views/                      Razor views
├── SMSNotificationSystem.sln
├── experiments/
│   ├── fads_sim.py                 Discrete-event dispatcher simulation
│   ├── common.py                   Result writers
│   ├── exp1_policy_comparison.py   Table 1
│   ├── exp2_outage_sensitivity.py  Delivery versus outage length
│   ├── exp3_lease_fencing.py       Lease timeout and fencing trade-off
│   ├── exp4_ablation.py            Contribution of each FADS component
│   ├── exp5_rate_limit_sensitivity.py  Delivery versus provider rate limit
│   ├── make_figures.py             All figures
│   ├── run_all.py                  Reproduce everything
│   ├── results/                    JSON and CSV results
│   └── figures/                    Generated figures
└── paper/
    └── FADS_Extended_Abstract_IEEE_CS_BDC_2026.pdf
```

## Running the Notification Platform

Requirements: .NET 10 SDK and SQL Server (LocalDB, Express or Developer edition).

1. Set the connection string in `SMSNotificationSystem/appsettings.json` (the default uses `Server=.` with Windows authentication).
2. Run the application:

   ```bash
   cd SMSNotificationSystem
   dotnet run
   ```

   With `Database:AutoSetup` enabled, the database, tables, views, stored procedures and demo data are created on first start. The SQL scripts in `SMSNotificationSystem/SQL/` can also be run manually in order from `01` to `05`.
3. Open `http://localhost:5218` and sign in with `admin@notifyhub.local` / `Admin@123`. The Hangfire dashboard is available at `/hangfire`.

The bundled gateway is simulated; its success rate is set by `Notification:SimulatedSuccessRate`.

## Reproducing the Experiments

Requirements: Python 3.10 or newer.

```bash
cd experiments
pip install -r requirements.txt
python run_all.py
```

Each experiment can also be run on its own, for example `python exp1_policy_comparison.py`. Results are written to `experiments/results/` and figures to `experiments/figures/`. All experiments use fixed seeds (1 to 20), so the numbers above are reproduced exactly.

Simulation settings: two dispatcher workers claiming 25 messages per minute; a 1,500-message batch at 09:00 plus trigger-scan traffic from 08:00 to 20:00 (about 14,000 messages per week, 2% invalid contacts); gateway availability following a two-state Gilbert–Elliott model with a mean of 8 hours up and 15 minutes down (success probability 0.98 versus 0.10); and a provider limit of 40 requests per minute.

## Citation

```bibtex
@inproceedings{khastagir2026fads,
  title     = {{FADS}: Failure-Aware Dispatch Scheduling for Reliable {SMS} and Email Notifications over a Relational Message Queue},
  author    = {Khastagir, Dip and Molla, Md. Shohan and Richita, Rashna Rahman and Boby, Sandiya Akter},
  booktitle = {IEEE CS BDC Symposium 2026},
  address   = {Dhaka, Bangladesh},
  year      = {2026}
}
```
