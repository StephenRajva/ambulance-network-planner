"""Fleet sizing with the Erlang-C (M/M/c) queueing model.

lambda = calls per hour, mean job time 1/mu (respond + on scene + transport + handover + return).
P(wait) is the probability that a new call finds every ambulance busy.
"""
from __future__ import annotations

import math


def erlang_c(arrival_per_h: float, job_min: float, servers: int) -> float:
    """Probability that an arriving call has to wait (all ambulances busy)."""
    a = arrival_per_h * job_min / 60.0          # offered load in Erlangs
    if servers <= a:
        return 1.0                               # unstable: the queue grows without limit
    top = a ** servers / math.factorial(servers) * servers / (servers - a)
    bottom = sum(a ** k / math.factorial(k) for k in range(servers)) + top
    return top / bottom


def ambulances_needed(arrival_per_h: float, job_min: float, max_wait_prob: float = 0.1) -> int:
    c = max(1, math.ceil(arrival_per_h * job_min / 60.0))
    while erlang_c(arrival_per_h, job_min, c) > max_wait_prob:
        c += 1
    return c
