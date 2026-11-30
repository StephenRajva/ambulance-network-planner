"""Discrete-event simulation of ambulance dispatch.

Calls arrive as a Poisson process shaped by the hourly profile; each call is in a zone drawn from the demand
weights. The nearest *free* ambulance responds from its home station; if all are busy the call waits (FIFO).
A job = response + on-scene + transport to hospital + handover + return to station.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .city import HOURLY_PROFILE, City, travel_min


@dataclass
class SimResult:
    response_min: np.ndarray
    waited: np.ndarray
    utilisation: float

    def pct_within(self, target: float = 10.0) -> float:
        return float((self.response_min <= target).mean())

    def p90(self) -> float:
        return float(np.percentile(self.response_min, 90))


def allocate_fleet(city: City, sites: list[int], n_ambulances: int) -> list[int]:
    """Home station for each ambulance: one per station first, the rest by demand served (largest remainder)."""
    if n_ambulances < len(sites):
        raise ValueError("need at least one ambulance per station")
    d = (np.abs(city.x[:, None] - city.site_x[sites]) + np.abs(city.y[:, None] - city.site_y[sites]))
    share = np.bincount(d.argmin(axis=1), weights=city.demand_weight, minlength=len(sites))
    extra = n_ambulances - len(sites)
    quota = share * extra
    alloc = np.floor(quota).astype(int)
    for j in np.argsort(-(quota - alloc))[: extra - alloc.sum()]:
        alloc[j] += 1
    homes = []
    for j, s in enumerate(sites):
        homes += [s] * (1 + int(alloc[j]))
    return homes


def simulate(city: City, sites: list[int], n_ambulances: int, calls_per_day: float, days: int = 14,
             seed: int = 1) -> SimResult:
    rng = np.random.default_rng(seed)
    homes = allocate_fleet(city, sites, n_ambulances)
    # generate calls
    calls = []
    for day in range(days):
        counts = rng.poisson(calls_per_day * HOURLY_PROFILE)
        for hour, c in enumerate(counts):
            for t in np.sort(rng.uniform(0, 60, c)):
                z = rng.choice(city.n_zones, p=city.demand_weight)
                calls.append((day * 1440 + hour * 60 + t, hour, city.x[z] + rng.uniform(-0.5, 0.5),
                              city.y[z] + rng.uniform(-0.5, 0.5)))
    hx, hy = city.site_x[homes], city.site_y[homes]
    free_at = np.zeros(len(homes))          # time each ambulance becomes free (back at station)
    busy_total = 0.0
    resp, waited = [], []
    for t_call, hour, cx, cy in calls:
        # times each ambulance could start: now if free, else when it returns
        start = np.maximum(free_at, t_call)
        drive = travel_min(hx, hy, cx, cy, hour)
        arrive = start + drive
        k = int(arrive.argmin())             # earliest arrival (nearest free, or soonest-free if all busy)
        response = arrive[k] - t_call
        on_scene = rng.gamma(4, 15 / 4)
        transport = rng.gamma(3, 18 / 3)
        handover = rng.normal(10, 2)
        back = drive[k] * rng.uniform(0.8, 1.2)
        job_end = arrive[k] + on_scene + transport + handover + back
        busy_total += job_end - start[k]
        free_at[k] = job_end
        resp.append(response)
        waited.append(start[k] > t_call)
    horizon = days * 1440
    return SimResult(np.array(resp), np.array(waited), busy_total / (len(homes) * horizon))
