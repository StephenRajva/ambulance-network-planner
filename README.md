# Ambulance Network Planner: stations, fleet and dispatch for a 10-minute promise

![tests-and-report](https://github.com/StephenRajva/ambulance-network-planner/actions/workflows/ci.yml/badge.svg)

Quick-commerce companies in India have started promising **an ambulance in 10 minutes**. This project asks the operations questions behind that promise, for a synthetic city:

1. **Where should stations go?** The Maximal Covering Location Problem, solved exactly as a MILP (SciPy/HiGHS) and compared with a greedy heuristic.
2. **How many ambulances per hour?** Erlang-C (M/M/c) queueing, so that a call rarely finds every vehicle busy.
3. **What service level will we actually hit?** A 14-day discrete-event dispatch simulation (nearest free ambulance, queueing, on-scene, transport, handover and return times).
4. **What should the business do?** A short strategy memo with the trade-offs: [`docs/strategy-memo.md`](docs/strategy-memo.md).

**Author:** Stephen Raj V.A. · [LinkedIn](https://linkedin.com/in/stephenrajva)

> **Data note.** The city (10 × 10 km, three dense centres), call volumes, speeds and job times are **synthetic and seeded**. They are reasonable planning assumptions, not any company's data.

## Quick start
```bash
git clone https://github.com/StephenRajva/ambulance-network-planner.git
cd ambulance-network-planner
pip install -r requirements.txt
python run_analysis.py              # ~5 s: tables, charts and reports/summary.md
python run_analysis.py --calls-per-day 120 --out reports_120   # what if demand grows?
pytest -q                           # 6 tests
```

## Results at 70 calls/day (from [`reports/summary.md`](reports/summary.md))
- **Stations:** 7 is the minimum that puts ≥90% of demand within 10 minutes in *peak* traffic (91.9%). One station covers only 22.7%.
- **Queueing:** peak hour (4.4 calls/h, ~65-min job cycle) needs **9 ambulances** for P(all busy) ≤ 10%; overnight needs 4.
- **Simulation:** 9 ambulances reach only **78.7%** of calls in 10 minutes. Busy vehicles and calls on the edge of station coverage both cost time. **13 ambulances** reach **90.3%** (P90 9.8 min) at 21% utilisation.
- **Geography beats fleet size:** 13 ambulances on only 4 stations reach 84.3%. Adding vehicles can't fix stations that are too far away.

| | |
|---|---|
| ![Demand and stations](reports/figures/demand_and_stations.png) | ![Coverage curve](reports/figures/coverage_curve.png) |
| ![Fleet trade-off](reports/figures/fleet_tradeoff.png) | |

## Repository layout
```
src/ambplan/city.py        synthetic city: zones, demand weights, hourly profile, travel times
src/ambplan/placement.py   MCLP (MILP) and greedy station placement
src/ambplan/fleet.py       Erlang-C probability of waiting and ambulances needed
src/ambplan/simulate.py    discrete-event dispatch simulation
src/ambplan/report.py      the full study -> reports/ (CSVs, 3 charts, summary.md)
docs/strategy-memo.md      one-page recommendation for an operations lead
docs/methodology.md        assumptions, formulas and limitations
docs/interview-notes.md    questions to be ready for
```

## Limitations
- A Manhattan-distance road network with two speed regimes; no real road graph or live traffic.
- Ambulances respond from their home station (no relocation or move-up while others are busy).
- Hospitals aren't placed explicitly; transport time is sampled.

## License
[MIT](LICENSE)
